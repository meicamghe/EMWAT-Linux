"""Optional real LibreOffice UNO integration test (enabled in dedicated CI)."""
import base64
import http.client
import io
import os
import shutil
import socket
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
from emwat_linux.libreoffice_adapter import LibreOfficeAdapter, _CFB_SIGNATURE, _OfficeHandle
from emwat_linux.recovery_store import RecoverySnapshotStore
from emwat_linux.office_adapter import CloseDisposition
from emwat_linux.word_config import WordDocumentConfig, parse_word_config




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
            '<word-document><fields><field id="Subject" mimetype="text/plain">'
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
                '<w:body><w:p><w:pPr><w:jc w:val="both"/></w:pPr><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  Receivers  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>old</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  ccReceivers  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>oldcc</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  LetterRegistrationDate  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>olddate</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  LetterRegistrationNo  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>oldnumber</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  ProduceDate  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>oldproducedate</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  LetterProducerName  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>oldproducer</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText xml:space="preserve"> DOCPROPERTY  letterId  \\* MERGEFORMAT </w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>oldletterid</w:t></w:r>'
                '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
                '<w:sectPr/></w:body></w:document>',
            )
            docx.writestr(
                "docProps/custom.xml",
                '<?xml version="1.0" encoding="UTF-8"?>'
                '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties" '
                'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Receivers">'
                '<vt:lpwstr>old</vt:lpwstr></property>'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="3" name="ccReceivers">'
                '<vt:lpwstr>oldcc</vt:lpwstr></property>'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="4" name="LetterProducerName">'
                '<vt:lpwstr>oldproducer</vt:lpwstr></property>'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="5" name="letterId">'
                '<vt:lpwstr>oldletterid</vt:lpwstr></property>'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="6" name="ProduceDate">'
                '<vt:lpwstr>oldproducedate</vt:lpwstr></property>'
                '<property fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="7" name="rtldate">'
                '<vt:lpwstr>1</vt:lpwstr></property></Properties>',
            )

        config = parse_word_config(base64.b64encode(
            '<word-document><fields><field id="Receivers" mimetype="text/plain">'
            'نام گیرنده</field><field id="ccReceivers" mimetype="text/plain">'
            'رونوشت</field><field id="LetterRegistrationDate" mimetype="text/plain">'
            '1405/09/30</field><field id="LetterRegistrationNo" mimetype="text/plain">'
            '01-02-1405</field><field id="ProduceDate" mimetype="text/plain">'
            '1405/09/29</field><field id="LetterProducerName" mimetype="text/plain">'
            'نام تولیدکننده</field><field id="letterId" mimetype="text/plain">'
            'A/123</field></fields></word-document>'.encode("utf-8")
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
            self.assertEqual(
                handle.word_config_apply_report.updated_result_text_field_ids,
                ("Receivers", "ccReceivers", "LetterRegistrationDate", "LetterRegistrationNo"),
            )
            self.assertEqual(
                handle.word_config_apply_report.updated_field_ids,
                ("ProduceDate", "LetterProducerName", "letterId"),
            )
            layouts_by_name = {
                item.custom_property_name: item
                for item in handle.word_writer_evidence.writer_text_field_details
            }
            for field_name in ("Receivers", "ccReceivers"):
                self.assertIn(field_name, layouts_by_name)
                self.assertIsNotNone(layouts_by_name[field_name].paragraph_adjustment)
                self.assertIsNotNone(layouts_by_name[field_name].paragraph_writing_mode)
            self.assertIsNone(
                handle.word_config_apply_report.native_result_text_update_error
            )
            self.assertIn("نام گیرنده", handle.document.getText().getString())
            self.assertIn("رونوشت", handle.document.getText().getString())
            self.assertIn("30/09/1405", handle.document.getText().getString())
            self.assertIn("1405-02-01", handle.document.getText().getString())
            self.assertIn("29/09/1405", handle.document.getText().getString())
            self.assertIn("نام تولیدکننده", handle.document.getText().getString())
            self.assertIn("A/123", handle.document.getText().getString())
            self.assertNotIn("old", handle.document.getText().getString())
            text_fields = handle.document.getTextFields().createEnumeration()
            writer_field_names = []
            while text_fields.hasMoreElements():
                text_field = text_fields.nextElement()
                try:
                    writer_field_names.append(str(text_field.getPropertyValue("Name")))
                except Exception:
                    continue
            self.assertIn("Receivers", writer_field_names)
            self.assertIn("ccReceivers", writer_field_names)
            self.assertIn("LetterProducerName", writer_field_names)
            self.assertIn("LetterRegistrationDate", writer_field_names)
            self.assertIn("LetterRegistrationNo", writer_field_names)
            self.assertIn("ProduceDate", writer_field_names)
            self.assertIn("letterId", writer_field_names)

            handle.document.close(True)
            adapter.wait_for_close(handle)
            returned = adapter.export_final_document(handle)

            reopened_request = EditWordDocumentRequest(
                config=config,
                document_bytes=returned,
                sign_data_text="",
                extra_parameters={},
            )
            reopened = adapter.open_document(
                reopened_request, on_modified=lambda: 1, on_saved=lambda: None
            )
            try:
                self.assertIn("نام گیرنده", reopened.document.getText().getString())
                self.assertIn("رونوشت", reopened.document.getText().getString())
                self.assertIn("30/09/1405", reopened.document.getText().getString())
                self.assertIn("1405-02-01", reopened.document.getText().getString())
                self.assertIn("29/09/1405", reopened.document.getText().getString())
                self.assertIn("نام تولیدکننده", reopened.document.getText().getString())
                self.assertIn("A/123", reopened.document.getText().getString())
                reopened.document.close(True)
                adapter.wait_for_close(reopened)
                adapter.export_final_document(reopened)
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
                root_attributes={},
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


if __name__ == "__main__":
    unittest.main()
