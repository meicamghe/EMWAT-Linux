import unittest

from emwat_linux.native_field_value_transforms import (
    apply_native_special_field_transform,
    reverse_slash_hyphen_components,
    should_enable_native_special_field_transform,
)


class NativeFieldValueTransformTests(unittest.TestCase):
    def test_reverses_date_and_registration_components(self):
        self.assertEqual(reverse_slash_hyphen_components("1405/09/30"), "30/09/1405")
        self.assertEqual(reverse_slash_hyphen_components("2026-11-30"), "30-11-2026")
        self.assertEqual(reverse_slash_hyphen_components("A/B-C"), "C-B/A")

    def test_preserves_values_without_delimiters(self):
        self.assertEqual(reverse_slash_hyphen_components("plain text"), "plain text")
        self.assertEqual(reverse_slash_hyphen_components(""), "")

    def test_preserves_empty_components_and_delimiters(self):
        self.assertEqual(reverse_slash_hyphen_components("A//B"), "B//A")
        self.assertEqual(reverse_slash_hyphen_components("A/"), "/A")

    def test_applies_only_to_exact_native_special_field_ids_when_enabled(self):
        self.assertEqual(
            apply_native_special_field_transform(
                "LetterRegistrationDate", "1405/09/30",
                native_compatibility_enabled=True,
            ),
            "30/09/1405",
        )
        self.assertEqual(
            apply_native_special_field_transform(
                "letterregistrationdate", "1405/09/30",
                native_compatibility_enabled=True,
            ),
            "1405/09/30",
        )
        self.assertEqual(
            apply_native_special_field_transform(
                "LetterRegistrationDate", "1405/09/30",
                native_compatibility_enabled=False,
            ),
            "1405/09/30",
        )
        self.assertEqual(
            apply_native_special_field_transform(
                "LetterSubject", "A/B/C",
                native_compatibility_enabled=True,
            ),
            "A/B/C",
        )


    def test_native_special_field_gate_is_derived_from_property_keys(self):
        self.assertFalse(should_enable_native_special_field_transform(()))
        self.assertFalse(should_enable_native_special_field_transform(("RtlDate",)))
        self.assertFalse(should_enable_native_special_field_transform(("rtldate",)))
        self.assertTrue(should_enable_native_special_field_transform(("LetterRegistrationNo",)))
        self.assertTrue(should_enable_native_special_field_transform(("RtlDate", "OtherField")))

    def test_native_special_field_gate_rejects_non_text_keys(self):
        with self.assertRaisesRegex(TypeError, "property_key_must_be_text"):
            should_enable_native_special_field_transform(("RtlDate", 7))


if __name__ == "__main__":
    unittest.main()
