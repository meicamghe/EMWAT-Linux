import unittest

from emwat_linux.word_fields import DecodedWordField, parse_word_field_identifier
from emwat_linux.image_payload_audit import audit_inline_image_payloads


def field(field_id, value, mimetype="image/png", external_parameter=None):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=value,
        mimetype=mimetype,
        encoding="base64" if isinstance(value, bytes) else None,
        external_parameter=external_parameter,
        attributes={},
    )


class ImagePayloadAuditTests(unittest.TestCase):
    def test_reports_signature_matches_without_claiming_container_validity(self):
        cases = (
            ("png", b"\x89PNG\r\n\x1a\nrest", "image/png"),
            ("jpeg", b"\xff\xd8\xffrest", "image/jpeg"),
            ("gif", b"GIF89arest", "image/gif"),
            ("tiff", b"II*\x00rest", "image/tiff"),
            ("bmp", b"BMrest", "image/bmp"),
        )
        for detected, payload, mimetype in cases:
            with self.subTest(detected=detected):
                result = audit_inline_image_payloads([field("asset", payload, mimetype)])[0]
                self.assertEqual(result.detected_format, detected)
                self.assertEqual(result.status, "signature_match")
                self.assertEqual(result.byte_length, len(payload))

    def test_reports_mimetype_mismatch_and_unknown_signature(self):
        mismatch = audit_inline_image_payloads([
            field("asset", b"GIF89a...", "image/png")
        ])[0]
        unknown = audit_inline_image_payloads([
            field("asset", b"not-an-image", "image/png")
        ])[0]
        self.assertEqual(mismatch.status, "mimetype_mismatch")
        self.assertEqual(mismatch.detected_format, "gif")
        self.assertEqual(unknown.status, "unknown_signature")

    def test_wildcard_mimetype_reports_signature_match_only(self):
        result = audit_inline_image_payloads([
            field("asset", b"\xff\xd8\xff...", "image/*")
        ])[0]
        self.assertEqual(result.status, "signature_match")
        self.assertEqual(result.detected_format, "jpeg")

    def test_external_sign_data_is_not_misclassified_as_empty(self):
        result = audit_inline_image_payloads([
            field("SignsStart†SignsEnd", b"", "image/*", "signData")
        ])[0]
        self.assertEqual(result.status, "external_parameter")
        self.assertEqual(result.external_parameter, "signData")

    def test_empty_and_non_binary_inline_values_are_distinguished(self):
        results = audit_inline_image_payloads([
            field("empty", b"", "image/png"),
            field("text", "encoded-but-not-decoded", "image/png"),
        ])
        self.assertEqual([item.status for item in results], ["empty", "not_binary"])

    def test_signature_only_prefix_is_not_called_valid(self):
        result = audit_inline_image_payloads([
            field("short", b"\x89PNG\r\n\x1a\n", "image/png")
        ])[0]
        self.assertEqual(result.status, "signature_match")

    def test_ignores_non_image_fields(self):
        self.assertEqual(
            audit_inline_image_payloads([field("subject", "text", "text/plain")]),
            (),
        )


if __name__ == "__main__":
    unittest.main()
