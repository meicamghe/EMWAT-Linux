import unittest

from emwat_linux.receiver_shape_audit import audit_receiver_text_shapes
from emwat_linux.word_fields import DecodedOptionalAttribute, DecodedWordField, parse_word_field_identifier


def decoded_field(field_id, value):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=value,
        mimetype="text/plain",
        encoding="urlencoded",
        external_parameter=None,
        attributes={},
    )


class ReceiverShapeAuditTests(unittest.TestCase):
    def test_reports_only_shape_metrics_for_receiver_allowlist(self):
        report = audit_receiver_text_shapes((
            decoded_field("Receivers", "Ali  Reza "),
            decoded_field("ccReceivers", "A+B†Dept"),
            decoded_field("LetterSubject", "must-not-be-included"),
        ))
        self.assertEqual([row.field_id for row in report.rows], ["Receivers", "ccReceivers"])
        first, second = report.rows
        self.assertEqual(first.character_count, 10)
        self.assertEqual(first.space_count, 3)
        self.assertEqual(first.repeated_space_count, 1)
        self.assertFalse(first.leading_whitespace)
        self.assertTrue(first.trailing_whitespace)
        self.assertEqual(second.plus_count, 1)
        self.assertEqual(second.dagger_count, 1)
        self.assertNotIn("Ali", repr(report))
        self.assertNotIn("Reza", repr(report))

    def test_reports_binary_payload_length_without_decoding(self):
        report = audit_receiver_text_shapes((decoded_field("Receivers", b"\x00\xff"),))
        self.assertEqual(report.rows[0].value_kind, "binary")
        self.assertEqual(report.rows[0].byte_count, 2)
        self.assertIsNone(report.rows[0].character_count)
        self.assertIsNone(report.rows[0].space_count)

    def test_includes_only_tokenized_receivers_optional_attribute(self):
        optional = (
            DecodedOptionalAttribute("tokenizedReceivers", "A†B", None, "urlencoded", {}),
            DecodedOptionalAttribute("other", "private", None, None, {}),
        )
        report = audit_receiver_text_shapes((), optional)
        self.assertEqual(len(report.rows), 1)
        self.assertEqual(report.rows[0].field_id, "tokenizedReceivers")
        self.assertEqual(report.rows[0].dagger_count, 1)
        self.assertNotIn("private", repr(report))

    def test_rejects_unsupported_value_type(self):
        with self.assertRaises(TypeError):
            audit_receiver_text_shapes((decoded_field("Receivers", 42),))


if __name__ == "__main__":
    unittest.main()
