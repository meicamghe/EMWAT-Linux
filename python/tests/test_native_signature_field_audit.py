import unittest

from emwat_linux.native_signature_field_audit import (
    audit_native_signature_end_fields,
)


class NativeSignatureFieldAuditTests(unittest.TestCase):
    def test_classifies_native_signature_end_names_case_sensitively(self):
        rows = audit_native_signature_end_fields((
            "signend", "signDataend1", "signImageend20",
            "Signend", "signatureEnd", "signDataend30",
        ))
        self.assertEqual(
            [row.excluded_by_native_signature_end_rule for row in rows],
            [True, True, True, False, False, False],
        )

    def test_preserves_order_without_exposing_field_names(self):
        report = audit_native_signature_end_fields((
            "businessName", "signend", "registrationNo",
        ))
        self.assertEqual([row.field_order for row in report], [0, 1, 2])
        self.assertNotIn("signend", repr(report))
        self.assertNotIn("businessName", repr(report))

    def test_empty_sequence_is_valid(self):
        self.assertEqual(audit_native_signature_end_fields(()), ())

    def test_rejects_non_sequence_and_non_text_entries(self):
        with self.assertRaises(TypeError):
            audit_native_signature_end_fields("signend")
        with self.assertRaises(TypeError):
            audit_native_signature_end_fields(("signend", None))


if __name__ == "__main__":
    unittest.main()
