import unittest
from types import MappingProxyType

from emwat_linux.word_config import WordDocumentConfig, WordField
from emwat_linux.writer_inspector import WriterDocumentCatalog
from emwat_linux.writer_field_alignment import audit_word_field_property_alignment


def make_config(*field_ids):
    return WordDocumentConfig(
        root_attributes=MappingProxyType({}),
        permissions=MappingProxyType({}),
        settings=(),
        fields=tuple(
            WordField(attributes=MappingProxyType({"id": field_id}), text="opaque")
            for field_id in field_ids
        ),
        optional_attributes=(),
        requested_types=(),
    )


def make_catalog(*property_names):
    return WriterDocumentCatalog(
        bookmarks=(),
        named_ranges=(),
        text_sections=(),
        text_tables=(),
        text_frames=(),
        graphic_objects=(),
        document_indexes=(),
        text_fields=(),
        custom_document_properties=tuple(sorted(property_names)),
        custom_document_properties_in_info_order=tuple(property_names),
    )


class WriterFieldAlignmentAuditTests(unittest.TestCase):
    def test_reports_only_exact_name_candidates(self):
        audit = audit_word_field_property_alignment(
            make_config("Subject", "LetterNumber", "subject"),
            make_catalog("LetterNumber", "Subject", "Unused"),
        )
        self.assertEqual(
            [(item.field_id, item.candidate_property_name, item.status) for item in audit.fields],
            [
                ("Subject", "Subject", "exact_name_candidate"),
                ("LetterNumber", "LetterNumber", "exact_name_candidate"),
                ("subject", None, "unmatched"),
            ],
        )
        self.assertEqual(audit.unmatched_property_names, ("Unused",))

    def test_duplicate_field_ids_are_never_auto_candidates(self):
        audit = audit_word_field_property_alignment(
            make_config("Subject", "Subject"),
            make_catalog("Subject"),
        )
        self.assertEqual(
            [item.status for item in audit.fields],
            ["duplicate_field_id", "duplicate_field_id"],
        )
        self.assertEqual(audit.unmatched_property_names, ("Subject",))

    def test_does_not_use_property_enumeration_order(self):
        first = audit_word_field_property_alignment(
            make_config("A", "B"), make_catalog("B", "A")
        )
        second = audit_word_field_property_alignment(
            make_config("A", "B"), make_catalog("A", "B")
        )
        self.assertEqual(first, second)

    def test_empty_inputs_are_safe(self):
        audit = audit_word_field_property_alignment(make_config(), make_catalog())
        self.assertEqual(audit.fields, ())
        self.assertEqual(audit.unmatched_property_names, ())


if __name__ == "__main__":
    unittest.main()
