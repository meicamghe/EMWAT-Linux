import base64
import unittest

from emwat_linux.editword_service import EditWordDocumentService
from emwat_linux.office_adapter import CloseDisposition, OfficeCloseEvent
from emwat_linux.protocol import parse_method_call
from emwat_linux.sessions import DocumentState


def make_call():
    config = base64.b64encode(b"<word-document/>").decode("ascii")
    body = base64.b64encode(b"synthetic-input-doc").decode("ascii")
    xml = (
        '<emwat version="1.0"><method class="EditWordDocument">'
        f'<param name="wordConfig">{config}</param>'
        f'<param name="wordBody">{body}</param>'
        '<param name="signData"></param>'
        '</method></emwat>'
    )
    return parse_method_call(xml.encode("utf-8"))


class FakeOffice:
    def __init__(self, disposition=CloseDisposition.CLOSED):
        self.disposition = disposition
        self.opened_bytes = None
        self.export_count = 0
        self.cancel_attempts = 0
        self.on_modified = None

    def open_document(self, request, *, on_modified, on_saved):
        self.opened_bytes = request.document_bytes
        self.on_modified = on_modified
        # Initialization-time changes must not mark the user session dirty.
        on_modified()
        return object()

    def wait_for_close(self, handle):
        self.on_modified()
        # A Cancel choice vetoes one close attempt; the adapter keeps waiting.
        self.cancel_attempts += 1
        return OfficeCloseEvent(self.disposition)

    def export_final_document(self, handle):
        self.export_count += 1
        return b"synthetic-final-doc"


class EditWordDocumentServiceTests(unittest.TestCase):
    def test_processes_request_through_close_and_returns_final_bytes(self):
        office = FakeOffice()
        service = EditWordDocumentService(
            office, session_id_factory=lambda: "internal-session-id"
        )
        result = service.process(make_call())
        self.assertEqual(office.opened_bytes, b"synthetic-input-doc")
        self.assertEqual(result.session.session_id, "internal-session-id")
        self.assertEqual(result.session.state, DocumentState.RETURNED)
        self.assertEqual(result.session.revision, 1)
        self.assertEqual(result.payload, b"synthetic-final-doc")
        self.assertEqual(office.export_count, 1)

    def test_opt_in_payload_capture_runs_before_office_document_open(self):
        events = []

        class Capture:
            def capture(self, request, *, session_id):
                events.append(("capture", session_id, request.word_config_encoded))
                return "/private/capture/session"

            def complete_capture(self, capture_directory, payload):
                events.append(("complete", capture_directory, payload))

        class OrderedOffice(FakeOffice):
            def open_document(self, request, *, on_modified, on_saved):
                events.append(("open", None, None))
                return super().open_document(request, on_modified=on_modified, on_saved=on_saved)

        service = EditWordDocumentService(
            OrderedOffice(),
            session_id_factory=lambda: "capture-session",
            payload_capture=Capture(),
        )
        result = service.process(make_call())
        self.assertEqual(result.session.state, DocumentState.RETURNED)
        self.assertEqual(events[0][0:2], ("capture", "capture-session"))
        self.assertEqual(events[1][0], "open")
        self.assertTrue(events[0][2])
        self.assertEqual(events[2], ("complete", "/private/capture/session", b"synthetic-final-doc"))

    def test_payload_capture_failure_prevents_opening_document(self):
        class FailingCapture:
            def capture(self, _request, *, session_id):
                raise OSError("private capture directory unavailable")

        office = FakeOffice()
        service = EditWordDocumentService(
            office,
            session_id_factory=lambda: "capture-failure-session",
            payload_capture=FailingCapture(),
        )
        with self.assertRaisesRegex(RuntimeError, "local_payload_capture_failed"):
            service.process(make_call())
        self.assertIsNone(office.opened_bytes)

    def test_discarded_session_has_no_success_payload(self):
        office = FakeOffice(CloseDisposition.DISCARDED)
        service = EditWordDocumentService(
            office, session_id_factory=lambda: "discarded-session"
        )
        result = service.process(make_call())
        self.assertEqual(result.session.state, DocumentState.DISCARDED)
        self.assertIsNone(result.payload)
        self.assertEqual(office.export_count, 0)

    def test_cancelled_close_attempt_does_not_end_the_document_session(self):
        office = FakeOffice()
        service = EditWordDocumentService(
            office, session_id_factory=lambda: "close-attempt-cancelled"
        )
        result = service.process(make_call())
        self.assertEqual(result.session.state, DocumentState.RETURNED)
        self.assertEqual(result.payload, b"synthetic-final-doc")
        self.assertEqual(office.cancel_attempts, 1)
        self.assertEqual(office.export_count, 1)

    def test_invalid_method_is_rejected_before_opening_office(self):
        office = FakeOffice()
        service = EditWordDocumentService(office)
        call = parse_method_call(
            b'<emwat version="1.0"><method class="Other">'
            b'<param name="wordConfig">x</param>'
            b'<param name="wordBody">eA==</param>'
            b'</method></emwat>'
        )
        with self.assertRaises(ValueError):
            service.process(call)
        self.assertIsNone(office.opened_bytes)

    def test_all_request_limits_require_positive_builtin_integers(self):
        invalid_values = (True, False, 1.5, 16.0, "16", 0, -1, None)
        for parameter in (
            "max_document_bytes",
            "max_encoded_document_chars",
            "max_config_bytes",
            "max_encoded_config_chars",
        ):
            for value in invalid_values:
                with self.subTest(parameter=parameter, value=value):
                    with self.assertRaisesRegex(ValueError, f"{parameter} must be a positive integer"):
                        EditWordDocumentService(FakeOffice(), **{parameter: value})

    def test_configured_encoded_config_limit_is_applied_before_office_open(self):
        office = FakeOffice()
        service = EditWordDocumentService(
            office,
            max_encoded_config_chars=4,
        )
        with self.assertRaisesRegex(ValueError, "word_config_invalid"):
            service.process(make_call())
        self.assertIsNone(office.opened_bytes)


if __name__ == "__main__":
    unittest.main()
