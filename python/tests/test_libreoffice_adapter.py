import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
from threading import Event, Lock
from pathlib import Path

from emwat_linux.word_config import parse_word_config
from emwat_linux.writer_inspector import WriterDocumentCatalog
from emwat_linux.word_assets import WriterAssetMappingError

from emwat_linux.libreoffice_adapter import (
    LibreOfficeAdapter,
    _OfficeHandle,
    _CFB_SIGNATURE,
    _DocumentCloseListener,
    _ModifyListener,
    _file_url,
    _source_extension,
    _stop_process,
)


class FakeProperty:
    def __init__(self):
        self.Name = ""
        self.Value = None


class FakeUno:
    @staticmethod
    def createUnoStruct(_name):
        return FakeProperty()


def fake_snapshot_properties():
    filter_name = FakeProperty()
    filter_name.Name = "FilterName"
    filter_name.Value = "MS Word 97"
    overwrite = FakeProperty()
    overwrite.Name = "Overwrite"
    overwrite.Value = True
    return (filter_name, overwrite)


class FakeDocument:
    def __init__(self, *, fail=False):
        self.calls = []
        self.fail = fail

    def storeToURL(self, url, properties):
        if self.fail:
            raise RuntimeError("synthetic export error")
        self.calls.append((url, [(p.Name, p.Value) for p in properties]))


class FakeProcess:
    def __init__(self):
        self.returncode = None
        self.terminated = False
        self.killed = False
        self.wait_calls = []

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True

    def kill(self):
        self.killed = True

    def wait(self, timeout=None):
        self.wait_calls.append(timeout)
        if not self.killed:
            import subprocess
            raise subprocess.TimeoutExpired("soffice", timeout)
        self.returncode = -9
        return self.returncode


def _pid_is_live(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        state = stat[stat.rfind(")") + 2 :].split()[0]
        return state != "Z"
    except (FileNotFoundError, ProcessLookupError):
        return False


class LibreOfficeAdapterUnitTests(unittest.TestCase):
    def test_lifecycle_trace_correlates_process_and_private_group_ids(self):
        class DiagnosticSink:
            def __init__(self):
                self.events = []

            def write_office_lifecycle_event(self, **kwargs):
                self.events.append(kwargs)

        class OwnedProcess:
            pid = 4321

        adapter = LibreOfficeAdapter(diagnostics_enabled=True)
        sink = DiagnosticSink()
        adapter._diagnostics = sink
        adapter._record_lifecycle(
            "lifecycle-correlation", "process_started", process=OwnedProcess()
        )
        self.assertEqual(
            sink.events,
            [{
                "session_id": "lifecycle-correlation",
                "event": "process_started",
                "process_pid": 4321,
                "process_group_id": 4321,
            }],
        )

    def test_shared_process_cleanup_releases_only_its_document_lease(self):
        with tempfile.TemporaryDirectory(prefix="emwat-shared-cleanup-") as directory:
            lease = object()
            released = []

            class Manager:
                def release(self, value):
                    released.append(value)

                def is_process_alive(self, _process):
                    return True

            process = FakeProcess()
            handle = _OfficeHandle(
                process=process,
                document=object(),
                close_listener=None,
                work_dir=Path(directory),
                recovery_session_id="shared-cleanup",
                process_lease=lease,
                shared_process=True,
            )
            adapter = LibreOfficeAdapter()
            adapter._primary_profile_manager = Manager()
            handle.mark_closed()
            with patch("emwat_linux.libreoffice_adapter._stop_process") as stop:
                adapter._cleanup(handle)
                adapter._cleanup(handle)
            stop.assert_not_called()
            self.assertEqual(released, [lease])
            self.assertIsNone(handle.process_lease)
            self.assertIsNone(process.returncode)

    def test_cleanup_releases_recovery_lease_when_catalog_read_fails(self):
        with tempfile.TemporaryDirectory(prefix="emwat-recovery-cleanup-") as directory:
            store = Mock()
            store.has_snapshot.side_effect = RuntimeError("recovery_manifest_unreadable")
            process = FakeProcess()
            handle = _OfficeHandle(
                process=process,
                document=object(),
                close_listener=None,
                work_dir=Path(directory),
                recovery_session_id="catalog-failure",
            )
            handle.mark_closed()
            adapter = LibreOfficeAdapter()
            adapter._recovery_store = store

            with patch("emwat_linux.libreoffice_adapter._stop_process"):
                adapter._cleanup(handle)

            store.release_session_lease.assert_called_once_with("catalog-failure")
            self.assertEqual(
                str(handle.recovery_error), "recovery_manifest_unreadable"
            )

    def test_closed_session_releases_recovery_lease_before_removal(self):
        with tempfile.TemporaryDirectory(prefix="emwat-recovery-release-order-") as directory:
            store = Mock()
            store.has_snapshot.return_value = False
            handle = _OfficeHandle(
                process=FakeProcess(),
                document=object(),
                close_listener=None,
                work_dir=Path(directory),
                recovery_session_id="closed-session",
            )
            handle.mark_closed()
            adapter = LibreOfficeAdapter()
            adapter._recovery_store = store

            with patch("emwat_linux.libreoffice_adapter._stop_process"):
                adapter._cleanup(handle)

            self.assertEqual(
                [call[0] for call in store.method_calls],
                ["release_session_lease", "has_snapshot", "remove_session"],
            )
            store.release_session_lease.assert_called_once_with("closed-session")
            store.remove_session.assert_called_once_with("closed-session")

    def test_shared_cleanup_keeps_lease_when_document_close_is_unconfirmed(self):
        with tempfile.TemporaryDirectory(prefix="emwat-shared-open-") as directory:
            lease = object()
            released = []

            class Manager:
                def release(self, value):
                    released.append(value)

                def is_process_alive(self, _process):
                    return True

            handle = _OfficeHandle(
                process=FakeProcess(),
                document=object(),
                close_listener=None,
                work_dir=Path(directory),
                recovery_session_id="shared-still-open",
                process_lease=lease,
                shared_process=True,
            )
            adapter = LibreOfficeAdapter()
            adapter._primary_profile_manager = Manager()
            with self.assertRaisesRegex(RuntimeError, "document_still_open"):
                adapter._cleanup(handle)
            self.assertEqual(released, [])
            self.assertIs(handle.process_lease, lease)
            self.assertTrue(handle.work_dir.is_dir())

    def test_cleanup_failure_is_recorded_and_preserves_profile(self):
        with tempfile.TemporaryDirectory(prefix="emwat-cleanup-failure-") as directory:
            work_dir = Path(directory) / "office-session"
            work_dir.mkdir()

            class OwnedProcess:
                pid = 4322

            class DiagnosticSink:
                def __init__(self):
                    self.events = []

                def write_office_lifecycle_event(self, **kwargs):
                    self.events.append(kwargs)

            process = OwnedProcess()
            handle = _OfficeHandle(
                process=process,
                document=object(),
                close_listener=None,
                work_dir=work_dir,
                recovery_session_id="cleanup-failure",
            )
            adapter = LibreOfficeAdapter(diagnostics_enabled=True)
            sink = DiagnosticSink()
            adapter._diagnostics = sink
            with patch(
                "emwat_linux.libreoffice_adapter._stop_process",
                side_effect=RuntimeError("libreoffice_process_group_cleanup_timeout"),
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "libreoffice_process_group_cleanup_timeout"
                ):
                    adapter._cleanup(handle)

            self.assertTrue(work_dir.is_dir())
            self.assertEqual(
                [item["event"] for item in sink.events],
                ["cleanup_started", "cleanup_failed"],
            )
            self.assertTrue(
                all(
                    item["process_pid"] == 4322
                    and item["process_group_id"] == 4322
                    for item in sink.events
                )
            )

    def test_adapter_exposes_read_only_word_writer_evidence_audit(self):
        handle = _OfficeHandle(
            process=FakeProcess(),
            document=object(),
            close_listener=None,
            work_dir=Path("."),
            recovery_session_id="audit-session",
        )
        config = parse_word_config(
            __import__("base64").b64encode(
                b'<word-document><fields><field id="subject" mimetype="text/plain">secret</field><field id="primary&#8224;secondary" mimetype="text/plain">opaque</field></fields><optional-attributes><attribute id="optional"><content/></attribute></optional-attributes></word-document>'
            ).decode()
        )
        catalog = WriterDocumentCatalog(
            bookmarks=("LetterSubject",), named_ranges=(), text_sections=(),
            text_tables=(), text_frames=(), graphic_objects=(), document_indexes=(),
            text_fields=(), custom_document_properties=("LetterSubject",),
            custom_document_properties_in_info_order=("LetterSubject",),
        )
        adapter = LibreOfficeAdapter()
        with patch(
            "emwat_linux.libreoffice_adapter.inspect_writer_document",
            return_value=catalog,
        ):
            report = adapter.audit_word_writer_evidence(handle, config)

        self.assertEqual(report.fields[0].field_id, "subject")
        self.assertEqual(report.fields[1].twin_first_member, "primary")
        self.assertEqual(report.fields[1].twin_second_member, "secondary")
        self.assertTrue(report.optional_attributes[0].has_content)
        self.assertEqual(report.writer_bookmark_names, ("LetterSubject",))
        self.assertNotIn("secret", repr(report))
        with self.assertRaisesRegex(TypeError, "invalid_word_document_config"):
            adapter.audit_word_writer_evidence(handle, object())

    def test_open_inventory_capture_is_read_only_and_value_free(self):
        handle = _OfficeHandle(
            process=FakeProcess(), document=object(), close_listener=None,
            work_dir=Path("."), recovery_session_id="inventory-capture",
        )
        config = parse_word_config(
            __import__("base64").b64encode(
                b'<word-document><fields><field id="subject">private-value</field></fields></word-document>'
            ).decode()
        )
        catalog = WriterDocumentCatalog(
            bookmarks=(), named_ranges=(), text_sections=(), text_tables=(),
            text_frames=(), graphic_objects=(), document_indexes=(), text_fields=(),
            custom_document_properties=(),
            custom_document_properties_in_info_order=(),
        )
        adapter = LibreOfficeAdapter()
        with patch("emwat_linux.libreoffice_adapter.inspect_writer_document", return_value=catalog):
            adapter._capture_word_writer_evidence(handle, config)
        self.assertIsNotNone(handle.word_writer_evidence)
        self.assertIsNone(handle.word_writer_evidence_error)
        self.assertIsNotNone(handle.word_config_field_catalog)
        self.assertEqual(
            handle.word_config_field_catalog.unknown_fields,
            ((0, "subject"),),
        )
        self.assertIsNotNone(handle.word_asset_inventory)
        self.assertNotIn("private-value", repr(handle.word_writer_evidence))
        self.assertIsNotNone(handle.template_mapping_inventory)
        self.assertIsNone(handle.template_mapping_inventory_error)
        self.assertIsNotNone(handle.word_image_mapping_inventory)
        self.assertIsNone(handle.word_image_mapping_inventory_error)
        self.assertEqual(
            handle.template_mapping_inventory.unassociated_config_field_ids,
            ("subject",),
        )

    def test_open_inventory_failure_does_not_block_document_open(self):
        handle = _OfficeHandle(
            process=FakeProcess(), document=object(), close_listener=None,
            work_dir=Path("."), recovery_session_id="inventory-failure",
        )
        config = parse_word_config(
            __import__("base64").b64encode(b"<word-document/>").decode()
        )
        with patch(
            "emwat_linux.libreoffice_adapter.inspect_writer_document",
            side_effect=RuntimeError("sensitive UNO diagnostic"),
        ):
            LibreOfficeAdapter()._capture_word_writer_evidence(handle, config)
        self.assertIsNone(handle.word_writer_evidence)
        self.assertEqual(handle.word_writer_evidence_error, "writer_inventory_unavailable")
        self.assertEqual(
            handle.template_mapping_inventory_error, "writer_inventory_unavailable"
        )
        self.assertNotIn("sensitive UNO diagnostic", repr(handle.word_writer_evidence_error))

    def test_partial_open_diagnostic_is_written_when_writer_inventory_fails(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            handle = _OfficeHandle(
                process=FakeProcess(), document=object(), close_listener=None,
                work_dir=Path("."), recovery_session_id="partial-diagnostic",
            )
            config = parse_word_config(
                __import__("base64").b64encode(b"<word-document/>").decode()
            )
            adapter = LibreOfficeAdapter(
                diagnostics_enabled=True, diagnostics_root=directory
            )
            with patch(
                "emwat_linux.libreoffice_adapter.inspect_writer_document",
                side_effect=RuntimeError("private UNO details"),
            ):
                adapter._capture_word_writer_evidence(handle, config)
            reports = tuple(Path(directory).glob("open-*.json"))
            self.assertEqual(len(reports), 1)
            report_text = reports[0].read_text(encoding="utf-8")
            self.assertIn('"writer_inventory_unavailable"', report_text)
            self.assertNotIn("private UNO details", report_text)
            self.assertIn('"asset_inventory_available": true', report_text)

    def test_asset_inventory_reports_only_allowlisted_failure_codes(self):
        handle = _OfficeHandle(
            process=FakeProcess(), document=object(), close_listener=None,
            work_dir=Path("."), recovery_session_id="asset-inventory-failure",
        )
        config = parse_word_config(
            __import__("base64").b64encode(b"<word-document/>").decode()
        )
        catalog = WriterDocumentCatalog(
            bookmarks=(), named_ranges=(), text_sections=(), text_tables=(),
            text_frames=(), graphic_objects=(), document_indexes=(), text_fields=(),
            custom_document_properties=(),
            custom_document_properties_in_info_order=(),
        )
        with patch(
            "emwat_linux.libreoffice_adapter.inspect_word_assets",
            side_effect=WriterAssetMappingError("unsupported_image_payload_format"),
        ), patch(
            "emwat_linux.libreoffice_adapter.inspect_writer_document",
            return_value=catalog,
        ):
            LibreOfficeAdapter()._capture_word_writer_evidence(handle, config)
        self.assertEqual(
            handle.word_asset_inventory_error, "unsupported_image_payload_format"
        )

        handle2 = _OfficeHandle(
            process=FakeProcess(), document=object(), close_listener=None,
            work_dir=Path("."), recovery_session_id="asset-inventory-unknown-failure",
        )
        with patch(
            "emwat_linux.libreoffice_adapter.inspect_word_assets",
            side_effect=WriterAssetMappingError("private image bytes must not leak"),
        ), patch(
            "emwat_linux.libreoffice_adapter.inspect_writer_document",
            return_value=catalog,
        ):
            LibreOfficeAdapter()._capture_word_writer_evidence(handle2, config)
        self.assertEqual(
            handle2.word_asset_inventory_error, "word_asset_inventory_unavailable"
        )
        self.assertNotIn("private image bytes", repr(handle2.word_asset_inventory_error))

    def test_template_inventory_failure_does_not_discard_writer_evidence(self):
        handle = _OfficeHandle(
            process=FakeProcess(), document=object(), close_listener=None,
            work_dir=Path("."), recovery_session_id="template-inventory-failure",
        )
        config = parse_word_config(
            __import__("base64").b64encode(b"<word-document/>").decode()
        )
        catalog = WriterDocumentCatalog(
            bookmarks=(), named_ranges=(), text_sections=(), text_tables=(),
            text_frames=(), graphic_objects=(), document_indexes=(), text_fields=(),
            custom_document_properties=(),
            custom_document_properties_in_info_order=(),
        )
        with patch(
            "emwat_linux.libreoffice_adapter.inspect_writer_document",
            return_value=catalog,
        ), patch(
            "emwat_linux.libreoffice_adapter.inspect_template_mapping",
            side_effect=RuntimeError("sensitive mapping diagnostic"),
        ):
            LibreOfficeAdapter()._capture_word_writer_evidence(handle, config)
        self.assertIsNotNone(handle.word_writer_evidence)
        self.assertIsNone(handle.word_writer_evidence_error)
        self.assertIsNone(handle.template_mapping_inventory)
        self.assertEqual(
            handle.template_mapping_inventory_error,
            "template_mapping_inventory_unavailable",
        )
        self.assertNotIn("sensitive mapping diagnostic", repr(handle))

    def test_adapter_timeouts_must_be_finite_positive_numbers(self):
        invalid_values = (True, False, float("nan"), float("inf"), float("-inf"), 10 ** 1000, 0, -1, "1")
        for parameter in (
            "connect_timeout_seconds",
            "poll_interval_seconds",
            "recovery_interval_seconds",
            "close_timeout_seconds",
        ):
            for value in invalid_values:
                with self.subTest(parameter=parameter, value=value):
                    with self.assertRaises(ValueError):
                        LibreOfficeAdapter(**{parameter: value})

    def test_stop_process_reaps_after_kill(self):
        process = FakeProcess()
        _stop_process(process, terminate_timeout=1, kill_timeout=2)
        self.assertTrue(process.terminated)
        self.assertTrue(process.killed)
        self.assertEqual(process.wait_calls, [1, 2])

    def test_stop_process_does_not_touch_exited_process(self):
        process = FakeProcess()
        process.returncode = 0
        _stop_process(process, terminate_timeout=1, kill_timeout=2)
        self.assertFalse(process.terminated)
        self.assertFalse(process.killed)
        self.assertEqual(process.wait_calls, [])


    def test_stop_process_group_cleans_child_when_launcher_already_exited(self):
        with tempfile.TemporaryDirectory(prefix="emwat-process-group-") as directory:
            child_pid_path = Path(directory) / "child.pid"
            child_code = "import time; time.sleep(60)"
            parent_code = (
                "import subprocess,sys; "
                "child=subprocess.Popen([sys.executable,'-c',sys.argv[2]]); "
                "open(sys.argv[1],'w',encoding='utf-8').write(str(child.pid))"
            )
            process = subprocess.Popen(
                [sys.executable, "-c", parent_code, str(child_pid_path), child_code],
                start_new_session=True,
            )
            try:
                process.wait(timeout=3)
                deadline = time.monotonic() + 2
                while not child_pid_path.exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertTrue(child_pid_path.exists(), "child PID was not written")
                child_pid = int(child_pid_path.read_text(encoding="utf-8"))
                self.assertTrue(_pid_is_live(child_pid))

                # The Popen launcher has already exited. Cleanup must still
                # signal its private process group and terminate the child.
                _stop_process(
                    process,
                    terminate_timeout=0.1,
                    kill_timeout=1,
                )
                deadline = time.monotonic() + 2
                while _pid_is_live(child_pid) and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertFalse(
                    _pid_is_live(child_pid),
                    "LibreOffice descendant survived its launcher cleanup",
                )
            finally:
                _stop_process(process, terminate_timeout=0.1, kill_timeout=1)

    def test_stop_process_group_escalates_to_sigkill_for_stubborn_child(self):
        with tempfile.TemporaryDirectory(prefix="emwat-process-group-stubborn-") as directory:
            child_pid_path = Path(directory) / "child.pid"
            child_code = (
                "import signal,time; "
                "signal.signal(signal.SIGTERM, signal.SIG_IGN); "
                "time.sleep(60)"
            )
            parent_code = (
                "import subprocess,sys; "
                "child=subprocess.Popen([sys.executable,'-c',sys.argv[2]]); "
                "open(sys.argv[1],'w',encoding='utf-8').write(str(child.pid))"
            )
            process = subprocess.Popen(
                [sys.executable, "-c", parent_code, str(child_pid_path), child_code],
                start_new_session=True,
            )
            try:
                process.wait(timeout=3)
                deadline = time.monotonic() + 2
                while not child_pid_path.exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertTrue(child_pid_path.exists(), "child PID was not written")
                child_pid = int(child_pid_path.read_text(encoding="utf-8"))
                self.assertTrue(_pid_is_live(child_pid))

                _stop_process(
                    process,
                    terminate_timeout=0.1,
                    kill_timeout=1,
                )
                deadline = time.monotonic() + 2
                while _pid_is_live(child_pid) and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertFalse(
                    _pid_is_live(child_pid),
                    "SIGKILL escalation did not terminate the owned child",
                )
            finally:
                _stop_process(process, terminate_timeout=0.1, kill_timeout=1)

    def test_detects_legacy_word_compound_file(self):
        self.assertEqual(_source_extension(_CFB_SIGNATURE + b"payload"), ".doc")

    def test_detects_docx_zip_container(self):
        self.assertEqual(_source_extension(bytes.fromhex("504b0304") + b"payload"), ".docx")

    def test_rejects_unknown_document_container(self):
        with self.assertRaisesRegex(ValueError, "unsupported_word_document_container"):
            _source_extension(b"not-a-word-document")

    def test_file_url_is_absolute_and_escaped(self):
        with tempfile.TemporaryDirectory(prefix="emwat space ") as directory:
            path = Path(directory) / "document.doc"
            url = _file_url(path)
            self.assertTrue(url.startswith("file://"))
            self.assertIn("emwat%20space", url)

    def test_adapter_close_trace_records_callback_order_without_payload(self):
        from emwat_linux.libreoffice_adapter import _DocumentEventListener

        handle = _OfficeHandle(
            process=FakeProcess(),
            document=FakeDocument(),
            close_listener=None,
            work_dir=Path("."),
            recovery_session_id="trace-session",
        )
        closed = Event()
        listener = _DocumentCloseListener(
            handle.document,
            "file:///tmp/final.doc",
            closed.set,
            fake_snapshot_properties(),
            handle.snapshot_lock,
            handle.recovery_stop,
            handle.close_trace,
        )
        save_listener = _DocumentEventListener(lambda: None, handle.close_trace)

        listener.queryClosing(object(), False)
        listener.notifyClosing(object())
        save_listener.documentEventOccured(
            type("Event", (), {"EventName": "OnSaveDone"})()
        )
        listener.notifyClosed(object())

        events = LibreOfficeAdapter().inspect_close_lifecycle_trace(handle)
        self.assertEqual(
            [event.name for event in events],
            ["query_closing", "notify_closing", "save_done", "notify_closed"],
        )
        self.assertTrue(all(event.attempt == 1 for event in events))
        self.assertTrue(closed.is_set())
        self.assertNotIn("final.doc", repr(events))
        self.assertNotIn("document", repr(events))

    def test_close_listener_does_not_snapshot_before_native_save_choice(self):
        document = FakeDocument()
        closed = []
        listener = _DocumentCloseListener(
            document, "file:///tmp/last-saved.doc", lambda: closed.append(True),
            fake_snapshot_properties(), Lock(), Event(),
        )
        listener.queryClosing(object(), False)
        self.assertEqual(document.calls, [])
        self.assertFalse(listener.snapshot_ready.is_set())
        listener.notifyClosed(object())
        self.assertEqual(closed, [True])

    def test_close_listener_query_does_not_export_even_if_export_would_fail(self):
        document = FakeDocument(fail=True)
        listener = _DocumentCloseListener(
            document, "file:///tmp/last-saved.doc", lambda: None,
            (FakeUno().createUnoStruct("com.sun.star.beans.PropertyValue"),), Lock(), Event(),
        )
        listener.queryClosing(object(), False)
        self.assertIsNone(listener.snapshot_error)
        self.assertEqual(document.calls, [])

    def test_modify_listener_forwards_document_change(self):
        changes = []
        listener = _ModifyListener(lambda: changes.append("changed") or 1)
        listener.modified(object())
        listener.disposing(object())
        self.assertEqual(changes, ["changed"])

    def test_close_listener_cancelled_attempt_can_be_retried_without_snapshot_side_effect(self):
        document = FakeDocument(fail=True)
        closed = Event()
        listener = _DocumentCloseListener(
            document, "file:///tmp/last-saved.doc", closed.set,
            fake_snapshot_properties(), Lock(), Event(),
        )
        listener.queryClosing(object(), False)
        self.assertEqual(document.calls, [])
        self.assertFalse(closed.is_set())
        document.fail = False
        listener.queryClosing(object(), False)
        self.assertEqual(document.calls, [])
        self.assertFalse(closed.is_set())
        listener.notifyClosed(object())
        self.assertTrue(closed.is_set())

    def test_cancelled_close_attempts_never_snapshot_dirty_document(self):
        document = FakeDocument()
        closed = Event()
        listener = _DocumentCloseListener(
            document, "file:///tmp/last-saved.doc", closed.set,
            fake_snapshot_properties(), Lock(), Event(),
        )
        listener.queryClosing(object(), False)
        listener.queryClosing(object(), False)
        self.assertEqual(document.calls, [])
        self.assertFalse(closed.is_set())
        listener.notifyClosed(object())
        self.assertTrue(closed.is_set())

    def test_close_returns_final_snapshot_without_an_explicit_save_event(self):
        from emwat_linux.libreoffice_adapter import _DocumentEventListener

        document = FakeDocument()
        saved = []
        closed = Event()
        save_listener = _DocumentEventListener(lambda: saved.append(True))
        close_listener = _DocumentCloseListener(
            document,
            "file:///tmp/final.doc",
            closed.set,
            fake_snapshot_properties(),
            Lock(),
            Event(),
        )

        # No OnSaveDone/OnSaveAsDone event is delivered before the user closes.
        close_listener.queryClosing(object(), False)
        close_listener.notifyClosed(object())

        self.assertEqual(saved, [])
        self.assertEqual(document.calls, [])
        self.assertFalse(close_listener.snapshot_ready.is_set())
        self.assertIsNone(close_listener.snapshot_error)
        self.assertTrue(closed.is_set())

    def test_confirmed_save_snapshot_replaces_baseline_atomically(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / "last-saved.doc"
            baseline = _CFB_SIGNATURE + b"baseline"
            destination.write_bytes(baseline)
            from emwat_linux.recovery_store import RecoverySnapshotStore
            store = RecoverySnapshotStore(root / "recovery")
            session_id = store.create_session()
            store.save_snapshot(session_id, baseline)

            class ExportDocument:
                def storeToURL(self, url, _properties):
                    from urllib.parse import unquote, urlparse
                    Path(unquote(urlparse(url).path)).write_bytes(_CFB_SIGNATURE + b"newly-saved")

            handle = _OfficeHandle(
                process=FakeProcess(), document=ExportDocument(), close_listener=None,
                work_dir=root, recovery_session_id=session_id,
            )
            handle.saved_document_path = destination
            handle.snapshot_properties = fake_snapshot_properties()
            saved = []
            LibreOfficeAdapter(recovery_store=store)._capture_confirmed_saved_state(
                handle, lambda: saved.append(True)
            )
            self.assertEqual(destination.read_bytes(), _CFB_SIGNATURE + b"newly-saved")
            self.assertEqual(
                store.load_snapshot(session_id), _CFB_SIGNATURE + b"newly-saved"
            )
            self.assertEqual(saved, [True])
            self.assertIsNone(handle.saved_snapshot_error)
            self.assertFalse((root / "last-saved.pending.doc").exists())

    def test_failed_confirmed_save_snapshot_preserves_previous_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / "last-saved.doc"
            baseline = _CFB_SIGNATURE + b"baseline"
            destination.write_bytes(baseline)
            from emwat_linux.recovery_store import RecoverySnapshotStore
            store = RecoverySnapshotStore(root / "recovery")
            session_id = store.create_session()
            store.save_snapshot(session_id, baseline)
            handle = _OfficeHandle(
                process=FakeProcess(), document=FakeDocument(fail=True), close_listener=None,
                work_dir=root, recovery_session_id=session_id,
            )
            handle.saved_document_path = destination
            handle.snapshot_properties = fake_snapshot_properties()
            saved = []
            LibreOfficeAdapter(recovery_store=store)._capture_confirmed_saved_state(
                handle, lambda: saved.append(True)
            )
            self.assertEqual(destination.read_bytes(), baseline)
            self.assertEqual(store.load_snapshot(session_id), baseline)
            self.assertEqual(saved, [])
            self.assertIsInstance(handle.saved_snapshot_error, RuntimeError)

    def test_document_event_listener_only_reports_confirmed_save_events(self):
        from emwat_linux.libreoffice_adapter import _DocumentEventListener

        saved = []
        listener = _DocumentEventListener(lambda: saved.append("saved"))
        for event_name in ("OnSave", "OnSaveAs", "OnSaveDone", "OnSaveAsDone", ""):
            listener.documentEventOccured(type("Event", (), {"EventName": event_name})())
        listener.disposing(object())
        self.assertEqual(saved, ["saved", "saved"])


    def test_adapter_records_office_lifecycle_events_without_affecting_flow(self):
        with tempfile.TemporaryDirectory() as directory:
            adapter = LibreOfficeAdapter(diagnostics_enabled=True, diagnostics_root=directory)
            adapter._record_lifecycle("session-123", "process_started")
            adapter._record_lifecycle("session-123", "uno_connected")
            traces = tuple(Path(directory).glob("office-lifecycle-*.jsonl"))
            self.assertEqual(len(traces), 1)
            content = traces[0].read_text(encoding="utf-8")
            self.assertIn('"event": "process_started"', content)
            self.assertIn('"event": "uno_connected"', content)
            self.assertNotIn("soffice", content)
            self.assertNotIn("document", content)

    def test_adapter_lifecycle_diagnostic_failure_never_breaks_document_flow(self):
        adapter = LibreOfficeAdapter(diagnostics_enabled=True)
        with patch.object(
            adapter._diagnostics,
            "write_office_lifecycle_event",
            side_effect=OSError("private diagnostic path"),
        ):
            adapter._record_lifecycle("session-123", "process_started")




    def test_exact_twin_end_anchor_does_not_apply_without_native_occurrence_crosswalk(self):
        import base64
        from emwat_linux.image_mapping import inspect_word_image_mapping
        from emwat_linux.word_assets import inspect_word_assets
        from emwat_linux.word_external_parameters import StagedExternalParameterSegment
        from emwat_linux.writer_inspector import (
            WriterGraphicObjectInfo,
            WriterTextFieldInfo,
        )

        xml = (
            "<word-document><fields>"
            "<field id='SignOfSignerStart0&#8224;SignOfSignerEnd0' mimetype='image/*' "
            "paramId='signData' encryption='base64' separator='&amp;'/>"
            "</fields></word-document>"
        )
        config = parse_word_config(base64.b64encode(xml.encode()).decode())
        catalog = WriterDocumentCatalog(
            bookmarks=(),
            named_ranges=(),
            text_sections=(),
            text_tables=(),
            text_frames=(),
            graphic_objects=("Image1",),
            document_indexes=(),
            text_fields=(
                WriterTextFieldInfo(
                    implementation_name="DocInfoCustom",
                    property_names=("Name",),
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerStart0",
                    enumeration_index=0,
                    anchor_start_offset=100,
                ),
                WriterTextFieldInfo(
                    implementation_name="DocInfoCustom",
                    property_names=("Name",),
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0",
                    enumeration_index=1,
                    anchor_start_offset=180,
                ),
            ),
            custom_document_properties=(),
            custom_document_properties_in_info_order=(),
            inspection_warnings=(),
            graphic_object_details=(
                WriterGraphicObjectInfo(
                    name="Image1",
                    property_names=("GraphicURL", "AnchorType"),
                    anchor_start_offset=180,
                ),
            ),
            text_frame_details=(),
        )
        inventory = inspect_word_assets(config)
        mapping = inspect_word_image_mapping(config, catalog)

        class Graphic:
            def __init__(self):
                self.url = "file:///old-signature.png"

            def getPropertyValue(self, name):
                if name != "GraphicURL":
                    raise KeyError(name)
                return self.url

            def setPropertyValue(self, name, value):
                if name != "GraphicURL":
                    raise KeyError(name)
                self.url = value

        class Container:
            def __init__(self):
                self.values = {"Image1": Graphic()}

            def getElementNames(self):
                return tuple(self.values)

            def getByName(self, name):
                return self.values[name]

        class Document:
            def __init__(self):
                self.graphics = Container()
                self.modified_values = []

            def getGraphicObjects(self):
                return self.graphics

            def setModified(self, value):
                self.modified_values.append(value)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staged_path = root / "source.jpg"
            staged_path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8)
            staged = StagedExternalParameterSegment(
                field_index=0,
                field_id="SignOfSignerStart0†SignOfSignerEnd0",
                parameter_id="signData",
                segment_index=0,
                path=staged_path,
                payload_length_bytes=16,
                source_segment_index=0,
            )
            document = Document()
            handle = _OfficeHandle(
                process=FakeProcess(),
                document=document,
                close_listener=None,
                work_dir=root,
                recovery_session_id="signature-crosswalk-unverified",
            )
            handle.word_asset_inventory = inventory
            handle.word_image_mapping_inventory = mapping
            handle.staged_signature_segments = (staged,)
            adapter = LibreOfficeAdapter()

            adapter._apply_staged_signature_graphics(handle)

            self.assertEqual(handle.signature_graphic_application_status, "skipped_no_exact_mapping")
            self.assertEqual(handle.signature_graphic_application_targets, ())
            self.assertEqual(document.modified_values, [])
            self.assertEqual(document.graphics.values["Image1"].url, "file:///old-signature.png")
            self.assertFalse((root / "mapped-assets").exists())
            self.assertEqual(handle.signature_graphic_application_error, "signature_segment_occurrence_mapping_unverified")

    def test_inside_range_only_signature_candidate_is_not_mutated(self):
        import base64
        from emwat_linux.image_mapping import inspect_word_image_mapping
        from emwat_linux.word_assets import inspect_word_assets
        from emwat_linux.word_external_parameters import StagedExternalParameterSegment
        from emwat_linux.writer_inspector import (
            WriterGraphicObjectInfo,
            WriterTextFieldInfo,
        )

        xml = (
            "<word-document><fields>"
            "<field id='SignOfSignerStart0&#8224;SignOfSignerEnd0' mimetype='image/*' "
            "paramId='signData' encryption='base64' separator='&amp;'/>"
            "</fields></word-document>"
        )
        config = parse_word_config(base64.b64encode(xml.encode()).decode())
        catalog = WriterDocumentCatalog(
            bookmarks=(), named_ranges=(), text_sections=(), text_tables=(),
            text_frames=(), graphic_objects=("Image1",), document_indexes=(),
            text_fields=(
                WriterTextFieldInfo(
                    implementation_name="DocInfoCustom", property_names=("Name",),
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerStart0", enumeration_index=0,
                    anchor_start_offset=100,
                ),
                WriterTextFieldInfo(
                    implementation_name="DocInfoCustom", property_names=("Name",),
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0", enumeration_index=1,
                    anchor_start_offset=180,
                ),
            ),
            custom_document_properties=(), custom_document_properties_in_info_order=(),
            inspection_warnings=(),
            graphic_object_details=(
                WriterGraphicObjectInfo(
                    name="Image1", property_names=("GraphicURL",),
                    anchor_start_offset=140,
                ),
            ),
            text_frame_details=(),
        )
        inventory = inspect_word_assets(config)
        mapping = inspect_word_image_mapping(config, catalog)

        class Graphic:
            def __init__(self):
                self.url = "file:///old.png"
            def getPropertyValue(self, name):
                return self.url
            def setPropertyValue(self, name, value):
                self.url = value

        class Container:
            def __init__(self):
                self.values = {"Image1": Graphic()}
            def getElementNames(self):
                return tuple(self.values)
            def getByName(self, name):
                return self.values[name]

        class Document:
            def __init__(self):
                self.graphics = Container()
                self.modified_values = []
            def getGraphicObjects(self):
                return self.graphics
            def setModified(self, value):
                self.modified_values.append(value)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staged_path = root / "source.jpg"
            staged_path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 8)
            staged = StagedExternalParameterSegment(
                0, "SignOfSignerStart0†SignOfSignerEnd0", "signData", 0, staged_path, 16, 0
            )
            document = Document()
            handle = _OfficeHandle(
                process=FakeProcess(), document=document, close_listener=None,
                work_dir=root, recovery_session_id="signature-range-only",
            )
            handle.word_asset_inventory = inventory
            handle.word_image_mapping_inventory = mapping
            handle.staged_signature_segments = (staged,)
            LibreOfficeAdapter()._apply_staged_signature_graphics(handle)
            self.assertEqual(handle.signature_graphic_application_status, "skipped_no_exact_mapping")
            self.assertEqual(document.graphics.values["Image1"].url, "file:///old.png")
            self.assertEqual(document.modified_values, [])

if __name__ == "__main__":
    unittest.main()
