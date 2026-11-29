import unittest

from emwat_linux.image_field_anchor_audit import audit_image_field_anchor_candidates
from emwat_linux.word_fields import DecodedWordField, parse_word_field_identifier
from emwat_linux.writer_inspector import WriterDocumentCatalog, WriterTextFieldInfo


def image_field(field_id, mimetype="image/png"):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=b"not-read-by-audit",
        mimetype=mimetype,
        encoding="base64",
        external_parameter=None,
        attributes={},
    )


def catalog(**overrides):
    values = {
        "bookmarks": ("SignStart",),
        "named_ranges": ("SignEnd",),
        "text_sections": (),
        "text_tables": (),
        "text_frames": ("LetterHeader",),
        "graphic_objects": ("ExistingGraphic",),
        "document_indexes": (),
        "text_fields": (),
        "custom_document_properties": (),
        "custom_document_properties_in_info_order": (),
    }
    values.update(overrides)
    return WriterDocumentCatalog(**values)


class ImageFieldAnchorAuditTests(unittest.TestCase):
    def test_reports_exact_twin_parts_as_candidates_without_inference(self):
        result = audit_image_field_anchor_candidates(
            [image_field("SignStart†SignEnd")],
            catalog(),
        )[0]
        self.assertEqual(
            [(item.field_part, item.anchor_kind, item.anchor_name) for item in result.candidates],
            [
                ("first", "bookmark", "SignStart"),
                ("second", "named_range", "SignEnd"),
            ],
        )

    def test_full_identifier_can_match_a_structural_name(self):
        result = audit_image_field_anchor_candidates(
            [image_field("LetterHeader")],
            catalog(),
        )[0]
        self.assertEqual(
            [(item.field_part, item.anchor_kind, item.anchor_name) for item in result.candidates],
            [("full", "text_frame", "LetterHeader")],
        )

    def test_matches_custom_document_property_names(self):
        result = audit_image_field_anchor_candidates(
            [image_field("SignatureImage")],
            catalog(custom_document_properties_in_info_order=("SignatureImage",)),
        )[0]
        self.assertEqual(
            [(item.anchor_kind, item.anchor_name) for item in result.candidates],
            [("custom_document_property", "SignatureImage")],
        )

    def test_matches_docinfo_custom_field_reference_names(self):
        field = WriterTextFieldInfo(
            implementation_name="com.sun.star.comp.Writer.SwXTextField",
            property_names=("Name",),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name="SignatureImage",
        )
        result = audit_image_field_anchor_candidates(
            [image_field("SignatureImage")],
            catalog(text_fields=(field,)),
        )[0]
        self.assertEqual(
            [(item.anchor_kind, item.anchor_name) for item in result.candidates],
            [("docinfo_custom_text_field", "SignatureImage")],
        )

    def test_matching_is_case_sensitive(self):
        result = audit_image_field_anchor_candidates(
            [image_field("signstart")],
            catalog(),
        )[0]
        self.assertEqual(result.candidates, ())

    def test_only_image_fields_are_audited(self):
        self.assertEqual(
            audit_image_field_anchor_candidates(
                [image_field("TextField", mimetype="text/plain")],
                catalog(bookmarks=("TextField",)),
            ),
            (),
        )

    def test_unmatched_image_field_is_reported_with_no_candidates(self):
        result = audit_image_field_anchor_candidates(
            [image_field("UnknownSign")],
            catalog(),
        )[0]
        self.assertEqual(result.field_id, "UnknownSign")
        self.assertEqual(result.candidates, ())


if __name__ == "__main__":
    unittest.main()
