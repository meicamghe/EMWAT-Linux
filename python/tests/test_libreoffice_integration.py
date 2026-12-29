"""Optional real LibreOffice UNO integration test (enabled in dedicated CI)."""
import base64
import http.client
import io
import os
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from threading import Thread
from urllib.parse import unquote, urlparse
import zipfile
import xml.etree.ElementTree as ET

from emwat_linux.application import create_libreoffice_bridge_server
from emwat_linux.application_runtime import BridgeRuntime
from emwat_linux.bridge import BridgeResponse
from emwat_linux.protocol import WORD_RESPONSE_CONTENT_TYPE

from emwat_linux.editword_request import EditWordDocumentRequest
from emwat_linux.image_mapping import inspect_word_image_mapping
from emwat_linux.libreoffice_adapter import LibreOfficeAdapter, _CFB_SIGNATURE, _OfficeHandle, _stop_process
from emwat_linux.recovery_store import RecoverySnapshotStore, RecoveryStoreError
from emwat_linux.office_adapter import CloseDisposition
from emwat_linux.word_config import WordDocumentConfig, parse_word_config
from emwat_linux.primary_profile_probe import PrimaryProfileProbe, probe_primary_profile
from emwat_linux.primary_profile_manager import PrimaryProfileConflict, PrimaryProfileOfficeManager




class DocumentCloseListenerRetryTests(unittest.TestCase):
    def test_cancelled_close_retries_never_export_live_document(self):
        from threading import Event, Lock
        from emwat_linux.libreoffice_adapter import _DocumentCloseListener

        class FlakyDocument:
            def __init__(self):
                self.attempts = 0

            def storeToURL(self, _url, _properties):
                self.attempts += 1
                raise RuntimeError("must_not_be_called_from_query_closing")

        document = FlakyDocument()
        closed = Event()
        listener = _DocumentCloseListener(
            document,
            "file:///tmp/emwat-last-saved.doc",
            closed.set,
            (),
            Lock(),
            Event(),
        )

        listener.queryClosing(None, False)
        self.assertEqual(document.attempts, 0)
        self.assertFalse(closed.is_set())

        # A Cancel leaves Writer alive; a subsequent close attempt still must
        # not export uncommitted document bytes.
        listener.queryClosing(None, False)
        self.assertEqual(document.attempts, 0)
        self.assertFalse(closed.is_set())
        listener.notifyClosed(None)
        self.assertTrue(closed.is_set())


class RecoveryWorkerTests(unittest.TestCase):
    def test_worker_retries_transient_error_and_persists_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "recovery"
            work_dir = Path(temporary) / "work"
            work_dir.mkdir()
            store = RecoverySnapshotStore(root)
            session_id = store.create_session()
            payload = _CFB_SIGNATURE + b"periodic-recovery-fixture"

            class FlakyDocument:
                def __init__(self):
                    self.attempts = 0

                def storeToURL(self, url, _properties):
                    self.attempts += 1
                    if self.attempts == 1:
                        raise RuntimeError("transient_uno_snapshot_failure")
                    destination = Path(unquote(urlparse(url).path))
                    destination.write_bytes(payload)

            document = FlakyDocument()
            handle = _OfficeHandle(
                process=None,
                document=document,
                close_listener=None,
                work_dir=work_dir,
                recovery_session_id=session_id,
            )
            adapter = LibreOfficeAdapter(
                recovery_store=store,
                recovery_interval_seconds=0.01,
            )
            worker = Thread(target=adapter._recovery_loop, args=(handle,), daemon=True)
            handle.recovery_thread = worker
            worker.start()
            try:
                deadline = time.monotonic() + 3
                snapshots = store.list_snapshots()
                # The worker commits the snapshot before clearing the previous
                # transient error. Wait for both observable success conditions;
                # seeing the catalog entry alone can race the error-state update.
                while (
                    (not snapshots or handle.recovery_error is not None)
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.01)
                    snapshots = store.list_snapshots()
                self.assertTrue(snapshots, "recovery_worker_did_not_persist_snapshot")
                self.assertGreaterEqual(document.attempts, 2)
                self.assertIsNone(handle.recovery_error)
                self.assertEqual(store.load_snapshot(session_id), payload)
            finally:
                handle.recovery_stop.set()
                worker.join(timeout=2)
            self.assertFalse(worker.is_alive())


@unittest.skipUnless(
    os.environ.get("EMWAT_RUN_LIBREOFFICE_INTEGRATION") == "1"
    and shutil.which("soffice"),
    "LibreOffice integration dependencies are not installed",
)
class LibreOfficeIntegrationTests(unittest.TestCase):
    def test_primary_profile_adapter_shares_one_office_across_two_documents(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>shared office fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )

        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={},
            settings=(),
            fields=(),
            optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-primary-office-") as directory:
            profile_root = Path(directory) / "profile"

            def available_probe(_path):
                return PrimaryProfileProbe(
                    "available", True, True, True, False, False
                )

            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
                use_primary_profile=True,
                primary_profile_root=profile_root,
                primary_profile_probe=available_probe,
            )
            first = None
            second = None
            try:
                first = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                recovery_reader = RecoverySnapshotStore()
                active_entry = next(
                    item for item in recovery_reader.list_snapshots()
                    if item.session_id == first.recovery_session_id
                )
                self.assertTrue(active_entry.active)
                with self.assertRaisesRegex(
                    RecoveryStoreError, "recovery_session_active"
                ):
                    recovery_reader.remove_session(first.recovery_session_id)
                second = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                manager = adapter._primary_profile_manager
                self.assertIsNotNone(manager)
                self.assertIs(first.process, second.process)
                self.assertIs(first.context, second.context)
                self.assertIs(first.desktop, second.desktop)
                self.assertEqual(manager.active_session_count, 2)

                first.document.close(True)
                adapter.wait_for_close(first)
                adapter.export_final_document(first)
                self.assertNotIn(
                    first.recovery_session_id,
                    {item.session_id for item in recovery_reader.list_snapshots()},
                )
                self.assertEqual(manager.active_session_count, 1)
                self.assertTrue(
                    manager.is_process_alive(second.process),
                    "closing the first document stopped the shared office process",
                )
                self.assertIn(
                    "shared office fixture",
                    second.document.getText().getString(),
                )

                second.document.close(True)
                adapter.wait_for_close(second)
                adapter.export_final_document(second)
                self.assertEqual(manager.active_session_count, 0)
                adapter.shutdown()
                self.assertFalse(manager.is_process_alive())
            finally:
                for handle in (first, second):
                    if handle is not None and not handle.closed.is_set():
                        try:
                            handle.document.close(True)
                            adapter.wait_for_close(handle)
                            adapter.export_final_document(handle)
                        except Exception:
                            try:
                                adapter._cleanup(handle)
                            except Exception:
                                pass
                try:
                    adapter.shutdown()
                except Exception:
                    pass

    def test_primary_profile_bootstraps_missing_profile_without_resetting_user_data(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>first use profile fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )
        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={}, settings=(), fields=(), optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config, document_bytes=archive.getvalue(),
            sign_data_text="", extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-profile-first-use-") as directory:
            profile_root = Path(directory) / "profile"
            self.assertFalse(profile_root.exists())
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
                use_primary_profile=True,
                primary_profile_root=profile_root,
            )
            handle = None
            try:
                handle = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                manager = adapter._primary_profile_manager
                self.assertTrue(
                    (profile_root / "user" / "registrymodifications.xcu").is_file(),
                    "first-use bootstrap did not initialize the primary profile",
                )
                self.assertTrue(manager.process_owned)
                self.assertEqual(manager.active_session_count, 1)
                self.assertIn("first use profile fixture", handle.document.getText().getString())
                handle.document.close(True)
                adapter.wait_for_close(handle)
                adapter.export_final_document(handle)
            finally:
                adapter.shutdown()
            self.assertFalse(manager.is_process_alive())
            self.assertFalse(manager.process_owned)

    def test_primary_profile_open_failure_releases_only_failed_document_lease(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as invalid_docx:
            invalid_docx.writestr("not-a-word-document.txt", "invalid fixture")
        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={},
            settings=(),
            fields=(),
            optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-primary-open-failure-") as directory:
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=10,
                use_primary_profile=True,
                primary_profile_root=Path(directory) / "profile",
                primary_profile_probe=lambda _path: PrimaryProfileProbe(
                    "available", True, True, True, False, False
                ),
            )
            manager = adapter._primary_profile_manager
            self.assertIsNotNone(manager)
            try:
                with self.assertRaises(Exception):
                    adapter.open_document(
                        request, on_modified=lambda: 1, on_saved=lambda: None
                    )
                self.assertEqual(manager.active_session_count, 0)
                self.assertTrue(manager.process_owned)
                self.assertTrue(
                    manager.is_process_alive(),
                    "failed document open incorrectly stopped the shared office process",
                )
            finally:
                adapter.shutdown()
            self.assertFalse(manager.is_process_alive())
            self.assertFalse(manager.process_owned)

    def test_primary_profile_conflict_never_attaches_to_or_stops_existing_office(self):
        with tempfile.TemporaryDirectory(prefix="emwat-primary-profile-conflict-") as directory:
            profile_root = Path(directory) / "profile"
            initialized = subprocess.run(
                [
                    "soffice",
                    "--headless",
                    "--terminate_after_init",
                    f"-env:UserInstallation={profile_root.as_uri()}",
                ],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
            )
            self.assertEqual(initialized.returncode, 0)
            self.assertTrue(
                (profile_root / "user" / "registrymodifications.xcu").is_file(),
                "LibreOffice did not initialize the isolated primary-profile fixture",
            )

            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
                listener.bind(("127.0.0.1", 0))
                port = int(listener.getsockname()[1])
            accept = (
                f"--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ServiceManager"
            )
            existing_office = subprocess.Popen(
                [
                    "soffice",
                    "--headless",
                    "--nodefault",
                    "--norestore",
                    accept,
                    f"-env:UserInstallation={profile_root.as_uri()}",
                ],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            try:
                deadline = time.monotonic() + 15
                report = probe_primary_profile(profile_root)
                while (
                    report.status == "available"
                    and existing_office.poll() is None
                    and time.monotonic() < deadline
                ):
                    time.sleep(0.05)
                    report = probe_primary_profile(profile_root)
                self.assertIsNone(
                    existing_office.poll(),
                    "existing LibreOffice process exited before owning the profile",
                )
                self.assertIn(
                    report.status,
                    {"locked_or_stale", "process_detected"},
                    f"probe did not detect the existing primary-profile owner: {report.status}",
                )

                spawned = []
                manager = PrimaryProfileOfficeManager(
                    profile_root=profile_root,
                    process_factory=lambda *args, **kwargs: spawned.append((args, kwargs)),
                    connector=lambda *_args: self.fail("manager must not connect to an existing office"),
                    probe=probe_primary_profile,
                    headless=True,
                )
                with self.assertRaises(PrimaryProfileConflict) as raised:
                    manager.acquire()
                self.assertIn(
                    raised.exception.status,
                    {"locked_or_stale", "process_detected"},
                )
                self.assertEqual(spawned, [], "manager spawned a competing office process")
                self.assertFalse(manager.process_owned)
                self.assertIsNone(
                    existing_office.poll(),
                    "profile conflict handling terminated the existing desktop office",
                )
            finally:
                _stop_process(
                    existing_office,
                    terminate_timeout=5,
                    kill_timeout=5,
                )

    def test_legacy_doc_protect_form_is_detected_after_real_writer_export(self):
        import uno

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>legacy protection fixture</w:t></w:r></w:p><w:sectPr/></w:body></w:document>',
            )
        source_request = EditWordDocumentRequest(
            config=parse_word_config(base64.b64encode(
                '<word-document status="edit"/>'.encode("utf-8")
            ).decode("ascii")),
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-legacy-protection-") as directory:
            protected_path = Path(directory) / "protected-legacy.doc"
            first_adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
                recovery_interval_seconds=100,
            )
            first = None
            try:
                first = first_adapter.open_document(
                    source_request, on_modified=lambda: 1, on_saved=lambda: None
                )
                settings = first.document.createInstance(
                    "com.sun.star.document.Settings"
                )
                settings.setPropertyValue("ProtectForm", True)
                hash_property = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
                hash_property.Name = "FormPasswordHash"
                hash_property.Value = 123456789
                existing_bag = tuple(first.document.getPropertyValue("InteropGrabBag"))
                first.document.setPropertyValue(
                    "InteropGrabBag", existing_bag + (hash_property,)
                )
                filter_property = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
                filter_property.Name = "FilterName"
                filter_property.Value = "MS Word 97"
                overwrite_property = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
                overwrite_property.Name = "Overwrite"
                overwrite_property.Value = True
                first.document.storeToURL(
                    protected_path.resolve().as_uri(),
                    (filter_property, overwrite_property),
                )
                self.assertTrue(protected_path.is_file())
                self.assertTrue(protected_path.read_bytes().startswith(_CFB_SIGNATURE))
                first.document.close(True)
                first_adapter.wait_for_close(first)
                first_adapter._cleanup(first)
            finally:
                if first is not None and not first.closed.is_set():
                    try:
                        first.document.close(True)
                        first_adapter.wait_for_close(first)
                        first_adapter._cleanup(first)
                    except Exception:
                        pass
                first_adapter.shutdown()

            protected_bytes = protected_path.read_bytes()
            protected_request = EditWordDocumentRequest(
                config=source_request.config,
                document_bytes=protected_bytes,
                sign_data_text="",
                extra_parameters={},
            )
            second_adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
                recovery_interval_seconds=100,
            )
            second = None
            try:
                second = second_adapter.open_document(
                    protected_request, on_modified=lambda: 1, on_saved=lambda: None
                )
                self.assertTrue(second.word_protection_report.is_protected)
                self.assertIn("writer_protect_form", second.word_protection_report.sources)
                self.assertIn(
                    "legacy_doc_form_password_hash",
                    second.word_protection_report.sources,
                )
                self.assertEqual(second.word_config_apply_error, "document_protected")
                self.assertEqual(second.saved_document_path.read_bytes(), protected_bytes)
                second.document.close(True)
                second_adapter.wait_for_close(second)
                returned = second_adapter.export_final_document(second)
                self.assertEqual(returned, protected_bytes)
            finally:
                if second is not None and not second.closed.is_set():
                    try:
                        second.document.close(True)
                        second_adapter.wait_for_close(second)
                        second_adapter.export_final_document(second)
                    except Exception:
                        try:
                            second_adapter._cleanup(second)
                        except Exception:
                            pass
                second_adapter.shutdown()

    def test_word_document_protection_overrides_edit_status_for_auto_field_writes(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/_rels/document.xml.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/settings.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:documentProtection w:edit="readOnly" w:enforcement="1"/>'
                '</w:settings>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:bookmarkStart w:id="0" w:name="Subject"/>'
                '<w:r><w:t>original protected subject</w:t></w:r>'
                '<w:bookmarkEnd w:id="0"/></w:p><w:sectPr/></w:body></w:document>',
            )
        original = archive.getvalue()
        config = parse_word_config(base64.b64encode(
            '<word-document status="edit">'
            '<fields><field id="Subject" mimetype="text/plain">MUST NOT BE APPLIED</field></fields>'
            '</word-document>'.encode("utf-8")
        ).decode("ascii"))
        self.assertTrue(config.is_editable)
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=original,
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-word-protected-edit-") as directory:
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
                recovery_interval_seconds=0.1,
            )
            handle = None
            try:
                handle = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                self.assertFalse(handle.read_only)
                self.assertTrue(handle.word_protection_report.inspection_available)
                self.assertTrue(handle.word_protection_report.is_protected)
                self.assertEqual(handle.word_protection_report.mode, "readOnly")
                self.assertEqual(handle.word_config_apply_error, "document_protected")
                self.assertIsNone(handle.word_config_apply_report)
                self.assertIsNone(handle.recovery_thread)
                self.assertIn(
                    "original protected subject",
                    handle.document.getText().getString(),
                )
                self.assertNotIn(
                    "MUST NOT BE APPLIED",
                    handle.document.getText().getString(),
                )
                # A protected document is not round-tripped just to create its
                # initial baseline; preserve the exact input until a user save.
                self.assertEqual(handle.saved_document_path.read_bytes(), original)
                handle.document.close(True)
                adapter.wait_for_close(handle)
                returned = adapter.export_final_document(handle)
                self.assertEqual(returned, original)
            finally:
                if handle is not None and not handle.closed.is_set():
                    try:
                        handle.document.close(True)
                        adapter.wait_for_close(handle)
                        adapter.export_final_document(handle)
                    except Exception:
                        try:
                            adapter._cleanup(handle)
                        except Exception:
                            pass
                adapter.shutdown()

    def test_protected_or_unknown_state_is_view_only_and_returns_original_word_bytes(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>protected view fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )
        original = archive.getvalue()
        config = parse_word_config(base64.b64encode(
            '<word-document status="protected">'
            '<permission allowSave="true" allowCopy="true" allowPrint="true"/>'
            '<fields><field id="Subject" mimetype="text/plain">MUST NOT BE APPLIED</field></fields>'
            '</word-document>'.encode("utf-8")
        ).decode("ascii"))
        self.assertTrue(config.open_read_only)
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=original,
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-protected-view-") as directory:
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
                use_primary_profile=True,
                primary_profile_root=Path(directory) / "profile",
                primary_profile_probe=lambda _path: PrimaryProfileProbe(
                    "available", True, True, True, False, False
                ),
            )
            handle = None
            try:
                handle = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                self.assertTrue(handle.read_only)
                self.assertEqual(handle.word_config_apply_error, "document_read_only")
                self.assertIn(
                    "protected view fixture",
                    handle.document.getText().getString(),
                )
                self.assertNotIn(
                    "MUST NOT BE APPLIED",
                    handle.document.getText().getString(),
                )
                # The read-only path stores the exact incoming payload as its
                # confirmed state; it must not serialize the document via Writer.
                self.assertEqual(handle.saved_document_path.read_bytes(), original)
                handle.document.close(True)
                adapter.wait_for_close(handle)
                returned = adapter.export_final_document(handle)
                self.assertEqual(returned, original)
            finally:
                if handle is not None and not handle.closed.is_set():
                    try:
                        handle.document.close(True)
                        adapter.wait_for_close(handle)
                        adapter.export_final_document(handle)
                    except Exception:
                        try:
                            adapter._cleanup(handle)
                        except Exception:
                            pass
                adapter.shutdown()

    def test_explicit_word_config_text_range_update_on_real_uno_bookmark(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:bookmarkStart w:id="1" w:name="EMWATSubject"/>'
                '<w:r><w:t>fixture-placeholder</w:t></w:r>'
                '<w:bookmarkEnd w:id="1"/></w:p><w:sectPr/></w:body></w:document>',
            )

        config = parse_word_config(base64.b64encode(
            '<word-document status="edit"><fields><field id="Subject" mimetype="text/plain">'
            'موضوع آزمایشی</field></fields></word-document>'.encode("utf-8")
        ).decode("ascii"))
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        adapter = LibreOfficeAdapter(
            headless=True,
            connect_timeout_seconds=30,
            close_timeout_seconds=10,
        )
        handle = adapter.open_document(
            request, on_modified=lambda: 1, on_saved=lambda: None
        )
        try:
            bookmark = handle.document.getBookmarks().getByName("EMWATSubject")
            target_range = bookmark.getAnchor()
            self.assertEqual(target_range.getString(), "fixture-placeholder")

            applied = adapter.apply_word_config_text_ranges(
                handle, config, {0: target_range}
            )

            self.assertEqual(applied, (0,))
            self.assertEqual(target_range.getString(), "موضوع آزمایشی")
            self.assertIn("موضوع آزمایشی", handle.document.getText().getString())

            # Confirm the direct XTextRange replacement survives a real Writer
            # save/export and a fresh reopen, not merely the in-memory proxy.
            handle.document.store()
            handle.document.close(True)
            adapter.wait_for_close(handle)
            roundtrip_payload = adapter.export_final_document(handle)
            self.assertTrue(roundtrip_payload.startswith(_CFB_SIGNATURE))
            self.assertIsNotNone(
                handle.process.poll(),
                "libreoffice_process_not_stopped_after_final_export",
            )

            roundtrip_request = EditWordDocumentRequest(
                config=config,
                document_bytes=roundtrip_payload,
                sign_data_text="",
                extra_parameters={},
            )
            roundtrip_handle = adapter.open_document(
                roundtrip_request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                self.assertIn(
                    "موضوع آزمایشی",
                    roundtrip_handle.document.getText().getString(),
                )
                roundtrip_handle.document.close(True)
                adapter.wait_for_close(roundtrip_handle)
                adapter.export_final_document(roundtrip_handle)
                self.assertIsNotNone(
                    roundtrip_handle.process.poll(),
                    "libreoffice_process_not_stopped_after_roundtrip_export",
                )
            finally:
                if roundtrip_handle.process.poll() is None:
                    adapter._cleanup(roundtrip_handle)
        finally:
            if handle.process.poll() is None:
                try:
                    handle.document.close(True)
                    adapter.wait_for_close(handle)
                except Exception:
                    adapter._cleanup(handle)


    def test_native_receivers_result_text_is_written_to_exact_docinfo_anchor(self):
        from emwat_linux.word_config_apply import apply_exact_word_config_fields
        from emwat_linux.writer_inspector import inspect_writer_document

        # Start from a minimal DOCX, then create real Writer DocInfo.Custom
        # fields through UNO. A docProps/custom.xml property by itself does not
        # guarantee that Writer imports a corresponding DOCPROPERTY field.
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Writer field fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )

        config = parse_word_config(base64.b64encode(
            '<word-document status="edit"><fields><field id="Receivers" mimetype="text/plain">'
            'نام گیرنده</field><field id="ccReceivers" mimetype="text/plain">'
            'رونوشت</field><field id="LetterRegistrationDate" mimetype="text/plain">'
            '1405/09/30</field><field id="LetterRegistrationNo" mimetype="text/plain">'
            '01-02-1405</field><field id="ProduceDate" mimetype="text/plain">'
            '1405/09/29</field><field id="LetterProducerName" mimetype="text/plain">'
            'نام تولیدکننده</field><field id="letterId" mimetype="text/plain">'
            'A/123</field></fields></word-document>'.encode("utf-8")
        ).decode("ascii"))
        empty_config = parse_word_config(base64.b64encode(
            b'<word-document status="edit"><fields></fields></word-document>'
        ).decode("ascii"))
        adapter = LibreOfficeAdapter(
            headless=True,
            connect_timeout_seconds=30,
            close_timeout_seconds=10,
        )
        handle = adapter.open_document(
            EditWordDocumentRequest(
                config=empty_config,
                document_bytes=archive.getvalue(),
                sign_data_text="",
                extra_parameters={},
            ),
            on_modified=lambda: 1,
            on_saved=lambda: None,
        )
        try:
            user_properties = (
                handle.document.getDocumentProperties().getUserDefinedProperties()
            )
            for name, value in (
                ("Receivers", "old"),
                ("ccReceivers", "oldcc"),
                ("ProduceDate", "oldproducedate"),
                ("LetterProducerName", "oldproducer"),
                ("letterId", "oldletterid"),
                ("rtldate", "1"),
            ):
                user_properties.addProperty(name, 0, value)

            text = handle.document.getText()
            for name in (
                "Receivers",
                "ccReceivers",
                "LetterRegistrationDate",
                "LetterRegistrationNo",
                "ProduceDate",
                "LetterProducerName",
                "letterId",
            ):
                field = handle.document.createInstance(
                    "com.sun.star.text.TextField.DocInfo.Custom"
                )
                field.setPropertyValue("Name", name)
                cursor = text.createTextCursor()
                cursor.gotoEnd(False)
                text.insertTextContent(cursor, field, False)
                text.insertString(cursor, " ", False)

            initial_catalog = inspect_writer_document(handle.document)
            names_by_property = {
                item.custom_property_name: item
                for item in initial_catalog.text_fields
                if item.custom_property_name is not None
            }
            for field_name in (
                "Receivers",
                "ccReceivers",
                "LetterRegistrationDate",
                "LetterRegistrationNo",
                "ProduceDate",
                "LetterProducerName",
                "letterId",
            ):
                self.assertIn(field_name, names_by_property)

            report = apply_exact_word_config_fields(
                handle.document, config, initial_catalog
            )
            self.assertEqual(
                report.updated_result_text_field_ids,
                ("Receivers", "ccReceivers", "LetterRegistrationDate", "LetterRegistrationNo"),
            )
            self.assertEqual(
                report.updated_field_ids,
                ("ProduceDate", "LetterProducerName", "letterId"),
            )
            self.assertIsNone(report.native_result_text_update_error)
            for field_name in ("Receivers", "ccReceivers"):
                self.assertIsNotNone(
                    names_by_property[field_name].paragraph_adjustment
                )
                self.assertIsNotNone(
                    names_by_property[field_name].paragraph_writing_mode
                )

            rendered = handle.document.getText().getString()
            self.assertIn("نام گیرنده", rendered)
            self.assertIn("رونوشت", rendered)
            # The Writer fixture does not establish the native Windows
            # RtlDate runtime gate; date and number components must remain
            # exactly as supplied by Almas.
            self.assertIn("1405/09/30", rendered)
            self.assertIn("01-02-1405", rendered)
            self.assertIn("1405/09/29", rendered)
            self.assertIn("نام تولیدکننده", rendered)
            self.assertIn("A/123", rendered)
            self.assertNotIn("old", rendered)

            # Save through Writer and verify that the returned legacy DOC
            # preserves the inserted result text across a fresh open.
            handle.document.store()
            handle.document.close(True)
            adapter.wait_for_close(handle)
            returned = adapter.export_final_document(handle)
            reopened = adapter.open_document(
                EditWordDocumentRequest(
                    config=empty_config,
                    document_bytes=returned,
                    sign_data_text="",
                    extra_parameters={},
                ),
                on_modified=lambda: 1,
                on_saved=lambda: None,
            )
            try:
                reopened_text = reopened.document.getText().getString()
                for expected in (
                    "نام گیرنده",
                    "رونوشت",
                    "1405/09/30",
                    "01-02-1405",
                    "1405/09/29",
                    "نام تولیدکننده",
                    "A/123",
                ):
                    self.assertIn(expected, reopened_text)
                # A later Almas invocation may carry changed role selections
                # and the newly assigned final letter number. Re-apply a second
                # WordConfig to the returned document and prove the imported
                # Writer fields remain addressable after the first write/save.
                second_config = parse_word_config(base64.b64encode(
                    '<word-document status="edit"><fields><field id="Receivers" mimetype="text/plain">'
                    'گیرنده دوم</field><field id="ccReceivers" mimetype="text/plain">'
                    'رونوشت دوم</field><field id="LetterRegistrationDate" mimetype="text/plain">'
                    '1405/10/01</field><field id="LetterRegistrationNo" mimetype="text/plain">'
                    '02-03-1405</field><field id="ProduceDate" mimetype="text/plain">'
                    '1405/10/01</field><field id="LetterProducerName" mimetype="text/plain">'
                    'تهیه‌کننده دوم</field><field id="letterId" mimetype="text/plain">'
                    'B/456</field></fields></word-document>'.encode("utf-8")
                ).decode("ascii"))
                second_catalog = inspect_writer_document(reopened.document)
                second_report = apply_exact_word_config_fields(
                    reopened.document, second_config, second_catalog
                )
                self.assertEqual(
                    second_report.updated_result_text_field_ids,
                    ("Receivers", "ccReceivers"),
                )
                self.assertEqual(
                    second_report.updated_field_ids,
                    ("LetterRegistrationDate", "LetterRegistrationNo", "ProduceDate", "LetterProducerName", "letterId"),
                )
                second_rendered = reopened.document.getText().getString()
                for expected in (
                    "گیرنده دوم", "رونوشت دوم", "1405/10/01",
                    "02-03-1405", "تهیه‌کننده دوم", "B/456",
                ):
                    self.assertIn(expected, second_rendered)
                for stale in ("نام گیرنده", "نام تولیدکننده", "A/123"):
                    self.assertNotIn(stale, second_rendered)

                reopened.document.store()
                reopened.document.close(True)
                adapter.wait_for_close(reopened)
                returned_after_second_update = adapter.export_final_document(reopened)

                third_open = adapter.open_document(
                    EditWordDocumentRequest(
                        config=empty_config,
                        document_bytes=returned_after_second_update,
                        sign_data_text="",
                        extra_parameters={},
                    ),
                    on_modified=lambda: 1,
                    on_saved=lambda: None,
                )
                try:
                    final_text = third_open.document.getText().getString()
                    for expected in (
                        "گیرنده دوم", "رونوشت دوم", "1405/10/01",
                        "02-03-1405", "تهیه‌کننده دوم", "B/456",
                    ):
                        self.assertIn(expected, final_text)
                    third_open.document.close(True)
                    adapter.wait_for_close(third_open)
                    adapter.export_final_document(third_open)
                finally:
                    if third_open.process.poll() is None:
                        adapter._cleanup(third_open)
            finally:
                if reopened.process.poll() is None:
                    adapter._cleanup(reopened)
        finally:
            if handle.process.poll() is None:
                try:
                    handle.document.close(True)
                    adapter.wait_for_close(handle)
                except Exception:
                    adapter._cleanup(handle)

    def test_real_uno_document_flows_through_loopback_bridge(self):
        class AutoClosingAdapter(LibreOfficeAdapter):
            def wait_for_close(self, handle):
                handle.document.close(True)
                return super().wait_for_close(handle)

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>EMWAT handler integration</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )

        config = base64.b64encode(
            b'<word-document status="edit"><fields/></word-document>'
        ).decode("ascii")
        body = base64.b64encode(archive.getvalue()).decode("ascii")
        call_xml = (
            '<emwat version="1.0"><method class="EditWordDocument">'
            f'<param name="wordConfig">{config}</param>'
            f'<param name="wordBody">{body}</param>'
            '<param name="signData"></param>'
            '</method></emwat>'
        ).encode("utf-8")
        adapter = AutoClosingAdapter(
            headless=True,
            connect_timeout_seconds=30,
            close_timeout_seconds=10,
        )
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as port_socket:
            port_socket.bind(("127.0.0.1", 0))
            port = int(port_socket.getsockname()[1])
        local_origin = f"http://127.0.0.1:{port}"
        cancel_calls = []
        server = create_libreoffice_bridge_server(
            allowed_origins=frozenset({local_origin}),
            allowed_parent_origins=frozenset({"https://almas.example.test"}),
            office_adapter=adapter,
            # This synthetic-only branch must stay unreachable in the known
            # successful fixture; it is not an Almas cancellation contract.
            cancel_response_factory=lambda result, request: (
                cancel_calls.append((result, request))
                or BridgeResponse(
                    b"synthetic-cancel",
                    content_type="text/plain",
                    status=409,
                )
            ),
            port=port,
        )
        runtime = BridgeRuntime(server)
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=40)
        try:
            runtime.start()
            connection.request(
                "POST",
                "/?invoke=54321",
                body=call_xml,
                headers={
                    "Content-Type": "text/plain;charset=UTF-8",
                    "Origin": local_origin,
                },
            )
            response = connection.getresponse()
            response_body = response.read()
            self.assertEqual(response.status, 200)
            self.assertEqual(
                response.getheader("Content-Type"), WORD_RESPONSE_CONTENT_TYPE
            )
            self.assertEqual(
                response.getheader("Access-Control-Allow-Origin"), local_origin
            )
            self.assertEqual(cancel_calls, [])
        finally:
            connection.close()
            runtime.close()

        root = ET.fromstring(response_body)
        self.assertEqual(root.tag, "response-word")
        self.assertEqual(root.attrib.get("status"), "success")
        result_type = root.find("./return-types/type")
        self.assertIsNotNone(result_type)
        self.assertEqual(result_type.attrib.get("mimetype"), "application/msword")
        self.assertEqual(result_type.attrib.get("encryption"), "base64")
        returned_document = base64.b64decode(result_type.text or "", validate=True)
        self.assertTrue(returned_document.startswith(_CFB_SIGNATURE))

    def test_read_only_request_keeps_original_payload_and_does_not_reserialize(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>read-only fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )

        original_payload = archive.getvalue()
        config = parse_word_config(base64.b64encode(
            '<word-document status="view"><permission allowSave="true"/>'
            '<fields><field id="LetterSubject" mimetype="text/plain">must-not-apply</field>'
            '</fields></word-document>'.encode("utf-8")
        ).decode("ascii"))
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=original_payload,
            sign_data_text="",
            extra_parameters={},
        )
        recovery_temp = tempfile.TemporaryDirectory()
        self.addCleanup(recovery_temp.cleanup)
        recovery_store = RecoverySnapshotStore(Path(recovery_temp.name) / "recovery")
        adapter = LibreOfficeAdapter(
            headless=True,
            connect_timeout_seconds=30,
            close_timeout_seconds=10,
            recovery_store=recovery_store,
        )
        handle = adapter.open_document(
            request, on_modified=lambda: 1, on_saved=lambda: None
        )
        try:
            self.assertTrue(handle.document.isReadonly())
            self.assertEqual(handle.saved_document_path.read_bytes(), original_payload)
            self.assertEqual(
                recovery_store.load_snapshot(handle.recovery_session_id),
                original_payload,
            )
            self.assertEqual(handle.word_config_apply_error, "document_read_only")
            self.assertEqual(handle.document.getText().getString(), "read-only fixture")
            handle.document.close(True)
            adapter.wait_for_close(handle)
            returned = adapter.export_final_document(handle)
            self.assertEqual(returned, original_payload)
        finally:
            if handle.process.poll() is None:
                adapter._cleanup(handle)

    def test_open_close_and_export_docx_as_legacy_word(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:bookmarkStart w:id="1" w:name="LetterSubject"/>'
                '<w:r><w:t>EMWAT integration fixture</w:t></w:r>'
                '<w:bookmarkEnd w:id="1"/></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  EMWATIntegrationMarker  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>initial-fixture-value</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )
            docx.writestr(
                "docProps/custom.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="EMWATIntegrationMarker">'
                '<vt:lpwstr>initial-fixture-value</vt:lpwstr></property></Properties>',
            )

        request = EditWordDocumentRequest(
            config=WordDocumentConfig(
                root_attributes={"status": "edit"},
                permissions={},
                settings=(),
                fields=(),
                optional_attributes=(),
                requested_types=(),
            ),
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        recovery_temp = tempfile.TemporaryDirectory()
        self.addCleanup(recovery_temp.cleanup)
        recovery_store = RecoverySnapshotStore(Path(recovery_temp.name) / "recovery")
        adapter = LibreOfficeAdapter(
            headless=True,
            connect_timeout_seconds=30,
            close_timeout_seconds=10,
            recovery_store=recovery_store,
            recovery_interval_seconds=0.2,
        )
        saved_events = []
        handle = adapter.open_document(
            request,
            on_modified=lambda: 1,
            on_saved=lambda: saved_events.append("saved"),
        )
        try:
            # Recovery must exist immediately after open, before the first
            # periodic timer tick, so a short-lived failed session is recoverable.
            immediate_snapshots = recovery_store.list_snapshots()
            self.assertTrue(immediate_snapshots, "initial_recovery_baseline_missing")
            self.assertEqual(immediate_snapshots[0].session_id, handle.recovery_session_id)
            self.assertEqual(
                recovery_store.load_snapshot(handle.recovery_session_id),
                handle.saved_document_path.read_bytes(),
            )
            self.assertIsNotNone(handle.word_writer_evidence)
            self.assertIsNone(handle.word_writer_evidence_error)
            self.assertEqual(handle.word_writer_evidence.fields, ())
            self.assertIsNotNone(handle.template_mapping_inventory)
            self.assertIsNone(handle.template_mapping_inventory_error)
            self.assertFalse(
                handle.template_mapping_inventory.property_order_equivalence_verified
            )
            self.assertEqual(
                handle.template_mapping_inventory.unassociated_config_field_ids, ()
            )
            user_properties = handle.document.getDocumentProperties().getUserDefinedProperties()
            self.assertEqual(
                user_properties.getPropertyValue("EMWATIntegrationMarker"),
                "initial-fixture-value",
            )
            adapter.apply_custom_property_updates(
                handle,
                {"EMWATIntegrationMarker": "updated-fixture-value"},
            )
            self.assertEqual(
                user_properties.getPropertyValue("EMWATIntegrationMarker"),
                "updated-fixture-value",
            )
            self.assertIn(
                "updated-fixture-value",
                handle.document.getText().getString(),
            )
            property_info_order = tuple(
                str(item.Name) for item in user_properties.getPropertySetInfo().getProperties()
            )
            catalog = adapter.inspect_document(handle)
            self.assertEqual(
                catalog.custom_document_properties_in_info_order,
                property_info_order,
            )
            self.assertIn("LetterSubject", catalog.bookmarks)
            self.assertIn("EMWATIntegrationMarker", catalog.custom_document_properties)
            self.assertIn(
                "EMWATIntegrationMarker",
                tuple(
                    field.custom_property_name
                    for field in catalog.text_fields
                    if field.custom_property_name is not None
                ),
            )
            with handle.snapshot_lock:
                text = handle.document.getText()
                text.insertString(text.getEnd(), " periodic recovery dirty-state marker", False)
                modified_before_recovery = handle.document.isModified()
            self.assertTrue(modified_before_recovery)
            deadline = time.monotonic() + 10
            snapshots = recovery_store.list_snapshots()
            while not snapshots and time.monotonic() < deadline:
                time.sleep(0.05)
                snapshots = recovery_store.list_snapshots()
            self.assertTrue(snapshots, "periodic_recovery_snapshot_not_created")
            self.assertEqual(snapshots[0].session_id, handle.recovery_session_id)
            self.assertTrue(
                recovery_store.load_snapshot(handle.recovery_session_id).startswith(_CFB_SIGNATURE)
            )
            self.assertEqual(saved_events, [])
            with handle.snapshot_lock:
                self.assertEqual(handle.document.isModified(), modified_before_recovery)

            # Explicitly save the edited document. The adapter must capture
            # this confirmed state before the later close handoff.
            handle.document.store()
            self.assertEqual(saved_events, ["saved"])
            self.assertEqual(
                recovery_store.load_snapshot(handle.recovery_session_id),
                handle.saved_document_path.read_bytes(),
            )
            handle.document.close(True)
            close_event = adapter.wait_for_close(handle)
            self.assertEqual(close_event.disposition, CloseDisposition.CLOSED)
            output = adapter.export_final_document(handle)
            self.assertTrue(output.startswith(_CFB_SIGNATURE))
            self.assertEqual(recovery_store.list_snapshots(), ())

            # The real EMWAT request carries a legacy OLE/CFB .doc, not DOCX.
            # Reopen the exported CFB payload to verify the actual input path.
            roundtrip_request = EditWordDocumentRequest(
                config=request.config,
                document_bytes=output,
                sign_data_text=request.sign_data_text,
                extra_parameters=request.extra_parameters,
            )
            roundtrip_handle = adapter.open_document(
                roundtrip_request,
                on_modified=lambda: 1,
                on_saved=lambda: None,
            )
            try:
                self.assertEqual(roundtrip_handle.source_path.suffix, ".doc")
                self.assertIn(
                    "EMWAT integration fixture",
                    roundtrip_handle.document.getText().getString(),
                )
                roundtrip_properties = (
                    roundtrip_handle.document.getDocumentProperties()
                    .getUserDefinedProperties()
                )
                self.assertEqual(
                    roundtrip_properties.getPropertyValue("EMWATIntegrationMarker"),
                    "updated-fixture-value",
                )
                roundtrip_catalog = adapter.inspect_document(roundtrip_handle)
                self.assertIn("LetterSubject", roundtrip_catalog.bookmarks)
                roundtrip_handle.document.close(True)
                roundtrip_close = adapter.wait_for_close(roundtrip_handle)
                self.assertEqual(roundtrip_close.disposition, CloseDisposition.CLOSED)
                final_roundtrip = adapter.export_final_document(roundtrip_handle)
                self.assertTrue(final_roundtrip.startswith(_CFB_SIGNATURE))
                self.assertEqual(recovery_store.list_snapshots(), ())
            finally:
                if roundtrip_handle.process.poll() is None:
                    adapter._cleanup(roundtrip_handle)
        finally:
            if handle.process.poll() is None:
                adapter._cleanup(handle)



    def test_native_input_field_content_update_preserves_field_object(self):
        from emwat_linux.word_config_apply import apply_exact_word_config_fields
        from emwat_linux.writer_inspector import inspect_writer_document

        # A Word Field.Result.Text fallback may import as Writer TextField.Input,
        # not DocInfo.Custom. Probe the actual UNO Content setter without
        # enabling a production mapping or guessing a field destination.
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Input field fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )

        config = parse_word_config(base64.b64encode(
            '<word-document status="edit"><fields><field id="LetterRegistrationDate" '
            'mimetype="text/plain">1405/09/30</field></fields></word-document>'
            .encode("utf-8")
        ).decode("ascii"))
        empty_config = parse_word_config(base64.b64encode(
            b'<word-document status="edit"><fields></fields></word-document>'
        ).decode("ascii"))
        adapter = LibreOfficeAdapter(
            headless=True,
            connect_timeout_seconds=30,
            close_timeout_seconds=10,
        )
        handle = adapter.open_document(
            EditWordDocumentRequest(
                config=empty_config,
                document_bytes=archive.getvalue(),
                sign_data_text="",
                extra_parameters={},
            ),
            on_modified=lambda: 1,
            on_saved=lambda: None,
        )
        try:
            text = handle.document.getText()
            input_field = handle.document.createInstance(
                "com.sun.star.text.TextField.Input"
            )
            input_field.setPropertyValue("Content", "LetterRegistrationDate")
            cursor = text.createTextCursor()
            cursor.gotoEnd(False)
            text.insertTextContent(cursor, input_field, False)

            catalog = inspect_writer_document(handle.document)
            input_metadata = tuple(
                item for item in catalog.text_fields
                if "com.sun.star.text.TextField.Input" in item.supported_services
            )
            self.assertEqual(len(input_metadata), 1)
            self.assertIn("Content", input_metadata[0].property_names)
            self.assertEqual(input_metadata[0].anchor_marker_kind, "letter_registration_date")

            # The current production path must remain diagnostic-only for this
            # unproven Writer destination. The report must expose the exact,
            # unique candidate rather than silently updating it.
            report = apply_exact_word_config_fields(handle.document, config, catalog)
            self.assertEqual(report.updated_result_text_field_ids, ())
            self.assertEqual(
                tuple(item["field_id"] for item in report.native_result_text_candidates),
                ("LetterRegistrationDate",),
            )
            self.assertTrue(report.native_result_text_candidates[0]["content_property_available"])

            # Probe UNO's field-specific Content property (not anchor.setString),
            # then ensure the field object survives save/export/reopen.
            enumeration = handle.document.getTextFields().createEnumeration()
            live_input = None
            while enumeration.hasMoreElements():
                candidate = enumeration.nextElement()
                if "com.sun.star.text.TextField.Input" in tuple(
                    candidate.getSupportedServiceNames()
                ):
                    live_input = candidate
                    break
            self.assertIsNotNone(live_input)
            live_input.setPropertyValue("Content", "1405/09/30")
            self.assertEqual(live_input.getPropertyValue("Content"), "1405/09/30")
            self.assertIn("1405/09/30", handle.document.getText().getString())
            self.assertEqual(
                sum(
                    1 for field in inspect_writer_document(handle.document).text_fields
                    if "com.sun.star.text.TextField.Input" in field.supported_services
                ),
                1,
            )

            handle.document.store()
            handle.document.close(True)
            adapter.wait_for_close(handle)
            returned = adapter.export_final_document(handle)
            reopened = adapter.open_document(
                EditWordDocumentRequest(
                    config=empty_config,
                    document_bytes=returned,
                    sign_data_text="",
                    extra_parameters={},
                ),
                on_modified=lambda: 1,
                on_saved=lambda: None,
            )
            try:
                reopened_inputs = tuple(
                    field for field in inspect_writer_document(reopened.document).text_fields
                    if "com.sun.star.text.TextField.Input" in field.supported_services
                )
                # LibreOffice's legacy Word export does not preserve this
                # Input-field service. The visible value survives as document
                # text, but the field object is flattened; this is not a safe
                # production mapping for repeated Almas updates.
                self.assertEqual(reopened_inputs, ())
                reopened_text = reopened.document.getText().getString()
                self.assertIn("1405/09/30", reopened_text)
                self.assertNotIn("LetterRegistrationDate", reopened_text)
                reopened.document.close(True)
                adapter.wait_for_close(reopened)
                adapter.export_final_document(reopened)
            finally:
                if reopened.process.poll() is None:
                    adapter._cleanup(reopened)
        finally:
            if handle.process.poll() is None:
                adapter._cleanup(handle)


    def test_insert_inline_graphic_at_named_docproperty_field_result_end(self):

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Before signature </w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY SignOfSenderEnd \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>image-placeholder</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                '<w:r><w:t> after signature</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )
            docx.writestr(
                "docProps/custom.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="SignOfSenderEnd">'
                '<vt:lpwstr>image-placeholder</vt:lpwstr></property></Properties>',
            )

        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={},
            settings=(),
            fields=(),
            optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-signature-anchor-") as directory:
            png_path = Path(directory) / "signature.png"
            png_path.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
            ))
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
            )
            handle = adapter.open_document(
                request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                fields = handle.document.getTextFields().createEnumeration()
                target = None
                while fields.hasMoreElements():
                    candidate = fields.nextElement()
                    if (
                        "com.sun.star.text.TextField.DocInfo.Custom"
                        in tuple(candidate.getSupportedServiceNames())
                        and candidate.getPropertyValue("Name") == "SignOfSenderEnd"
                    ):
                        target = candidate
                        break
                self.assertIsNotNone(target, "named_docproperty_field_not_imported")
                anchor = target.getAnchor()
                self.assertIsNotNone(anchor, "named_docproperty_field_anchor_missing")
                before = adapter.inspect_document(handle)
                field_before = next(
                    item for item in before.text_fields
                    if item.custom_property_name == "SignOfSenderEnd"
                )
                self.assertTrue(field_before.anchor_present)

                self.assertIsNotNone(field_before.anchor_start_offset)
                self.assertIsNotNone(field_before.anchor_text_length_chars)
                insertion = adapter.insert_writer_graphic_at_docproperty_result_end(
                    handle,
                    "SignOfSenderEnd",
                    png_path,
                    width=1000,
                    height=1000,
                )
                expected_field_end = (
                    field_before.anchor_start_offset
                    + field_before.anchor_text_length_chars
                )
                self.assertEqual(
                    insertion.expected_anchor_offset,
                    expected_field_end,
                )
                self.assertEqual(
                    insertion.inserted_anchor_offset,
                    expected_field_end,
                )
                self.assertTrue(insertion.graphic_name)

                after = adapter.inspect_document(handle)
                self.assertEqual(len(after.graphic_object_details), 1)
                inserted = next(
                    item for item in after.graphic_object_details
                    if item.name == insertion.graphic_name
                )
                self.assertTrue(inserted.anchor_present)
                self.assertEqual(inserted.anchor_type, "AS_CHARACTER")
                self.assertTrue(inserted.visible)
                self.assertTrue(inserted.graphic_data_available)
                self.assertEqual(
                    inserted.anchor_start_offset,
                    field_before.anchor_start_offset + field_before.anchor_text_length_chars,
                    "graphic_not_inserted_at_named_field_result_end",
                )
                self.assertIn(
                    "SignOfSenderEnd",
                    tuple(
                        item.custom_property_name
                        for item in after.text_fields
                        if item.custom_property_name is not None
                    ),
                )
                field_after = next(
                    item for item in after.text_fields
                    if item.custom_property_name == "SignOfSenderEnd"
                )
                self.assertEqual(
                    field_after.anchor_start_offset,
                    field_before.anchor_start_offset,
                )
                self.assertEqual(
                    field_after.anchor_text_length_chars,
                    field_before.anchor_text_length_chars,
                )

                # Exercise the production replacement primitive on the
                # existing graphic: it must change the payload without
                # moving the imported Word picture away from the field end.
                from emwat_linux.word_assets import (
                    WriterGraphicUpdate,
                    apply_writer_graphic_updates,
                )
                replacement_payload = base64.b64decode(
                    "iVBORw0KGgoAAAANSUhEUgAAAHgAAAAoCAIAAAC6iKlyAAAAZElEQVR4nO3QAQkAIADAMEMYzLAGtIXCHTzA2Zhr60Lj+cEngQbdCjToVqBBtwINuhVo0K1Ag24FGnQr0KBbgQbdCjToVqBBtwINuhVo0K1Ag24FGnQr0KBbgQbdCjToVqBBtzrNcIMtKeWPjwAAAABJRU5ErkJggg=="
                )
                updated_names = apply_writer_graphic_updates(
                    handle.document,
                    (
                        WriterGraphicUpdate(
                            field_index=0,
                            field_id="SignOfSenderEnd",
                            target_name=inserted.name,
                            mimetype="image/png",
                            data=replacement_payload,
                            occurrence_index=0,
                        ),
                    ),
                    Path(handle.work_dir) / "signature-assets",
                )
                self.assertEqual(updated_names, (inserted.name,))
                after_update = adapter.inspect_document(handle)
                updated_graphic = next(
                    item for item in after_update.graphic_object_details
                    if item.name == inserted.name
                )
                self.assertEqual(
                    updated_graphic.anchor_start_offset,
                    inserted.anchor_start_offset,
                    "graphic_update_moved_existing_anchor",
                )
                self.assertTrue(updated_graphic.graphic_data_available)

                handle.document.store()
                handle.document.close(True)
                adapter.wait_for_close(handle)
                exported = adapter.export_final_document(handle)
                reopened = adapter.open_document(
                    EditWordDocumentRequest(
                        config=config,
                        document_bytes=exported,
                        sign_data_text="",
                        extra_parameters={},
                    ),
                    on_modified=lambda: 1,
                    on_saved=lambda: None,
                )
                try:
                    reopened_catalog = adapter.inspect_document(reopened)
                    self.assertEqual(
                        len(reopened_catalog.graphic_object_details),
                        1,
                        "inline_signature_graphic_lost_on_legacy_word_roundtrip",
                    )
                    self.assertTrue(
                        reopened_catalog.graphic_object_details[0].graphic_data_available
                    )
                finally:
                    if reopened.process.poll() is None:
                        adapter._cleanup(reopened)
            finally:
                if handle.process.poll() is None:
                    adapter._cleanup(handle)


    def test_draw_uno_can_rasterize_signature_bitmap_with_rtl_caption(self):
        # Feasibility gate only: this proves the installed LibreOffice renderer
        # can composite an image and Persian RTL text into one JPEG. It is not
        # wired into automatic signature materialization until native layout
        # geometry and the Word-to-Writer occurrence mapping are proven.
        # DejaVu Sans is only a CI fallback; this does not validate the optional
        # Nazanin/Titr/Times New Roman font metrics or native ImageEn line layout.
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>signature rasterizer fixture</w:t></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )

        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={},
            settings=(),
            fields=(),
            optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-signature-draw-rasterizer-") as directory:
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
            )
            handle = adapter.open_document(
                request, on_modified=lambda: 1, on_saved=lambda: None
            )
            draw_document = None
            try:
                import uno

                draw_document = handle.desktop.loadComponentFromURL(
                    "private:factory/sdraw", "_blank", 0, ()
                )
                self.assertIsNotNone(draw_document, "draw_document_not_created")
                page = draw_document.getDrawPages().getByIndex(0)
                # 20,108 x 6,879 hundredths of a millimetre exports to
                # 760 x 260 pixels at LibreOffice's 96-DPI default.
                page.Width = 20108
                page.Height = 6879

                svg_path = Path(directory) / "signature-source.svg"
                svg_path.write_text(
                    '<svg xmlns="http://www.w3.org/2000/svg" width="520" height="180" viewBox="0 0 520 180">'
                    '<path d="M18 130 C55 8 92 168 140 72 S235 12 275 112 S390 18 500 92" '
                    'fill="none" stroke="#000" stroke-width="6" stroke-linecap="round"/>'
                    '</svg>',
                    encoding="utf-8",
                )
                provider = handle.context.ServiceManager.createInstanceWithContext(
                    "com.sun.star.graphic.GraphicProvider", handle.context
                )
                graphic = provider.queryGraphic(
                    (
                        adapter._property(
                            uno,
                            "URL",
                            uno.systemPathToFileUrl(str(svg_path)),
                        ),
                    )
                )
                self.assertIsNotNone(graphic, "signature_svg_not_loaded")

                image_shape = draw_document.createInstance(
                    "com.sun.star.drawing.GraphicObjectShape"
                )
                image_shape.Graphic = graphic
                image_position = uno.createUnoStruct("com.sun.star.awt.Point")
                image_position.X = 200
                image_position.Y = 2200
                image_size = uno.createUnoStruct("com.sun.star.awt.Size")
                image_size.Width = 13000
                image_size.Height = 4500
                image_shape.Position = image_position
                image_shape.Size = image_size
                page.add(image_shape)

                caption = "امضای مدیر و مسئول دفتر"
                text_shape = draw_document.createInstance(
                    "com.sun.star.drawing.TextShape"
                )
                text_position = uno.createUnoStruct("com.sun.star.awt.Point")
                text_position.X = 200
                text_position.Y = 350
                text_size = uno.createUnoStruct("com.sun.star.awt.Size")
                text_size.Width = 19000
                text_size.Height = 1300
                text_shape.Position = text_position
                text_shape.Size = text_size
                page.add(text_shape)
                text_shape.getText().setString(caption)
                cursor = text_shape.getText().createTextCursor()
                cursor.CharFontName = "DejaVu Sans"
                cursor.CharHeight = 24
                cursor.CharColor = 0
                text_shape.ParaAdjust = uno.Enum(
                    "com.sun.star.style.ParagraphAdjust", "RIGHT"
                )
                text_shape.WritingMode = 1  # RL_TB
                text_shape.TextVerticalAdjust = 0  # TOP

                self.assertEqual(text_shape.getText().getString(), caption)
                self.assertEqual(page.getCount(), 2)

                output_path = Path(directory) / "signature-composite.jpg"
                draw_document.storeToURL(
                    uno.systemPathToFileUrl(str(output_path)),
                    (
                        adapter._property(uno, "FilterName", "draw_jpg_Export"),
                        adapter._property(uno, "Overwrite", True),
                    ),
                )
                payload = output_path.read_bytes()
                self.assertEqual(payload[:2], b"\xff\xd8")
                self.assertGreater(len(payload), 2000)

                # The Draw JPEG filter currently emits JFIF density at 96 DPI;
                # native ImageEn output instead carries the source DPI.
                jfif_density = None
                jfif_offset = 2
                while jfif_offset + 16 <= len(payload):
                    if payload[jfif_offset] != 0xFF:
                        jfif_offset += 1
                        continue
                    jfif_marker = payload[jfif_offset + 1]
                    jfif_length = int.from_bytes(
                        payload[jfif_offset + 2:jfif_offset + 4], "big"
                    )
                    if (
                        jfif_marker == 0xE0
                        and payload[jfif_offset + 4:jfif_offset + 9] == b"JFIF\x00"
                    ):
                        jfif_density = (
                            payload[jfif_offset + 11],
                            int.from_bytes(payload[jfif_offset + 12:jfif_offset + 14], "big"),
                            int.from_bytes(payload[jfif_offset + 14:jfif_offset + 16], "big"),
                        )
                        break
                    if jfif_length < 2:
                        break
                    jfif_offset += 2 + jfif_length
                self.assertEqual(jfif_density, (1, 96, 96))

                # Read JPEG SOF dimensions without adding an image dependency.
                dimensions = None
                offset = 2
                while offset + 9 < len(payload):
                    if payload[offset] != 0xFF:
                        offset += 1
                        continue
                    marker = payload[offset + 1]
                    if marker in (
                        0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                        0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
                    ):
                        dimensions = (
                            int.from_bytes(payload[offset + 7:offset + 9], "big"),
                            int.from_bytes(payload[offset + 5:offset + 7], "big"),
                        )
                        break
                    if marker in (0xD8, 0xD9):
                        offset += 2
                        continue
                    segment_length = int.from_bytes(
                        payload[offset + 2:offset + 4], "big"
                    )
                    if segment_length < 2:
                        break
                    offset += 2 + segment_length
                self.assertEqual(dimensions, (760, 260))
            finally:
                if draw_document is not None:
                    try:
                        draw_document.close(True)
                    except Exception:
                        pass
                if handle.process.poll() is None:
                    adapter._cleanup(handle)


    def test_inspect_text_frame_nested_field_and_graphic_without_values(self):
        import uno

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Frame host</w:t></w:r></w:p><w:sectPr/></w:body></w:document>',
            )

        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={},
            settings=(),
            fields=(),
            optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-text-frame-inventory-") as directory:
            png_path = Path(directory) / "frame-image.png"
            png_path.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
            ))
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
            )
            handle = adapter.open_document(
                request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                document = handle.document
                user_properties = document.getDocumentProperties().getUserDefinedProperties()
                user_properties.addProperty("SignOfSignerStart0", 0, "start-value-0")
                user_properties.addProperty("SignOfSignerEnd0", 0, "private-field-value")
                user_properties.addProperty("SignOfSignerStart1", 0, "start-value-1")
                user_properties.addProperty("SignOfSignerEnd1", 0, "private-field-value-1")
                user_properties.addProperty("OtherFrameMarker", 0, "other-private-value")

                frame = document.createInstance("com.sun.star.text.TextFrame")
                frame.setPropertyValue("Width", 5000)
                frame.setPropertyValue("Height", 3000)
                frame.setPropertyValue(
                    "AnchorType",
                    uno.Enum("com.sun.star.text.TextContentAnchorType", "AT_PARAGRAPH"),
                )
                document_text = document.getText()
                document_cursor = document_text.createTextCursor()
                document_text.insertTextContent(document_cursor, frame, False)

                frame_text = frame.getText()
                frame_text.setString("same frame content")
                def insert_custom_field(text_object, field_name):
                    field = document.createInstance(
                        "com.sun.star.text.TextField.DocInfo.Custom"
                    )
                    field.setPropertyValue("Name", field_name)
                    cursor = text_object.createTextCursor()
                    cursor.gotoEnd(False)
                    text_object.insertTextContent(cursor, field, False)
                    return field

                def insert_frame_graphic(text_object):
                    graphic = document.createInstance(
                        "com.sun.star.text.TextGraphicObject"
                    )
                    graphic.setPropertyValue("GraphicURL", png_path.as_uri())
                    graphic.setPropertyValue(
                        "AnchorType",
                        uno.Enum("com.sun.star.text.TextContentAnchorType", "AS_CHARACTER"),
                    )
                    graphic.setPropertyValue("Width", 1000)
                    graphic.setPropertyValue("Height", 1000)
                    cursor = text_object.createTextCursor()
                    cursor.gotoEnd(False)
                    text_object.insertTextContent(cursor, graphic, False)
                    return graphic

                insert_custom_field(frame_text, "SignOfSignerStart0")
                insert_custom_field(frame_text, "SignOfSignerEnd0")
                first_graphic = insert_frame_graphic(frame_text)
                insert_custom_field(frame_text, "SignOfSignerStart1")
                insert_custom_field(frame_text, "SignOfSignerEnd1")
                second_graphic = insert_frame_graphic(frame_text)

                # A second frame has identical text but a different field
                # marker and no graphic. Its XText proxy must not be confused
                # with the first frame's XText when UNO proxy equality is unavailable.
                second_frame = document.createInstance("com.sun.star.text.TextFrame")
                second_frame.setPropertyValue("Width", 5000)
                second_frame.setPropertyValue("Height", 3000)
                second_frame.setPropertyValue(
                    "AnchorType",
                    uno.Enum("com.sun.star.text.TextContentAnchorType", "AT_PARAGRAPH"),
                )
                second_frame_cursor = document.getText().createTextCursor()
                document.getText().insertTextContent(second_frame_cursor, second_frame, False)
                second_frame_text = second_frame.getText()
                second_frame_text.setString("same frame content")
                second_field = document.createInstance("com.sun.star.text.TextField.DocInfo.Custom")
                second_field.setPropertyValue("Name", "OtherFrameMarker")
                second_field_cursor = second_frame_text.createTextCursor()
                second_field_cursor.gotoEnd(False)
                second_frame_text.insertTextContent(second_field_cursor, second_field, False)

                frame_name = frame.getName()
                second_frame_name = second_frame.getName()
                catalog = adapter.inspect_document(handle)
                self.assertEqual(len(catalog.text_frame_details), 2)
                frames_by_name = {item.name: item for item in catalog.text_frame_details}
                inspected_frame = frames_by_name[frame_name]
                other_frame = frames_by_name[second_frame_name]
                self.assertEqual(len(inspected_frame.contained_text_fields), 4)
                self.assertEqual(len(other_frame.contained_text_fields), 1)
                self.assertEqual(len(inspected_frame.contained_graphic_objects), 2)
                self.assertEqual(len(other_frame.contained_graphic_objects), 0)
                self.assertEqual(
                    {
                        field.custom_property_name
                        for field in inspected_frame.contained_text_fields
                    },
                    {
                        "SignOfSignerStart0",
                        "SignOfSignerEnd0",
                        "SignOfSignerStart1",
                        "SignOfSignerEnd1",
                    },
                )
                self.assertEqual(
                    other_frame.contained_text_fields[0].custom_property_name,
                    "OtherFrameMarker",
                )
                mapping_xml = (
                    "<word-document><fields>"
                    "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"
                    "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>"
                    "</fields></word-document>"
                )
                mapping_config = parse_word_config(
                    base64.b64encode(mapping_xml.encode("utf-8")).decode("ascii")
                )
                mapping_report = inspect_word_image_mapping(mapping_config, catalog)
                self.assertEqual(len(mapping_report.candidates), 2)
                self.assertEqual(
                    {item.match_kind for item in mapping_report.candidates},
                    {"text_frame_field_end_anchor"},
                )
                self.assertEqual(
                    {item.writer_text_frame_name for item in mapping_report.candidates},
                    {frame_name},
                )
                candidates_by_member = {
                    item.matched_member: item for item in mapping_report.candidates
                }
                graphics_by_name = {
                    item.name: item for item in inspected_frame.contained_graphic_objects
                }
                self.assertEqual(
                    set(candidates_by_member),
                    {"SignOfSignerEnd0", "SignOfSignerEnd1"},
                )
                self.assertEqual(
                    {
                        member: candidate.writer_graphic_name
                        for member, candidate in candidates_by_member.items()
                    },
                    {
                        "SignOfSignerEnd0": first_graphic.getName(),
                        "SignOfSignerEnd1": second_graphic.getName(),
                    },
                )
                self.assertEqual(
                    graphics_by_name[first_graphic.getName()].coincident_field_names,
                    ("SignOfSignerEnd0",),
                )
                self.assertEqual(
                    graphics_by_name[second_graphic.getName()].coincident_field_names,
                    ("SignOfSignerEnd1",),
                )
                self.assertEqual(mapping_report.ambiguous_image_field_indices, ())
                self.assertEqual(mapping_report.unmatched_image_field_indices, ())
                self.assertTrue(
                    all(
                        field.relative_start_offset is not None
                        for field in inspected_frame.contained_text_fields
                    )
                )
                portion_diagnostics = []
                paragraph_enumeration = frame_text.createEnumeration()
                while paragraph_enumeration.hasMoreElements():
                    paragraph = paragraph_enumeration.nextElement()
                    portion_enumeration = paragraph.createEnumeration()
                    while portion_enumeration.hasMoreElements():
                        portion = portion_enumeration.nextElement()
                        try:
                            portion_type = portion.getPropertyValue("TextPortionType")
                        except Exception:
                            portion_type = "unavailable"
                        portion_diagnostics.append(str(portion_type))
                global_graphic_names = tuple(catalog.graphic_objects)
                self.assertEqual(
                    len(inspected_frame.contained_graphic_objects),
                    2,
                    msg=(
                        f"portion_diagnostics={portion_diagnostics!r}; "
                        f"global_graphic_names={global_graphic_names!r}"
                    ),
                )
                for inspected_graphic in inspected_frame.contained_graphic_objects:
                    self.assertTrue(inspected_graphic.graphic_data_available)
                    self.assertIsNotNone(inspected_graphic.relative_start_offset)
                    self.assertIsInstance(inspected_graphic.relative_start_offset, int)
                self.assertNotIn("private-field-value", repr(inspected_frame))
                self.assertNotIn(png_path.as_uri(), repr(inspected_frame))
            finally:
                adapter._cleanup(handle)

    def test_two_signer_rtl_separators_block_partial_multi_segment_mapping(self):
        import uno
        from emwat_linux.image_mapping import inspect_word_image_mapping
        from emwat_linux.word_config import parse_word_config

        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
            docx.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                '</Types>',
            )
            docx.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                '</Relationships>',
            )
            docx.writestr(
                "word/document.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                '<w:body><w:p><w:r><w:t>Frame host</w:t></w:r></w:p><w:sectPr/></w:body></w:document>',
            )

        config = WordDocumentConfig(
            root_attributes={"status": "edit"},
            permissions={},
            settings=(),
            fields=(),
            optional_attributes=(),
            requested_types=(),
        )
        request = EditWordDocumentRequest(
            config=config,
            document_bytes=archive.getvalue(),
            sign_data_text="",
            extra_parameters={},
        )
        with tempfile.TemporaryDirectory(prefix="emwat-rtl-multi-image-frame-") as directory:
            png_path = Path(directory) / "frame-image.png"
            png_path.write_bytes(base64.b64decode(
                "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
            ))
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
            )
            handle = adapter.open_document(
                request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                document = handle.document
                user_properties = document.getDocumentProperties().getUserDefinedProperties()
                user_properties.addProperty("SignOfSignerEnd0", 0, "private-field-value")
                user_properties.addProperty("SignOfSignerEnd1", 0, "private-field-value-1")

                frame = document.createInstance("com.sun.star.text.TextFrame")
                frame.setPropertyValue("Width", 5000)
                frame.setPropertyValue("Height", 3000)
                frame.setPropertyValue(
                    "AnchorType",
                    uno.Enum("com.sun.star.text.TextContentAnchorType", "AT_PARAGRAPH"),
                )
                document_text = document.getText()
                document_cursor = document_text.createTextCursor()
                document_text.insertTextContent(document_cursor, frame, False)

                frame_text = frame.getText()
                frame_text.setString("synthetic native signature frame")
                field = document.createInstance(
                    "com.sun.star.text.TextField.DocInfo.Custom"
                )
                field.setPropertyValue("Name", "SignOfSignerEnd0")
                field_cursor = frame_text.createTextCursor()
                field_cursor.gotoEnd(False)
                frame_text.insertTextContent(field_cursor, field, False)

                def insert_graphic():
                    graphic = document.createInstance(
                        "com.sun.star.text.TextGraphicObject"
                    )
                    graphic.setPropertyValue("GraphicURL", png_path.as_uri())
                    graphic.setPropertyValue(
                        "AnchorType",
                        uno.Enum("com.sun.star.text.TextContentAnchorType", "AS_CHARACTER"),
                    )
                    graphic.setPropertyValue("Width", 1000)
                    graphic.setPropertyValue("Height", 1000)
                    cursor = frame_text.createTextCursor()
                    cursor.gotoEnd(False)
                    frame_text.insertTextContent(cursor, graphic, False)
                    return graphic

                first_graphic = insert_graphic()
                separator_cursor = frame_text.createTextCursor()
                separator_cursor.gotoEnd(False)
                frame_text.insertString(separator_cursor, " \u200f", False)
                second_graphic = insert_graphic()

                second_field = document.createInstance(
                    "com.sun.star.text.TextField.DocInfo.Custom"
                )
                second_field.setPropertyValue("Name", "SignOfSignerEnd1")
                second_field_cursor = frame_text.createTextCursor()
                second_field_cursor.gotoEnd(False)
                frame_text.insertTextContent(second_field_cursor, second_field, False)

                third_graphic = insert_graphic()
                second_separator_cursor = frame_text.createTextCursor()
                second_separator_cursor.gotoEnd(False)
                frame_text.insertString(second_separator_cursor, " \u200f", False)
                fourth_graphic = insert_graphic()

                frame_name = frame.getName()
                catalog = adapter.inspect_document(handle)
                inspected_frame = next(
                    item for item in catalog.text_frame_details if item.name == frame_name
                )
                graphics_by_name = {
                    item.name: item for item in inspected_frame.contained_graphic_objects
                }
                self.assertEqual(len(inspected_frame.contained_graphic_objects), 4)
                self.assertEqual(
                    graphics_by_name[first_graphic.getName()].coincident_field_names,
                    ("SignOfSignerEnd0",),
                )
                self.assertEqual(
                    graphics_by_name[second_graphic.getName()].coincident_field_names,
                    (),
                )
                self.assertEqual(
                    graphics_by_name[third_graphic.getName()].coincident_field_names,
                    ("SignOfSignerEnd1",),
                )
                self.assertEqual(
                    graphics_by_name[fourth_graphic.getName()].coincident_field_names,
                    (),
                )
                self.assertEqual(frame_text.getString().count("\u200f"), 2)

                mapping_xml = (
                    "<word-document><fields>"
                    "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"
                    "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>"
                    "</fields></word-document>"
                )
                mapping_config = parse_word_config(
                    base64.b64encode(mapping_xml.encode("utf-8")).decode("ascii")
                )
                mapping_report = inspect_word_image_mapping(mapping_config, catalog)
                self.assertEqual(mapping_report.candidates, ())
                self.assertEqual(mapping_report.ambiguous_image_field_indices, (0, 1))
                self.assertEqual(mapping_report.unmatched_image_field_indices, ())
                self.assertNotIn("private-field-value", repr(inspected_frame))
                self.assertNotIn("private-field-value-1", repr(inspected_frame))
                self.assertNotIn("\u200f", repr(inspected_frame))
                self.assertNotIn(png_path.as_uri(), repr(inspected_frame))
            finally:
                adapter._cleanup(handle)

    def test_import_cached_includepicture_graphic_at_named_docproperty_result_end(self):
        from emwat_linux.image_mapping import inspect_word_image_mapping
        from emwat_linux.word_config import parse_word_config

        with tempfile.TemporaryDirectory(prefix="emwat-cached-includepicture-") as directory:
            root = Path(directory)
            import struct
            import zlib

            def png_pixel(red: int, green: int, blue: int) -> bytes:
                def chunk(kind: bytes, data: bytes) -> bytes:
                    body = kind + data
                    return struct.pack(">I", len(data)) + body + struct.pack(
                        ">I", zlib.crc32(body) & 0xFFFFFFFF
                    )

                return (
                    b"\x89PNG\r\n\x1a\n"
                    + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                    + chunk(b"IDAT", zlib.compress(b"\x00" + bytes((red, green, blue))))
                    + chunk(b"IEND", b"")
                )

            # The imported cached graphic and replacement deliberately differ.
            png_payload = png_pixel(0, 0, 255)
            replacement_png_payload = png_pixel(255, 0, 0)
            png_path = root / "signature.png"
            png_path.write_bytes(png_payload)
            image_uri = png_path.as_uri()

            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
                docx.writestr(
                    "[Content_Types].xml",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                    '<Default Extension="xml" ContentType="application/xml"/>'
                    '<Default Extension="png" ContentType="image/png"/>'
                    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                    '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
                    '</Types>',
                )
                docx.writestr(
                    "_rels/.rels",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
                    '</Relationships>',
                )
                docx.writestr(
                    "word/_rels/document.xml.rels",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>'
                    '</Relationships>',
                )
                docx.writestr(
                    "word/media/image1.png",
                    png_payload,
                )
                docx.writestr(
                    "word/document.xml",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<w:document '
                    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
                    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                    '<w:body><w:p>'
                    '<w:r><w:t>Before </w:t></w:r>'
                    '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                    '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY SignOfSenderStart </w:instrText></w:r>'
                    '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                    '<w:r><w:t>STA</w:t></w:r>'
                    '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                    '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                    '<w:r><w:instrText xml:space="preserve"> INCLUDEPICTURE "</w:instrText></w:r>'
                    '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                    '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY SignOfSenderEnd </w:instrText></w:r>'
                    '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                    f'<w:r><w:t>{image_uri}</w:t></w:r>'
                    '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                    '<w:r><w:instrText xml:space="preserve">" \\d</w:instrText></w:r>'
                    '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                    '<w:r><w:drawing><wp:inline>'
                    '<wp:extent cx="1270000" cy="254000"/>'
                    '<wp:docPr id="1" name="Picture 1"/>'
                    '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                    '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                    '<pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="signature.png"/><pic:cNvPicPr/></pic:nvPicPr>'
                    '<pic:blipFill><a:blip r:embed="rId1"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                    '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="1270000" cy="254000"/></a:xfrm>'
                    '<a:prstGeom prst="rect"/></pic:spPr></pic:pic>'
                    '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
                    '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                    '<w:r><w:t> After</w:t></w:r>'
                    '</w:p><w:sectPr/></w:body></w:document>',
                )
                docx.writestr(
                    "docProps/custom.xml",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                    'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
                    '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="SignOfSenderStart">'
                    '<vt:lpwstr>STA</vt:lpwstr></property>'
                    f'<property fmtid="{{D5CDD505-2E9C-101B-9397-08002B2CF9AE}}" pid="3" name="SignOfSenderEnd">'
                    f'<vt:lpwstr>{image_uri}</vt:lpwstr></property></Properties>',
                )

            config_xml = (
                "<word-document status=\"edit\"><fields>"
                "<field id='SignOfSenderStart†SignOfSenderEnd' "
                "mimetype='image/png' paramId='signData' encryption='base64' separator='|'/>"
                "</fields></word-document>"
            )
            config = parse_word_config(base64.b64encode(config_xml.encode()).decode())
            request = EditWordDocumentRequest(
                config=config,
                document_bytes=archive.getvalue(),
                sign_data_text="",
                extra_parameters={},
            )
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
            )
            handle = adapter.open_document(
                request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                catalog = adapter.inspect_document(handle)
                end_field = next(
                    item for item in catalog.text_fields
                    if item.custom_property_name == "SignOfSenderEnd"
                )
                self.assertIsNotNone(end_field.anchor_start_offset)
                self.assertIsNotNone(end_field.anchor_text_length_chars)
                self.assertEqual(len(catalog.graphic_object_details), 1)
                cached_graphic = catalog.graphic_object_details[0]
                self.assertTrue(cached_graphic.anchor_present)
                self.assertEqual(cached_graphic.anchor_type, "AS_CHARACTER")
                self.assertTrue(cached_graphic.graphic_data_available)
                self.assertEqual(
                    cached_graphic.anchor_start_offset,
                    end_field.anchor_start_offset + end_field.anchor_text_length_chars,
                    "imported_cached_graphic_not_at_docproperty_result_end",
                )

                mapping = inspect_word_image_mapping(config, catalog)
                self.assertEqual(len(mapping.candidates), 1)
                self.assertEqual(mapping.candidates[0].matched_member, "SignOfSenderEnd")
                self.assertEqual(
                    mapping.candidates[0].match_kind,
                    "twin_end_anchor_offset",
                )
                self.assertEqual(
                    mapping.candidates[0].writer_graphic_name,
                    cached_graphic.name,
                )

                # Exercise the actual imported cached INCLUDEPICTURE object,
                # not a synthetic Writer graphic. The explicit target comes
                # from this fixture's unique, measured field-result endpoint;
                # it does not assert native signData occurrence equivalence.
                from emwat_linux.word_assets import WriterGraphicUpdate

                original_anchor = cached_graphic.anchor_start_offset
                original_width = cached_graphic.width
                original_height = cached_graphic.height
                adapter.apply_writer_graphic_updates(
                    handle,
                    (
                        WriterGraphicUpdate(
                            field_index=0,
                            field_id="SignOfSenderStart†SignOfSenderEnd",
                            target_name=cached_graphic.name,
                            mimetype="image/png",
                            data=replacement_png_payload,
                            occurrence_index=0,
                        ),
                    ),
                )
                def assert_replacement_media(document_handle, destination: Path) -> None:
                    uno_runtime = adapter._uno_runtime()
                    document_handle.document.storeToURL(
                        destination.as_uri(),
                        (
                            adapter._property(uno_runtime, "FilterName", "Office Open XML Text"),
                            adapter._property(uno_runtime, "Overwrite", True),
                        ),
                    )
                    with zipfile.ZipFile(destination, "r") as exported_docx:
                        media = tuple(
                            exported_docx.read(name)
                            for name in exported_docx.namelist()
                            if name.startswith("word/media/")
                        )
                    self.assertIn(
                        replacement_png_payload,
                        media,
                        "replacement_signature_payload_not_embedded",
                    )
                    # storeToURL exports a copy. Explicitly save the live
                    # Writer document as well so the adapter's confirmed-save
                    # listener captures the replacement into its MS Word 97
                    # snapshot before close. setModified(True) alone is not a save.
                    document_handle.document.setModified(True)
                    document_handle.document.store()

                assert_replacement_media(handle, root / "replacement-check.docx")
                updated_catalog = adapter.inspect_document(handle)
                updated_graphic = next(
                    item for item in updated_catalog.graphic_object_details
                    if item.name == cached_graphic.name
                )
                self.assertTrue(updated_graphic.graphic_data_available)
                self.assertEqual(updated_graphic.anchor_start_offset, original_anchor)
                self.assertEqual(updated_graphic.width, original_width)
                self.assertEqual(updated_graphic.height, original_height)
                # Some Writer builds expose the URL as write-only; the
                # readable XGraphic payload and unchanged anchor/geometry are
                # the portable post-update assertions.

                # Persist the replacement and reopen the exported document.
                handle.document.close(True)
                adapter.wait_for_close(handle)
                roundtrip_payload = adapter.export_final_document(handle)
                self.assertTrue(roundtrip_payload.startswith(_CFB_SIGNATURE))

                roundtrip_request = EditWordDocumentRequest(
                    config=config,
                    document_bytes=roundtrip_payload,
                    sign_data_text="",
                    extra_parameters={},
                )
                roundtrip_handle = adapter.open_document(
                    roundtrip_request,
                    on_modified=lambda: 1,
                    on_saved=lambda: None,
                )
                try:
                    assert_replacement_media(
                        roundtrip_handle, root / "roundtrip-check.docx"
                    )
                    roundtrip_catalog = adapter.inspect_document(roundtrip_handle)
                    self.assertEqual(len(roundtrip_catalog.graphic_object_details), 1)
                    roundtrip_graphic = roundtrip_catalog.graphic_object_details[0]
                    self.assertTrue(roundtrip_graphic.graphic_data_available)
                    roundtrip_end_field = next(
                        item for item in roundtrip_catalog.text_fields
                        if item.custom_property_name == "SignOfSenderEnd"
                    )
                    self.assertEqual(
                        roundtrip_graphic.anchor_start_offset,
                        roundtrip_end_field.anchor_start_offset
                        + roundtrip_end_field.anchor_text_length_chars,
                        "cached_includepicture_anchor_changed_after_graphic_replacement",
                    )
                    roundtrip_handle.document.close(True)
                    adapter.wait_for_close(roundtrip_handle)
                    final_roundtrip = adapter.export_final_document(roundtrip_handle)
                    self.assertTrue(final_roundtrip.startswith(_CFB_SIGNATURE))
                finally:
                    if roundtrip_handle.process.poll() is None:
                        adapter._cleanup(roundtrip_handle)
            finally:
                if handle.process.poll() is None:
                    adapter._cleanup(handle)


    def test_two_signer_cached_includepicture_anchors_map_independently(self):
        import base64
        import struct
        import zlib
        from emwat_linux.image_mapping import inspect_word_image_mapping
        from emwat_linux.word_config import parse_word_config

        def png_pixel(red: int, green: int, blue: int) -> bytes:
            def chunk(kind: bytes, data: bytes) -> bytes:
                body = kind + data
                return struct.pack(">I", len(data)) + body + struct.pack(
                    ">I", zlib.crc32(body) & 0xFFFFFFFF
                )
            return (
                b"\x89PNG\r\n\x1a\n"
                + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"\x00" + bytes((red, green, blue))))
                + chunk(b"IEND", b"")
            )

        with tempfile.TemporaryDirectory(prefix="emwat-two-signer-cached-images-") as directory:
            root = Path(directory)
            image_payloads = (png_pixel(0, 0, 255), png_pixel(0, 255, 0))
            image_paths = tuple(root / f"signature-{index}.png" for index in range(2))
            for image_path, payload in zip(image_paths, image_payloads):
                image_path.write_bytes(payload)
            image_uris = tuple(image_path.as_uri() for image_path in image_paths)
            archive = io.BytesIO()
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as docx:
                docx.writestr(
                    "[Content_Types].xml",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                    '<Default Extension="xml" ContentType="application/xml"/>'
                    '<Default Extension="png" ContentType="image/png"/>'
                    '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
                    '<Override PartName="/docProps/custom.xml" ContentType="application/vnd.openxmlformats-officedocument.custom-properties+xml"/>'
                    '</Types>',
                )
                docx.writestr(
                    "_rels/.rels",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/custom-properties" Target="docProps/custom.xml"/>'
                    '</Relationships>',
                )
                docx.writestr(
                    "word/_rels/document.xml.rels",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image1.png"/>'
                    '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/image2.png"/>'
                    '</Relationships>',
                )
                for index, payload in enumerate(image_payloads, start=1):
                    docx.writestr(f"word/media/image{index}.png", payload)

                def signature_paragraph(index: int) -> str:
                    suffix = str(index)
                    start_name = f"SignOfSignerStart{suffix}"
                    end_name = f"SignOfSignerEnd{suffix}"
                    relationship = f"rId{index + 1}"
                    image_name = f"signature-{suffix}.png"
                    return (
                        '<w:p><w:r><w:t>Signer placeholder </w:t></w:r>'
                        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                        f'<w:r><w:instrText xml:space="preserve"> DOCPROPERTY {start_name} </w:instrText></w:r>'
                        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                        f'<w:r><w:t>START{suffix}</w:t></w:r>'
                        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                        '<w:r><w:instrText xml:space="preserve"> INCLUDEPICTURE "</w:instrText></w:r>'
                        '<w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                        f'<w:r><w:instrText xml:space="preserve"> DOCPROPERTY {end_name} </w:instrText></w:r>'
                        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                        f'<w:r><w:t>{image_uris[index]}</w:t></w:r>'
                        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                        '<w:r><w:instrText xml:space="preserve">" \\d</w:instrText></w:r>'
                        '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                        '<w:r><w:drawing><wp:inline>'
                        '<wp:extent cx="1270000" cy="254000"/>'
                        f'<wp:docPr id="{index + 1}" name="Picture {index + 1}"/>'
                        '<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
                        '<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                        f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{index}" name="{image_name}"/><pic:cNvPicPr/></pic:nvPicPr>'
                        f'<pic:blipFill><a:blip r:embed="{relationship}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
                        '<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="1270000" cy="254000"/></a:xfrm>'
                        '<a:prstGeom prst="rect"/></pic:spPr></pic:pic>'
                        '</a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
                        '<w:r><w:fldChar w:fldCharType="end"/></w:r>'
                        '<w:r><w:t> End signer block</w:t></w:r></w:p>'
                    )

                docx.writestr(
                    "word/document.xml",
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
                    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
                    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
                    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture">'
                    '<w:body>' + signature_paragraph(0) + signature_paragraph(1)
                    + '<w:sectPr/></w:body></w:document>',
                )
                custom_properties = [
                    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                    'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
                ]
                for index in range(2):
                    suffix = str(index)
                    custom_properties.extend((
                        f'<property fmtid="{{D5CDD505-2E9C-101B-9397-08002B2CF9AE}}" pid="{2 + index * 2}" name="SignOfSignerStart{suffix}"><vt:lpwstr>START{suffix}</vt:lpwstr></property>',
                        f'<property fmtid="{{D5CDD505-2E9C-101B-9397-08002B2CF9AE}}" pid="{3 + index * 2}" name="SignOfSignerEnd{suffix}"><vt:lpwstr>{image_uris[index]}</vt:lpwstr></property>',
                    ))
                custom_properties.append("</Properties>")
                docx.writestr("docProps/custom.xml", "".join(custom_properties))

            config_xml = (
                "<word-document status='edit'><fields>"
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png' paramId='signData' encryption='base64' separator='|'/>"
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png' paramId='signData' encryption='base64' separator='|'/>"
                "</fields></word-document>"
            )
            config = parse_word_config(base64.b64encode(config_xml.encode()).decode())
            request = EditWordDocumentRequest(
                config=config,
                document_bytes=archive.getvalue(),
                sign_data_text="",
                extra_parameters={},
            )
            adapter = LibreOfficeAdapter(
                headless=True,
                connect_timeout_seconds=30,
                close_timeout_seconds=15,
            )
            handle = adapter.open_document(
                request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                catalog = adapter.inspect_document(handle)
                fields_by_name = {
                    item.custom_property_name: item
                    for item in catalog.text_fields
                    if item.custom_property_name is not None
                }
                self.assertEqual(len(catalog.graphic_object_details), 2)
                self.assertTrue(all(name in fields_by_name for name in (
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                    "SignOfSignerStart1", "SignOfSignerEnd1",
                )))
                graphics_by_offset = {
                    item.anchor_start_offset: item
                    for item in catalog.graphic_object_details
                }
                self.assertEqual(len(graphics_by_offset), 2)
                for index in range(2):
                    end_field = fields_by_name[f"SignOfSignerEnd{index}"]
                    self.assertIsNotNone(end_field.anchor_start_offset)
                    self.assertIsNotNone(end_field.anchor_text_length_chars)
                    expected_offset = (
                        end_field.anchor_start_offset + end_field.anchor_text_length_chars
                    )
                    self.assertIn(expected_offset, graphics_by_offset)
                mapping = inspect_word_image_mapping(config, catalog)
                self.assertEqual(len(mapping.candidates), 2, repr(mapping))
                self.assertEqual(
                    {item.field_index for item in mapping.candidates}, {0, 1}
                )
                self.assertEqual(
                    {item.match_kind for item in mapping.candidates},
                    {"twin_end_anchor_offset"},
                )
                self.assertEqual(
                    {item.matched_member for item in mapping.candidates},
                    {"SignOfSignerEnd0", "SignOfSignerEnd1"},
                )
                self.assertEqual(
                    len({item.writer_graphic_name for item in mapping.candidates}), 2
                )
                for candidate in mapping.candidates:
                    end_field = fields_by_name[candidate.matched_member]
                    expected_offset = (
                        end_field.anchor_start_offset
                        + end_field.anchor_text_length_chars
                    )
                    target_graphic = next(
                        item for item in catalog.graphic_object_details
                        if item.name == candidate.writer_graphic_name
                    )
                    self.assertEqual(
                        target_graphic.anchor_start_offset,
                        expected_offset,
                        "technical_field_range_mapped_to_wrong_cached_graphic",
                    )
                # This proves only each technical twin range's cached Writer
                # graphic anchor. It does not pair signData segments or infer
                # which signer owns either payload.
            finally:
                if handle.process.poll() is None:
                    adapter._cleanup(handle)



if __name__ == "__main__":
    unittest.main()
