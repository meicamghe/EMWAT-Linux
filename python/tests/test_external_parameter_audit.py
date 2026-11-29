import unittest

from emwat_linux.word_fields import DecodedWordField, parse_word_field_identifier
from emwat_linux.external_parameter_audit import audit_external_parameter_references


def field(field_id, parameter_name, **attributes):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=b"",
        mimetype=attributes.get("mimetype", "image/*"),
        encoding=attributes.get("encryption", "base64"),
        external_parameter=parameter_name,
        attributes=attributes,
    )


class ExternalParameterAuditTests(unittest.TestCase):
    def test_reports_present_nonempty_parameter_without_exposing_value(self):
        result = audit_external_parameter_references(
            [field("signature", "signData")],
            {"signData": "sensitive-payload"},
        )[0]
        self.assertEqual(result.field_id, "signature")
        self.assertEqual(result.parameter_name, "signData")
        self.assertTrue(result.parameter_present)
        self.assertFalse(result.parameter_empty)
        self.assertEqual(result.parameter_character_length, len("sensitive-payload"))
        self.assertFalse(hasattr(result, "value"))

    def test_distinguishes_missing_from_present_empty_parameter(self):
        results = audit_external_parameter_references(
            [field("missing", "signData"), field("empty", "letterImages")],
            {"letterImages": ""},
        )
        self.assertEqual(
            [(item.parameter_present, item.parameter_empty, item.parameter_character_length)
             for item in results],
            [(False, None, None), (True, True, 0)],
        )

    def test_parameter_matching_is_exact_and_case_sensitive(self):
        result = audit_external_parameter_references(
            [field("signature", "signData")],
            {"SignData": "payload"},
        )[0]
        self.assertFalse(result.parameter_present)

    def test_ignores_fields_without_external_parameter_reference(self):
        self.assertEqual(
            audit_external_parameter_references([field("inline", None)], {"signData": "x"}),
            (),
        )

    def test_preserves_multiple_references_in_field_order(self):
        results = audit_external_parameter_references(
            [field("first", "signData"), field("second", "signData")],
            {"signData": "abc"},
        )
        self.assertEqual([item.field_order for item in results], [0, 1])
        self.assertEqual([item.field_id for item in results], ["first", "second"])
        self.assertEqual([item.parameter_character_length for item in results], [3, 3])

    def test_preserves_raw_transform_attributes_without_normalizing_spelling(self):
        result = audit_external_parameter_references(
            [field(
                "sign",
                "signData",
                separator="&",
                concater=r"\n",
                concator="|",
                encryption="base64",
                mimetype="image/*",
            )],
            {"signData": "opaque"},
        )[0]
        self.assertEqual(result.separator, "&")
        self.assertEqual(result.concater, r"\n")
        self.assertEqual(result.concator, "|")
        self.assertEqual(result.declared_encoding, "base64")
        self.assertEqual(result.declared_mimetype, "image/*")


if __name__ == "__main__":
    unittest.main()
