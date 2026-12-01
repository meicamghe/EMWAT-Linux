import unittest

from emwat_linux.field_payload_audit import audit_field_payload_shapes
from emwat_linux.word_fields import DecodedWordField, parse_word_field_identifier


def decoded(field_id, value, *, mimetype=None, encoding=None, parameter=None):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=value,
        mimetype=mimetype,
        encoding=encoding,
        external_parameter=parameter,
        attributes={"private": "must-not-appear"},
    )


class FieldPayloadAuditTests(unittest.TestCase):
    def test_base64_image_remains_opaque_binary_metadata(self):
        report = audit_field_payload_shapes((
            decoded("private-field-name", b"\x00\xffPNG", mimetype="image/png",
                    encoding="base64", parameter="signData"),
        ))
        row = report.rows[0]
        self.assertEqual(row.encoding_kind, "base64")
        self.assertEqual(row.media_type_family, "image")
        self.assertEqual(row.decoded_value_kind, "binary")
        self.assertEqual(row.decoded_byte_count, 5)
        self.assertIsNone(row.decoded_character_count)
        self.assertTrue(row.image_declared)
        self.assertTrue(row.external_parameter_present)
        self.assertNotIn("private-field-name", repr(report))
        self.assertNotIn("signData", repr(report))
        self.assertNotIn("PNG", repr(report))
        self.assertNotIn("must-not-appear", repr(report))

    def test_empty_but_present_external_parameter_is_still_present(self):
        report = audit_field_payload_shapes((
            decoded("X", b"", mimetype="image/*", parameter=""),
            decoded("Y", b"", mimetype="image/*", parameter=None),
        ))
        self.assertTrue(report.rows[0].external_parameter_present)
        self.assertFalse(report.rows[1].external_parameter_present)

    def test_text_field_reports_lengths_without_exposing_text_or_mime(self):
        report = audit_field_payload_shapes((
            decoded("ReceiverSecret", "سلام", mimetype="text/plain",
                    encoding="urlencoded"),
        ))
        row = report.rows[0]
        self.assertEqual(row.decoded_value_kind, "text")
        self.assertEqual(row.decoded_character_count, 4)
        self.assertEqual(row.decoded_byte_count, len("سلام".encode("utf-8")))
        self.assertEqual(row.media_type_family, "text")
        self.assertFalse(row.image_declared)
        self.assertNotIn("سلام", repr(report))
        self.assertNotIn("text/plain", repr(report))

    def test_unknown_metadata_is_reduced_to_categories(self):
        report = audit_field_payload_shapes((
            decoded("X", "abc", mimetype="private/custom-format",
                    encoding="secret-codec", parameter="private-param"),
        ))
        row = report.rows[0]
        self.assertEqual(row.encoding_kind, "other")
        self.assertEqual(row.media_type_family, "other")
        self.assertTrue(row.external_parameter_present)
        self.assertNotIn("private", repr(report))

    def test_empty_field_collection_is_valid_and_bad_items_rejected(self):
        self.assertEqual(audit_field_payload_shapes(()).rows, ())
        with self.assertRaises(TypeError):
            audit_field_payload_shapes("not-a-field-list")
        with self.assertRaises(TypeError):
            audit_field_payload_shapes((object(),))


if __name__ == "__main__":
    unittest.main()
