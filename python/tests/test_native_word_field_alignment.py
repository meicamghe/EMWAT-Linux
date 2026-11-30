import unittest

from emwat_linux.native_word_field_alignment import audit_native_word_field_alignment
from emwat_linux.word_fields import build_word_custom_property_field_maps
from emwat_linux.word_config import WordField
from emwat_linux.writer_inspector import WriterDocumentCatalog, WriterTextFieldInfo


def writer_catalog():
    return WriterDocumentCatalog(
        bookmarks=("LetterSubject",), named_ranges=("NativeSubjectProperty",), text_sections=(), text_tables=(),
        text_frames=("SignerStart",), graphic_objects=(), document_indexes=(),
        text_fields=(WriterTextFieldInfo(
            implementation_name="DocInfoCustom",
            property_names=("Name",),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name="NativeSubjectProperty",
        ),),
        custom_document_properties=("NativeSubjectProperty",),
        custom_document_properties_in_info_order=("NativeSubjectProperty",),
    )


class NativeWordFieldAlignmentTests(unittest.TestCase):
    def test_joins_property_and_xml_field_by_native_index_not_identifier(self):
        fields = (
            WordField(attributes={"id": "LetterSubject", "encryption": "urlencoded", "mimetype": "text/plain", "paramId": "letterSubject"}, text=""),
            WordField(attributes={"id": "SignerStart†SignerEnd", "separator": "|", "concator": ","}, text="value"),
        )
        maps = build_word_custom_property_field_maps(
            ("NativeSubjectProperty", "NativeSignerProperty"),
            xml_fields=fields,
        )

        audit = audit_native_word_field_alignment(maps, writer_catalog())

        self.assertEqual([row.index for row in audit.rows], [0, 1])
        self.assertEqual(
            [(row.word_property_name, row.xml_field_id) for row in audit.rows],
            [
                ("NativeSubjectProperty", "LetterSubject"),
                ("NativeSignerProperty", "SignerStart†SignerEnd"),
            ],
        )
        self.assertTrue(audit.rows[0].writer_custom_property_exists)
        self.assertTrue(audit.rows[0].writer_docinfo_custom_field_exists)
        self.assertEqual(audit.rows[0].xml_encryption, "urlencoded")
        self.assertEqual(audit.rows[0].xml_mimetype, "text/plain")
        self.assertEqual(audit.rows[0].xml_external_parameter, "letterSubject")
        self.assertEqual(audit.rows[1].xml_separator, "|")
        self.assertEqual(audit.rows[1].xml_concator, ",")
        self.assertEqual(audit.rows[1].word_twin_members, ())
        self.assertEqual(audit.rows[1].xml_twin_members, ("SignerStart", "SignerEnd"))
        self.assertTrue(audit.rows[1].xml_text_present)
        self.assertIn(("xml_field_id", "bookmark", "LetterSubject"), tuple((item.identifier_source, item.target_kind, item.target_name) for item in audit.rows[0].writer_target_candidates))
        self.assertIn(("word_property_name", "named_range", "NativeSubjectProperty"), tuple((item.identifier_source, item.target_kind, item.target_name) for item in audit.rows[0].writer_target_candidates))
        self.assertIn(("xml_twin_member_1", "text_frame", "SignerStart"), tuple((item.identifier_source, item.target_kind, item.target_name) for item in audit.rows[1].writer_target_candidates))
        self.assertFalse(audit.rows[1].writer_custom_property_exists)
        self.assertEqual(
            audit.property_xml_id_mismatches,
            (
                ("NativeSubjectProperty", "LetterSubject"),
                ("NativeSignerProperty", "SignerStart†SignerEnd"),
            ),
        )
        self.assertEqual(audit.writer_properties_missing, ("NativeSignerProperty",))
        self.assertEqual(audit.writer_docinfo_fields_missing, ("NativeSignerProperty",))

    def test_reports_unknown_xml_field_reference_without_inventing_id(self):
        maps = build_word_custom_property_field_maps(("PropertyOnly",))
        audit = audit_native_word_field_alignment(maps, writer_catalog())
        self.assertIsNone(audit.rows[0].xml_field_id)
        self.assertIsNone(audit.rows[0].property_name_equals_xml_field_id)


if __name__ == "__main__":
    unittest.main()
