import unittest

from emwat_linux.native_field_target_semantics import (
    native_fill_image_field_destination,
)


class NativeFillImageFieldDestinationTests(unittest.TestCase):
    def test_recipient_and_cc_ids_always_use_field_result_text(self):
        keys = ("Receivers", "ReceiverDeps", "ccReceivers", "ccReceiverDeps")
        for field_id in keys:
            with self.subTest(field_id=field_id):
                self.assertEqual(
                    native_fill_image_field_destination(field_id, keys),
                    "field_result_text",
                )

    def test_non_recipient_with_dictionary_entry_uses_custom_property(self):
        self.assertEqual(
            native_fill_image_field_destination(
                "LetterRegistrationNo",
                ("LetterRegistrationNo", "RtlDate"),
            ),
            "custom_document_properties",
        )

    def test_non_recipient_without_dictionary_entry_uses_field_result(self):
        self.assertEqual(
            native_fill_image_field_destination(
                "LetterRegistrationDate",
                ("RtlDate",),
            ),
            "field_result_text",
        )

    def test_key_matching_is_exact_and_not_silently_case_normalized(self):
        self.assertEqual(
            native_fill_image_field_destination(
                "LetterRegistrationNo",
                ("letterregistrationno",),
            ),
            "field_result_text",
        )

    def test_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            native_fill_image_field_destination("", ())
        with self.assertRaises(TypeError):
            native_fill_image_field_destination("X", "not-a-key-collection")
        with self.assertRaises(TypeError):
            native_fill_image_field_destination("X", ("ok", 3))

    def test_ceremonial_recipient_and_cc_fields_follow_exact_property_presence(self):
        for field_id in ("ReceiverCeremonialUnits", "ccReceiverCeremonialUnits"):
            with self.subTest(field_id=field_id):
                self.assertEqual(
                    native_fill_image_field_destination(field_id, (field_id,)),
                    "custom_document_properties",
                )
                self.assertEqual(
                    native_fill_image_field_destination(field_id, ()),
                    "field_result_text",
                )

    def test_sender_producer_and_signer_fields_do_not_use_recipient_exception(self):
        for field_id in (
            "LetterSenderName",
            "LetterProducerName",
            "LetterSignerPer0",
            "SignNumberOfSigner0",
        ):
            with self.subTest(field_id=field_id):
                self.assertEqual(
                    native_fill_image_field_destination(field_id, (field_id,)),
                    "custom_document_properties",
                )
                self.assertEqual(
                    native_fill_image_field_destination(field_id, ()),
                    "field_result_text",
                )


if __name__ == "__main__":
    unittest.main()
