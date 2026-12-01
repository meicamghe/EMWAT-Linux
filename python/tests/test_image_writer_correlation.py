import unittest

from emwat_linux.image_writer_correlation import (
    correlate_image_routes_with_writer_candidates,
)
from emwat_linux.word_fields import DecodedWordField, parse_word_field_identifier
from emwat_linux.writer_inspector import WriterDocumentCatalog


def field(field_id, mimetype, value=b"opaque"):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=value,
        mimetype=mimetype,
        encoding="base64",
        external_parameter=None,
        attributes={},
    )


def catalog():
    return WriterDocumentCatalog(
        bookmarks=("SignStart",),
        named_ranges=("SignEnd",),
        text_sections=(),
        text_tables=(),
        text_frames=(),
        graphic_objects=(),
        document_indexes=(),
        text_fields=(),
        custom_document_properties=(),
        custom_document_properties_in_info_order=(),
    )


class ImageWriterCorrelationTests(unittest.TestCase):
    def test_joins_route_and_anchor_candidates_in_source_order(self):
        rows = correlate_image_routes_with_writer_candidates(
            [
                field("PlainText", "text/plain", "safe"),
                field("SignStart†SignEnd", "image/*"),
            ],
            catalog(),
        )
        self.assertEqual([row.field_order for row in rows], [0, 1])
        self.assertEqual(rows[0].native_route, "outside_native_add_images_gate")
        self.assertEqual(rows[0].writer_anchor_candidates, ())
        self.assertEqual(rows[1].native_route, "inline_binary_candidate")
        self.assertEqual(
            [(item.anchor_kind, item.anchor_name) for item in rows[1].writer_anchor_candidates],
            [("bookmark", "SignStart"), ("named_range", "SignEnd")],
        )
        self.assertEqual(rows[1].insertion_status, "not_proven")

    def test_generic_image_mime_candidate_does_not_claim_native_add_images_gate(self):
        row = correlate_image_routes_with_writer_candidates(
            [field("SignStart", "image/png")],
            catalog(),
        )[0]
        self.assertEqual(row.native_route, "outside_native_add_images_gate")
        self.assertFalse(row.native_add_images_gate_matches)
        self.assertEqual(
            [(item.anchor_kind, item.anchor_name) for item in row.writer_anchor_candidates],
            [("bookmark", "SignStart")],
        )
        self.assertEqual(row.insertion_status, "not_proven")

    def test_duplicate_field_ids_are_not_collapsed(self):
        rows = correlate_image_routes_with_writer_candidates(
            [field("SignStart", "image/*"), field("SignStart", "image/*")],
            catalog(),
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual([row.field_order for row in rows], [0, 1])
        self.assertEqual([row.field_id for row in rows], ["SignStart", "SignStart"])

    def test_native_mime_gate_is_case_insensitive_but_not_trimmed_or_wildcarded(self):
        rows = correlate_image_routes_with_writer_candidates(
            [
                field("SignUpper", "IMAGE/*"),
                field("SignPadded", " image/* "),
                field("SignSubtype", "image/png"),
            ],
            catalog(),
        )
        self.assertTrue(rows[0].native_add_images_gate_matches)
        self.assertEqual(rows[0].native_route, "inline_binary_candidate")
        self.assertFalse(rows[1].native_add_images_gate_matches)
        self.assertFalse(rows[2].native_add_images_gate_matches)
        self.assertEqual(rows[1].native_route, "outside_native_add_images_gate")
        self.assertEqual(rows[2].native_route, "outside_native_add_images_gate")
        self.assertTrue(all(row.insertion_status == "not_proven" for row in rows))

    def test_external_parameter_remains_unresolved(self):
        source = field("SignStart", "image/*")
        source = DecodedWordField(
            field_id=source.field_id,
            identifier=source.identifier,
            value=source.value,
            mimetype=source.mimetype,
            encoding=source.encoding,
            external_parameter="signData",
            attributes={},
        )
        row = correlate_image_routes_with_writer_candidates([source], catalog())[0]
        self.assertEqual(row.native_route, "external_parameter_unresolved")
        self.assertTrue(row.external_parameter_present)
        self.assertIsNone(row.decoded_byte_count)

    def test_empty_external_parameter_is_still_present(self):
        source = field("SignStart", "image/*")
        source = DecodedWordField(
            field_id=source.field_id,
            identifier=source.identifier,
            value=b"opaque",
            mimetype=source.mimetype,
            encoding=source.encoding,
            external_parameter="",
            attributes={"paramId": ""},
        )
        row = correlate_image_routes_with_writer_candidates([source], catalog())[0]
        self.assertEqual(row.native_route, "external_parameter_unresolved")
        self.assertTrue(row.external_parameter_present)
        self.assertIsNone(row.decoded_byte_count)

    def test_result_does_not_expose_payload(self):
        secret = b"DO_NOT_EXPOSE_SIGNATURE_BYTES"
        row = correlate_image_routes_with_writer_candidates(
            [field("SignStart", "image/*", secret)], catalog()
        )[0]
        self.assertFalse(hasattr(row, "value"))
        self.assertFalse(hasattr(row, "payload"))
        self.assertNotIn(secret.decode(), repr(row))

    def test_signature_end_rule_requires_resolved_active_field_name(self):
        rows = correlate_image_routes_with_writer_candidates(
            [
                field("SignBusinessEnd", "image/*"),
                field("SignatureBody", "image/*"),
            ],
            catalog(),
        )
        # Raw XML IDs are not assumed to be the active Word field names.
        self.assertEqual([row.signature_end_status for row in rows],
                         ["unresolved", "unresolved"])

        rows = correlate_image_routes_with_writer_candidates(
            [
                field("SignBusinessEnd", "image/*"),
                field("SignatureBody", "image/*"),
            ],
            catalog(),
            resolved_active_field_names={
                0: "signBusinessend",
                1: "businessSignatureBody",
            },
        )
        self.assertEqual([row.signature_end_status for row in rows],
                         ["excluded", "not_excluded"])

    def test_rejects_invalid_resolved_active_field_name_map(self):
        with self.assertRaises(TypeError):
            correlate_image_routes_with_writer_candidates(
                [], catalog(), resolved_active_field_names=[]
            )
        with self.assertRaises(ValueError):
            correlate_image_routes_with_writer_candidates(
                [field("x", "image/*")], catalog(),
                resolved_active_field_names={1: "signEnd"},
            )
        with self.assertRaises(ValueError):
            correlate_image_routes_with_writer_candidates(
                [field("x", "image/*")], catalog(),
                resolved_active_field_names={0: "  "},
            )

    def test_rejects_wrong_catalog_type(self):
        with self.assertRaises(TypeError):
            correlate_image_routes_with_writer_candidates([], object())


    def test_multiple_image_rows_keep_their_own_anchor_candidates(self):
        rows = correlate_image_routes_with_writer_candidates(
            [
                field("FirstSign", "image/*"),
                field("OrdinaryText", "text/plain", "safe"),
                field("SecondSign", "image/*"),
            ],
            WriterDocumentCatalog(
                bookmarks=("FirstSign",),
                named_ranges=("SecondSign",),
                text_sections=(),
                text_tables=(),
                text_frames=(),
                graphic_objects=(),
                document_indexes=(),
                text_fields=(),
                custom_document_properties=(),
                custom_document_properties_in_info_order=(),
            ),
        )
        self.assertEqual([row.field_id for row in rows],
                         ["FirstSign", "OrdinaryText", "SecondSign"])
        self.assertEqual(
            [candidate.anchor_name for candidate in rows[0].writer_anchor_candidates],
            ["FirstSign"],
        )
        self.assertEqual(rows[1].writer_anchor_candidates, ())
        self.assertEqual(
            [candidate.anchor_name for candidate in rows[2].writer_anchor_candidates],
            ["SecondSign"],
        )
        self.assertTrue(all(row.insertion_status == "not_proven" for row in rows))

if __name__ == "__main__":
    unittest.main()
