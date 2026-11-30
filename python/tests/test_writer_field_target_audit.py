import unittest

from emwat_linux.writer_field_target_audit import audit_word_fields_against_writer
from emwat_linux.writer_inspector import WriterDocumentCatalog, WriterTextFieldInfo


def catalog(**overrides):
    values = dict(
        bookmarks=("LetterSubject",),
        named_ranges=("SenderName",),
        text_sections=(),
        text_tables=("RecipientsTable",),
        text_frames=(),
        graphic_objects=("SignImage0",),
        document_indexes=(),
        text_fields=(WriterTextFieldInfo(
            implementation_name="DocInfoCustom",
            property_names=("Name",),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name="LetterSubject",
        ),),
        custom_document_properties=("LetterSubject", "SenderName", "SignerRole"),
        custom_document_properties_in_info_order=("LetterSubject", "SenderName", "SignerRole"),
    )
    values.update(overrides)
    return WriterDocumentCatalog(**values)


class WriterFieldTargetAuditTests(unittest.TestCase):
    def test_matches_are_exact_and_separated_by_writer_target_type(self):
        audit = audit_word_fields_against_writer(
            ["LetterSubject", "SenderName", "Unknown"], catalog()
        )
        subject, sender, unknown = audit.fields
        self.assertEqual(subject.custom_properties, ("LetterSubject",))
        self.assertEqual(subject.docinfo_custom_fields, ("LetterSubject",))
        self.assertEqual(subject.bookmarks, ("LetterSubject",))
        self.assertEqual(sender.custom_properties, ("SenderName",))
        self.assertEqual(sender.named_ranges, ("SenderName",))
        self.assertFalse(unknown.has_candidate)
        self.assertEqual(audit.unmatched_field_ids, ("Unknown",))

    def test_twin_identifier_checks_raw_name_and_both_members(self):
        writer = catalog(
            custom_document_properties=("LeftValue", "RightValue"),
            custom_document_properties_in_info_order=("LeftValue", "RightValue"),
            bookmarks=("LeftValue",),
            named_ranges=("RightValue",),
        )
        audit = audit_word_fields_against_writer(
            ["LeftValue†RightValue"], writer
        )
        row = audit.fields[0]
        self.assertEqual(row.twin_members, ("LeftValue", "RightValue"))
        self.assertEqual(row.custom_properties, ("LeftValue", "RightValue"))
        self.assertEqual(row.bookmarks, ("LeftValue",))
        self.assertEqual(row.named_ranges, ("RightValue",))

    def test_case_mismatch_is_not_normalized(self):
        writer = catalog(
            custom_document_properties=("lettersubject",),
            custom_document_properties_in_info_order=("lettersubject",),
            bookmarks=(),
            text_fields=(),
        )
        audit = audit_word_fields_against_writer(["LetterSubject"], writer)
        self.assertFalse(audit.fields[0].has_candidate)
        self.assertEqual(audit.unmatched_field_ids, ("LetterSubject",))

    def test_duplicate_source_ids_are_preserved_and_reported(self):
        audit = audit_word_fields_against_writer(
            ["LetterSubject", "LetterSubject"], catalog()
        )
        self.assertEqual(len(audit.fields), 2)
        self.assertEqual(audit.duplicate_field_ids, ("LetterSubject",))

    def test_rejects_empty_or_non_text_identifiers(self):
        for values in ([""], [None], [1]):
            with self.subTest(values=values), self.assertRaises(ValueError):
                audit_word_fields_against_writer(values, catalog())


if __name__ == "__main__":
    unittest.main()
