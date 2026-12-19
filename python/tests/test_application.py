import base64
import http.client
import socket
import threading
import unittest
from unittest.mock import patch

from emwat_linux.application import create_bridge_server, create_libreoffice_bridge_server
from emwat_linux.bridge import BridgeResponse
from emwat_linux.office_adapter import CloseDisposition, OfficeCloseEvent


class ApplicationCompositionTests(unittest.TestCase):
    @staticmethod
    def free_port():
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            return sock.getsockname()[1]

    def test_factory_connects_transport_parser_and_explicit_handler(self):
        seen = []

        def edit_word(call, request):
            seen.append((call.class_name, dict(call.params), request.query))
            return BridgeResponse(
                b"<reply>accepted</reply>",
                content_type="application/xml; charset=utf-8",
            )

        port = self.free_port()
        local_origin = f"http://127.0.0.1:{port}"
        server = create_bridge_server(
            allowed_origins=frozenset({local_origin}),
            allowed_parent_origins=frozenset({"https://office.example"}),
            handlers={"EditWordDocument": edit_word},
            port=port,
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = server.address
            conn = http.client.HTTPConnection(host, port, timeout=2)
            body = (
                b'<emwat version="1.0"><method class="EditWordDocument">'
                b'<param name="wordConfig">opaque-config</param>'
                b'</method></emwat>'
            )
            conn.request(
                "POST",
                "/?invoke=123",
                body=body,
                headers={
                    "Content-Type": "text/plain;charset=UTF-8",
                    "Origin": local_origin,
                },
            )
            response = conn.getresponse()
            payload = response.read()
            self.assertEqual(response.status, 200)
            self.assertEqual(payload, b"<reply>accepted</reply>")
            self.assertEqual(
                response.getheader("Access-Control-Allow-Origin"),
                local_origin,
            )
            self.assertEqual(
                seen,
                [("EditWordDocument", {"wordConfig": "opaque-config"}, "invoke=123")],
            )
            conn.close()
            init_conn = http.client.HTTPConnection(host, port, timeout=2)
            init_conn.request(
                "GET",
                "/?init=123_456",
                headers={"Referer": "https://office.example/"},
            )
            init_response = init_conn.getresponse()
            init_script = init_response.read().decode("iso-8859-1")
            self.assertEqual(init_response.status, 200)
            self.assertIn(f"{local_origin}?invoke=", init_script)
            self.assertIn('"https://office.example/"', init_script)
            init_conn.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_factory_does_not_allow_missing_or_unlisted_origin(self):
        port = self.free_port()
        local_origin = f"http://127.0.0.1:{port}"
        server = create_bridge_server(
            allowed_origins=frozenset({local_origin}),
            handlers={},
            port=port,
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = server.address
            for headers, expected in [
                ({"Content-Type": "text/plain"}, 403),
                ({"Content-Type": "text/plain", "Origin": "https://evil.example"}, 403),
            ]:
                conn = http.client.HTTPConnection(host, port, timeout=2)
                conn.request("POST", "/", b"x", headers)
                response = conn.getresponse()
                self.assertEqual(response.status, expected)
                response.read()
                conn.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)


    def test_libreoffice_factory_can_explicitly_enable_secret_service_recovery(self):
        recovery_store = object()
        port = self.free_port()
        with (
            patch(
                "emwat_linux.recovery_key_provider.create_secret_service_encrypted_store",
                return_value=recovery_store,
            ),
            patch("emwat_linux.libreoffice_adapter.LibreOfficeAdapter") as adapter_type,
        ):
            server = create_libreoffice_bridge_server(
                allowed_origins=frozenset({"http://127.0.0.1"}),
                cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
                encrypt_recovery=True,
                recovery_root="/tmp/emwat-test-recovery",
                port=port,
            )
            try:
                adapter_type.assert_called_once_with(
                    recovery_store=recovery_store,
                    diagnostics_enabled=True,
                    use_primary_profile=True,
                )
            finally:
                server.server_close()

    def test_libreoffice_factory_enables_private_diagnostics_by_default(self):
        with patch.dict("os.environ", {}, clear=True), patch(
            "emwat_linux.libreoffice_adapter.LibreOfficeAdapter"
        ) as adapter_type:
            server = create_libreoffice_bridge_server(
                allowed_origins=frozenset({"http://127.0.0.1"}),
                cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
                port=self.free_port(),
            )
            try:
                adapter_type.assert_called_once_with(
                    diagnostics_enabled=True,
                    use_primary_profile=True,
                )
            finally:
                server.server_close()

    def test_libreoffice_factory_allows_explicit_diagnostics_opt_out(self):
        with patch.dict("os.environ", {"EMWAT_DIAGNOSTICS": "0"}), patch(
            "emwat_linux.libreoffice_adapter.LibreOfficeAdapter"
        ) as adapter_type:
            server = create_libreoffice_bridge_server(
                allowed_origins=frozenset({"http://127.0.0.1"}),
                cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
                port=self.free_port(),
            )
            try:
                adapter_type.assert_called_once_with(
                    diagnostics_enabled=False,
                    use_primary_profile=True,
                )
            finally:
                server.server_close()

    def test_encrypted_recovery_rejects_caller_supplied_unverified_adapter(self):
        with self.assertRaisesRegex(ValueError, "caller-supplied office_adapter"):
            create_libreoffice_bridge_server(
                allowed_origins=frozenset({"http://127.0.0.1"}),
                office_adapter=object(),
                cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
                encrypt_recovery=True,
                port=self.free_port(),
            )

    def test_libreoffice_factory_injects_opt_in_local_payload_capture(self):
        capture = object()
        office = object()
        with (
            patch(
                "emwat_linux.local_payload_capture.create_default_local_payload_capture",
                return_value=capture,
            ),
            patch("emwat_linux.editword_service.EditWordDocumentService") as service_type,
        ):
            server = create_libreoffice_bridge_server(
                allowed_origins=frozenset({"http://127.0.0.1"}),
                office_adapter=office,
                cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
                port=self.free_port(),
            )
            try:
                service_type.assert_called_once_with(
                    office,
                    payload_capture=capture,
                )
            finally:
                server.server_close()

    def test_bridge_server_close_invokes_office_shutdown_callback(self):
        class FakeOffice:
            def __init__(self):
                self.shutdown_calls = 0

            def shutdown(self):
                self.shutdown_calls += 1

        office = FakeOffice()
        server = create_libreoffice_bridge_server(
            allowed_origins=frozenset({"http://127.0.0.1"}),
            office_adapter=office,
            cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
            port=self.free_port(),
        )
        server.server_close()
        self.assertEqual(office.shutdown_calls, 1)

    def test_libreoffice_factory_connects_editword_handler_and_fake_office(self):
        class FakeOffice:
            def __init__(self):
                self.request = None

            def open_document(self, request, *, on_modified, on_saved):
                self.request = request
                return object()

            def wait_for_close(self, handle):
                return OfficeCloseEvent(CloseDisposition.CLOSED)

            def export_final_document(self, handle):
                return bytes.fromhex("d0cf11e0a1b11ae1") + b"final-word-doc"

        office = FakeOffice()
        port = self.free_port()
        local_origin = f"http://127.0.0.1:{port}"
        server = create_libreoffice_bridge_server(
            allowed_origins=frozenset({local_origin}),
            allowed_parent_origins=frozenset({"https://office.example"}),
            office_adapter=office,
            cancel_response_factory=lambda _result, _request: BridgeResponse(
                b"cancelled", content_type="text/plain", status=409
            ),
            port=port,
        )
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            config = base64.b64encode(b"<word-document/>").decode("ascii")
            document = base64.b64encode(
                bytes.fromhex("d0cf11e0a1b11ae1") + b"input-word-doc"
            ).decode("ascii")
            body = (
                '<emwat version="1.0"><method class="EditWordDocument">'
                f'<param name="wordConfig">{config}</param>'
                f'<param name="wordBody">{document}</param>'
                '<param name="signData"></param>'
                '</method></emwat>'
            ).encode("utf-8")
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            conn.request(
                "POST",
                "/?invoke=12345",
                body=body,
                headers={
                    "Content-Type": "text/plain;charset=UTF-8",
                    "Origin": local_origin,
                },
            )
            response = conn.getresponse()
            payload = response.read()
            self.assertEqual(response.status, 200)
            self.assertIn(b'<response-word status="success">', payload)
            self.assertIn(b"application/msword", payload)
            # Verify the complete browser-facing response round-trips the final
            # Office bytes, not merely that an XML envelope was emitted.
            import xml.etree.ElementTree as ET
            response_root = ET.fromstring(payload)
            response_type = response_root.find("./return-types/type")
            self.assertIsNotNone(response_type)
            self.assertEqual(response_root.attrib, {"status": "success"})
            self.assertEqual(
                response_type.attrib,
                {"mimetype": "application/msword", "encryption": "base64"},
            )
            returned_document = base64.b64decode(response_type.text, validate=True)
            self.assertEqual(
                returned_document,
                bytes.fromhex("d0cf11e0a1b11ae1") + b"final-word-doc",
            )
            self.assertEqual(
                office.request.document_bytes[:8],
                bytes.fromhex("d0cf11e0a1b11ae1"),
            )
            conn.close()
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_default_bridge_limits_cover_editword_service_document_contract(self):
        server = create_bridge_server(
            allowed_origins=frozenset({"http://127.0.0.1"}),
            handlers={},
            port=0,
        )
        try:
            self.assertEqual(server._max_body_bytes, 128 * 1024 * 1024)
            self.assertEqual(server._max_response_bytes, 96 * 1024 * 1024)
            self.assertEqual(server._handler._max_payload_bytes, 128 * 1024 * 1024)
        finally:
            server.server_close()

    def test_libreoffice_factory_uses_same_bounded_request_and_response_limits(self):
        class FakeOffice:
            pass

        server = create_libreoffice_bridge_server(
            allowed_origins=frozenset({"http://127.0.0.1"}),
            office_adapter=FakeOffice(),
            cancel_response_factory=lambda _result, _request: BridgeResponse(b"cancelled"),
            port=0,
        )
        try:
            self.assertEqual(server._max_body_bytes, 128 * 1024 * 1024)
            self.assertEqual(server._max_response_bytes, 96 * 1024 * 1024)
            self.assertEqual(server._handler._max_payload_bytes, 128 * 1024 * 1024)
        finally:
            server.server_close()


    def test_editword_http_request_stays_pending_until_writer_close_and_heartbeat_stays_live(self):
        opened = threading.Event()
        allow_close = threading.Event()
        office_document = bytes.fromhex("d0cf11e0a1b11ae1") + b"edited-after-writer-close"

        class BlockingOffice:
            def open_document(self, request, *, on_modified, on_saved):
                opened.set()
                return object()

            def wait_for_close(self, handle):
                if not allow_close.wait(5):
                    raise TimeoutError("test_close_gate_timeout")
                from emwat_linux.office_adapter import CloseDisposition, OfficeCloseEvent
                return OfficeCloseEvent(CloseDisposition.CLOSED)

            def export_final_document(self, handle):
                return office_document

        port = self.free_port()
        local_origin = f"http://127.0.0.1:{port}"
        server = create_libreoffice_bridge_server(
            allowed_origins=frozenset({local_origin}),
            office_adapter=BlockingOffice(),
            cancel_response_factory=lambda _result, _request: BridgeResponse(
                b"synthetic-cancel", status=409
            ),
            port=port,
        )
        server_thread = threading.Thread(target=server.serve_forever, daemon=True)
        response_done = threading.Event()
        response_result = {}

        config = base64.b64encode(b"<word-document/>").decode("ascii")
        document = base64.b64encode(
            bytes.fromhex("d0cf11e0a1b11ae1") + b"input-word-document"
        ).decode("ascii")
        request_body = (
            '<emwat version="1.0"><method class="EditWordDocument">'
            f'<param name="wordConfig">{config}</param>'
            f'<param name="wordBody">{document}</param>'
            '<param name="signData"></param>'
            '</method></emwat>'
        ).encode("utf-8")

        def send_editword_request():
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=8)
            try:
                connection.request(
                    "POST",
                    "/?invoke=987654",
                    body=request_body,
                    headers={
                        "Content-Type": "text/plain;charset=UTF-8",
                        "Origin": local_origin,
                    },
                )
                response = connection.getresponse()
                response_result["status"] = response.status
                response_result["content_type"] = response.getheader("Content-Type")
                response_result["body"] = response.read()
            except BaseException as exc:
                response_result["error"] = exc
            finally:
                connection.close()
                response_done.set()

        request_thread = threading.Thread(
            target=send_editword_request,
            name="emwat-test-editword-request",
            daemon=True,
        )
        try:
            server_thread.start()
            request_thread.start()
            self.assertTrue(opened.wait(3), "office document was not opened")
            self.assertFalse(
                response_done.is_set(),
                "EditWordDocument returned before the Writer session closed",
            )

            # A second request must be served while the first POST is waiting
            # for the user to finish editing the document.
            heartbeat = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            heartbeat.request("GET", "/?heartbeat")
            heartbeat_response = heartbeat.getresponse()
            self.assertEqual(heartbeat_response.status, 200)
            self.assertEqual(heartbeat_response.read(), b"TickTack")
            heartbeat.close()
            self.assertFalse(response_done.is_set())

            allow_close.set()
            self.assertTrue(response_done.wait(5), "EditWordDocument response did not complete")
            request_thread.join(timeout=2)
            self.assertNotIn("error", response_result)
            self.assertEqual(response_result["status"], 200)
            self.assertEqual(response_result["content_type"], "text/html; charset=ISO-8859-1")

            import xml.etree.ElementTree as ET
            response_root = ET.fromstring(response_result["body"])
            response_type = response_root.find("./return-types/type")
            self.assertIsNotNone(response_type)
            self.assertEqual(
                base64.b64decode(response_type.text, validate=True),
                office_document,
            )
        finally:
            allow_close.set()
            if request_thread.is_alive():
                request_thread.join(timeout=2)
            server.shutdown()
            server.server_close()
            server_thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
