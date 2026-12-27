import base64
import unittest

from emwat_linux.image_mapping import inspect_word_image_mapping
from emwat_linux.word_config import parse_word_config
from emwat_linux.writer_inspector import (
    WriterDocumentCatalog,
    WriterGraphicObjectInfo,
    WriterTextFieldInfo,
    WriterTextFrameFieldInfo,
    WriterTextFrameGraphicInfo,
    WriterTextFrameInfo,
)


def config(*fields):
    body = "".join(fields)
    xml = f"<word-document><fields>{body}</fields></word-document>"
    return parse_word_config(base64.b64encode(xml.encode()).decode())


def catalog(
    *names,
    field_names=(),
    anchor_markers=None,
    field_offsets=None,
    field_offsets_by_index=None,
    field_anchor_lengths=None,
    graphic_offsets=None,
    text_frame_details=(),
):
    anchor_markers = anchor_markers or {}
    field_offsets = field_offsets or {}
    field_offsets_by_index = field_offsets_by_index or {}
    field_anchor_lengths = field_anchor_lengths or {}
    graphic_offsets = graphic_offsets or {}
    text_fields = tuple(
        WriterTextFieldInfo(
            implementation_name="DocInfoCustom",
            property_names=("Name",),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name=name,
            enumeration_index=index,
            anchor_start_offset=field_offsets_by_index.get(index, field_offsets.get(name)),
            anchor_text_length_chars=field_anchor_lengths.get(name),
        )
        for index, name in enumerate(field_names)
    )
    details = tuple(
        WriterGraphicObjectInfo(
            name=name,
            property_names=("AnchorType",),
            anchor_marker_kind=anchor_markers.get(name),
            anchor_start_offset=graphic_offsets.get(name),
        )
        for name in names
    )
    return WriterDocumentCatalog(
        bookmarks=(), named_ranges=(), text_sections=(), text_tables=(),
        text_frames=(), graphic_objects=tuple(names), document_indexes=(),
        text_fields=text_fields, custom_document_properties=(),
        custom_document_properties_in_info_order=(),
        graphic_object_details=details,
        text_frame_details=tuple(text_frame_details),
    )


class WordImageMappingTests(unittest.TestCase):
    def test_exact_and_twin_member_candidates_are_read_only(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='Logo' mimetype='image/png'/>",
                "<field id='SignatureStart†SignatureEnd' mimetype='image/png'/>",
            ),
            catalog("Logo", "SignatureEnd"),
        )
        self.assertEqual(report.image_field_count, 2)
        self.assertEqual(
            [(item.field_index, item.matched_member, item.match_kind)
             for item in report.candidates],
            [(0, "Logo", "exact"), (1, "SignatureEnd", "exact")],
        )
        self.assertEqual(report.unmatched_image_field_indices, ())
        self.assertEqual(report.ambiguous_image_field_indices, ())

    def test_reports_writer_presence_for_twin_markers(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSenderStart†SignOfSenderEnd' mimetype='image/png'/>",
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>",
            ),
            catalog(
                field_names=(
                    "SignOfSenderStart", "SignOfSenderEnd",
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                )
            ),
        )
        self.assertEqual(
            [(item.field_id, item.pair_present) for item in report.twin_field_presence],
            [
                ("SignOfSenderStart†SignOfSenderEnd", True),
                ("SignOfSignerStart0†SignOfSignerEnd0", True),
                ("SignOfSignerStart1†SignOfSignerEnd1", False),
            ],
        )



    def test_twin_range_is_unresolved_without_anchor_offsets(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
            ),
            catalog(field_names=("SignOfSignerStart0", "OtherField", "SignOfSignerEnd0")),
        )
        twin = report.twin_field_presence[0]
        self.assertEqual(twin.start_field_indices, (0,))
        self.assertEqual(twin.end_field_indices, (2,))
        self.assertIsNone(twin.ordered_pair)
        self.assertEqual(twin.range_status, "offsets_unavailable")
        self.assertEqual(twin.candidate_pairs, ())

    def test_duplicate_anchor_offsets_are_ambiguous_not_tiebroken_by_enumeration(self):
        report = inspect_word_image_mapping(
            config("<field id='AStart†AEnd' mimetype='image/png'/>"),
            catalog(
                field_names=("AStart", "AEnd", "AStart", "AEnd"),
                field_offsets_by_index={0: 100, 1: 180, 2: 100, 3: 280},
            ),
        )
        twin = report.twin_field_presence[0]
        self.assertEqual(twin.range_status, "offsets_ambiguous")
        self.assertEqual(twin.candidate_pairs, ())
        self.assertIsNone(twin.ordered_pair)
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_partial_repeated_ranges_do_not_yield_a_graphic_candidate(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1",
                field_names=(
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                    "SignOfSignerStart0",
                ),
                field_offsets_by_index={0: 100, 1: 180, 2: 200},
                field_anchor_lengths={"SignOfSignerEnd0": 0},
                graphic_offsets={"Image1": 140},
            ),
        )
        twin = report.twin_field_presence[0]
        self.assertEqual(twin.range_status, "partial_candidates")
        self.assertEqual(twin.candidate_pairs, ((0, 1),))
        self.assertEqual(twin.unmatched_start_field_indices, (2,))
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_overlapping_or_nested_candidate_ranges_are_ambiguous(self):
        report = inspect_word_image_mapping(
            config("<field id='AStart†AEnd' mimetype='image/png'/>"),
            catalog(
                field_names=("AStart", "AEnd", "AStart", "AEnd"),
                field_offsets_by_index={0: 100, 1: 250, 2: 200, 3: 300},
            ),
        )
        twin = report.twin_field_presence[0]
        self.assertEqual(twin.range_status, "overlapping_ranges")
        self.assertEqual(twin.candidate_pairs, ())
        self.assertIsNone(twin.ordered_pair)
        self.assertEqual(twin.unmatched_start_field_indices, (0, 2))
        self.assertEqual(twin.unmatched_end_field_indices, (1, 3))
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_duplicate_end_and_cross_marker_offsets_are_also_ambiguous(self):
        for names, offsets in (
            (
                ("AStart", "AEnd", "AStart", "AEnd"),
                {0: 100, 1: 180, 2: 200, 3: 180},
            ),
            (("AStart", "AEnd"), {0: 100, 1: 100}),
        ):
            with self.subTest(offsets=offsets):
                report = inspect_word_image_mapping(
                    config("<field id='AStart†AEnd' mimetype='image/png'/>"),
                    catalog(field_names=names, field_offsets_by_index=offsets),
                )
                twin = report.twin_field_presence[0]
                self.assertEqual(twin.range_status, "offsets_ambiguous")
                self.assertEqual(twin.candidate_pairs, ())
                self.assertIsNone(twin.ordered_pair)
                self.assertEqual(report.candidates, ())
                self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_twin_pairs_follow_document_offsets_not_field_enumeration(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>",
            ),
            catalog(
                field_names=(
                    "SignOfSignerStart0", "SignOfSignerEnd1",
                    "SignOfSignerStart1", "SignOfSignerEnd0",
                ),
                field_offsets_by_index={0: 100, 1: 300, 2: 200, 3: 180},
            ),
        )
        first, second = report.twin_field_presence
        self.assertEqual(first.candidate_pairs, ((0, 3),))
        self.assertEqual(second.candidate_pairs, ((2, 1),))
        self.assertEqual(first.range_status, "ordered_candidate")
        self.assertEqual(second.range_status, "ordered_candidate")

    def test_reports_reversed_and_sequential_twin_field_occurrences(self):
        reversed_report = inspect_word_image_mapping(
            config("<field id='AStart†AEnd' mimetype='image/png'/>"),
            catalog(
                field_names=("AEnd", "AStart"),
                field_offsets_by_index={0: 100, 1: 200},
            ),
        )
        self.assertEqual(reversed_report.twin_field_presence[0].range_status, "reversed")
        self.assertIsNone(reversed_report.twin_field_presence[0].ordered_pair)
        self.assertEqual(reversed_report.twin_field_presence[0].candidate_pairs, ())

        repeated_report = inspect_word_image_mapping(
            config("<field id='AStart†AEnd' mimetype='image/png'/>"),
            catalog(
                field_names=("AStart", "AEnd", "AStart", "AEnd"),
                field_offsets_by_index={0: 100, 1: 180, 2: 200, 3: 280},
            ),
        )
        repeated = repeated_report.twin_field_presence[0]
        self.assertEqual(repeated.range_status, "multiple_ordered_candidates")
        self.assertEqual(repeated.candidate_pairs, ((0, 1), (2, 3)))
        self.assertIsNone(repeated.ordered_pair)

        partial_report = inspect_word_image_mapping(
            config("<field id='AStart†AEnd' mimetype='image/png'/>"),
            catalog(
                field_names=("AStart", "AEnd", "AStart"),
                field_offsets_by_index={0: 100, 1: 180, 2: 200},
            ),
        )
        partial = partial_report.twin_field_presence[0]
        self.assertEqual(partial.range_status, "partial_candidates")
        self.assertEqual(partial.candidate_pairs, ((0, 1),))
        self.assertEqual(partial.unmatched_start_field_indices, (2,))

    def test_reports_twin_marker_presence_case_insensitively(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
            ),
            catalog(
                field_names=("signofsignerstart0", "SIGNOFSIGNEREND0")
            ),
        )
        self.assertEqual(len(report.twin_field_presence), 1)
        self.assertTrue(report.twin_field_presence[0].start_present)
        self.assertTrue(report.twin_field_presence[0].end_present)
        self.assertTrue(report.twin_field_presence[0].pair_present)

    def test_maps_graphic_by_exact_indexed_signer_anchor_marker(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>",
            ),
            catalog(
                "Image1",
                anchor_markers={"Image1": "signer_end_0"},
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
            ),
        )
        self.assertEqual(
            [(item.field_index, item.matched_member, item.writer_graphic_name, item.match_kind)
             for item in report.candidates],
            [(0, "SignOfSignerEnd0", "Image1", "anchor_marker")],
        )
        self.assertEqual(report.unmatched_image_field_indices, (1,))
        self.assertEqual(report.ambiguous_image_field_indices, ())





    def test_maps_signature_graphic_by_exact_twin_end_anchor_offset(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1",
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
                field_offsets={"SignOfSignerStart0": 100, "SignOfSignerEnd0": 180},
                field_anchor_lengths={"SignOfSignerEnd0": 0},
                graphic_offsets={"Image1": 180},
            ),
        )
        self.assertEqual(len(report.candidates), 1)
        self.assertEqual(report.candidates[0].writer_graphic_name, "Image1")
        self.assertEqual(report.candidates[0].matched_member, "SignOfSignerEnd0")
        self.assertEqual(report.candidates[0].match_kind, "twin_end_anchor_offset")

    def test_signer_field_and_single_graphic_in_same_text_frame_are_review_candidate(self):
        frame = WriterTextFrameInfo(
            name="HeaderFrame1",
            property_names=("AnchorType",),
            contained_text_fields=(
                WriterTextFrameFieldInfo(
                    implementation_name="com.sun.star.comp.Writer.SwXTextField",
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0",
                    relative_start_offset=19,
                ),
            ),
            contained_graphic_objects=(
                WriterTextFrameGraphicInfo(
                    name="FrameImage1",
                    property_names=("Graphic", "GraphicURL"),
                    relative_start_offset=19,
                ),
            ),
        )
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog("FrameImage1", text_frame_details=(frame,)),
        )
        self.assertEqual(len(report.candidates), 1)
        candidate = report.candidates[0]
        self.assertEqual(candidate.writer_graphic_name, "FrameImage1")
        self.assertEqual(candidate.matched_member, "SignOfSignerEnd0")
        self.assertEqual(candidate.match_kind, "text_frame_co_residence_review")
        self.assertEqual(candidate.writer_text_frame_name, "HeaderFrame1")
        self.assertEqual(report.ambiguous_image_field_indices, ())
        self.assertEqual(report.unmatched_image_field_indices, ())

    def test_two_signers_in_one_text_frame_map_by_exact_field_end_identity(self):
        frame = WriterTextFrameInfo(
            name="HeaderFrame1",
            property_names=("AnchorType",),
            contained_text_fields=(
                WriterTextFrameFieldInfo(
                    implementation_name="com.sun.star.comp.Writer.SwXTextField",
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0",
                ),
                WriterTextFrameFieldInfo(
                    implementation_name="com.sun.star.comp.Writer.SwXTextField",
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd1",
                ),
            ),
            contained_graphic_objects=(
                WriterTextFrameGraphicInfo(
                    "FrameImage0",
                    ("GraphicURL",),
                    coincident_field_names=("SignOfSignerEnd0",),
                ),
                WriterTextFrameGraphicInfo(
                    "FrameImage1",
                    ("GraphicURL",),
                    coincident_field_names=("SignOfSignerEnd1",),
                ),
            ),
        )
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>",
            ),
            catalog(
                "FrameImage0",
                "FrameImage1",
                text_frame_details=(frame,),
            ),
        )
        self.assertEqual(len(report.candidates), 2)
        by_member = {item.matched_member: item for item in report.candidates}
        self.assertEqual(
            {member: item.writer_graphic_name for member, item in by_member.items()},
            {
                "SignOfSignerEnd0": "FrameImage0",
                "SignOfSignerEnd1": "FrameImage1",
            },
        )
        self.assertEqual(
            {item.match_kind for item in report.candidates},
            {"text_frame_field_end_anchor"},
        )
        self.assertEqual(
            {item.writer_text_frame_name for item in report.candidates},
            {"HeaderFrame1"},
        )
        self.assertEqual(report.ambiguous_image_field_indices, ())
        self.assertEqual(report.unmatched_image_field_indices, ())

    def test_text_frame_field_end_name_match_is_case_insensitive(self):
        frame = WriterTextFrameInfo(
            name="HeaderFrame",
            property_names=("AnchorType",),
            contained_text_fields=(
                WriterTextFrameFieldInfo(
                    implementation_name="com.sun.star.comp.Writer.SwXTextField",
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0",
                ),
            ),
            contained_graphic_objects=(
                WriterTextFrameGraphicInfo(
                    "SignatureGraphic",
                    ("GraphicURL",),
                    coincident_field_names=("signofsignerend0",),
                ),
            ),
        )
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog("SignatureGraphic", text_frame_details=(frame,)),
        )
        self.assertEqual(len(report.candidates), 1)
        self.assertEqual(
            report.candidates[0].match_kind,
            "text_frame_field_end_anchor",
        )
        self.assertEqual(report.candidates[0].writer_graphic_name, "SignatureGraphic")

    def test_exact_field_end_with_an_extra_unassociated_graphic_is_ambiguous(self):
        frame = WriterTextFrameInfo(
            name="HeaderFrame1",
            property_names=(),
            contained_text_fields=(
                WriterTextFrameFieldInfo(
                    implementation_name="com.sun.star.comp.Writer.SwXTextField",
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0",
                ),
            ),
            contained_graphic_objects=(
                WriterTextFrameGraphicInfo(
                    "FrameImage0",
                    ("GraphicURL",),
                    coincident_field_names=("SignOfSignerEnd0",),
                ),
                WriterTextFrameGraphicInfo(
                    "FrameImageExtra",
                    ("GraphicURL",),
                ),
            ),
        )
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"
            ),
            catalog(
                "FrameImage0",
                "FrameImageExtra",
                text_frame_details=(frame,),
            ),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))
        self.assertEqual(report.unmatched_image_field_indices, ())

    def test_multiple_graphics_in_signer_text_frame_remain_ambiguous(self):
        frame = WriterTextFrameInfo(
            name="HeaderFrame1",
            property_names=("AnchorType",),
            contained_text_fields=(
                WriterTextFrameFieldInfo(
                    implementation_name="com.sun.star.comp.Writer.SwXTextField",
                    supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                    custom_property_name="SignOfSignerEnd0",
                ),
            ),
            contained_graphic_objects=(
                WriterTextFrameGraphicInfo(
                    "FrameImage1",
                    ("GraphicURL",),
                    coincident_field_names=("SignOfSignerEnd0",),
                ),
                WriterTextFrameGraphicInfo(
                    "FrameImage2",
                    ("GraphicURL",),
                    coincident_field_names=("SignOfSignerEnd0",),
                ),
            ),
        )
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog("FrameImage1", "FrameImage2", text_frame_details=(frame,)),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))
        self.assertEqual(report.unmatched_image_field_indices, ())

    def test_repeated_signer_field_across_text_frames_remains_ambiguous(self):
        def frame(name, graphic_name=None):
            return WriterTextFrameInfo(
                name=name,
                property_names=("AnchorType",),
                contained_text_fields=(
                    WriterTextFrameFieldInfo(
                        implementation_name="com.sun.star.comp.Writer.SwXTextField",
                        supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                        custom_property_name="SignOfSignerEnd0",
                    ),
                ),
                contained_graphic_objects=(
                    (WriterTextFrameGraphicInfo(graphic_name, ("GraphicURL",)),)
                    if graphic_name is not None else ()
                ),
            )

        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "FrameImage1",
                "FrameImage2",
                text_frame_details=(
                    frame("HeaderFrame1", "FrameImage1"),
                    frame("HeaderFrame2"),
                ),
            ),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_missing_docproperty_result_length_does_not_guess_end_anchor(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1",
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
                field_offsets={"SignOfSignerStart0": 100, "SignOfSignerEnd0": 180},
                graphic_offsets={"Image1": 180},
            ),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.unmatched_image_field_indices, (0,))
        self.assertEqual(report.ambiguous_image_field_indices, ())

    def test_maps_graphic_at_end_of_docproperty_result_range(self):
        # Synthetic catalog fixture only: it checks the range-matching rule.
        # It does not import a cached INCLUDEPICTURE graphic from DOCX/Word.
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1",
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
                field_offsets={"SignOfSignerStart0": 7, "SignOfSignerEnd0": 10},
                field_anchor_lengths={"SignOfSignerStart0": 3, "SignOfSignerEnd0": 31},
                graphic_offsets={"Image1": 41},
            ),
        )
        self.assertEqual(len(report.candidates), 1)
        self.assertEqual(report.candidates[0].writer_graphic_name, "Image1")
        self.assertEqual(report.candidates[0].match_kind, "twin_end_anchor_offset")
        self.assertEqual(report.candidates[0].occurrence_index, 0)

    def test_maps_unique_graphic_inside_exact_twin_range_as_review_candidate(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1",
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
                field_offsets_by_index={0: 100, 1: 180, 2: 200, 3: 280},
                field_anchor_lengths={"SignOfSignerEnd0": 0},
                graphic_offsets={"Image1": 140},
            ),
        )
        self.assertEqual(report.candidates[0].match_kind, "twin_range_anchor")



    def test_maps_repeated_twin_ranges_to_distinct_graphics_by_occurrence(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1", "Image2",
                field_names=(
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                ),
                field_offsets_by_index={0: 100, 1: 180, 2: 200, 3: 280},
                field_anchor_lengths={"SignOfSignerEnd0": 0},
                graphic_offsets={"Image1": 140, "Image2": 240},
            ),
        )
        self.assertEqual(len(report.candidates), 2)
        self.assertEqual(
            [(item.occurrence_index, item.writer_graphic_name) for item in report.candidates],
            [(0, "Image1"), (1, "Image2")],
        )
        self.assertEqual(
            [(item.twin_start_field_index, item.twin_end_field_index) for item in report.candidates],
            [(0, 1), (2, 3)],
        )
        self.assertEqual(report.ambiguous_image_field_indices, ())

    def test_partial_repeated_twin_graphic_mapping_is_not_applied_as_candidate(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1",
                field_names=(
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                    "SignOfSignerStart0", "SignOfSignerEnd0",
                ),
                field_offsets={"SignOfSignerStart0": 100, "SignOfSignerEnd0": 180},
                field_anchor_lengths={"SignOfSignerEnd0": 0},
                graphic_offsets={"Image1": 140},
            ),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_multiple_graphics_inside_twin_range_remain_ambiguous(self):
        report = inspect_word_image_mapping(
            config("<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>"),
            catalog(
                "Image1", "Image2",
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
                field_offsets={"SignOfSignerStart0": 100, "SignOfSignerEnd0": 180},
                field_anchor_lengths={"SignOfSignerEnd0": 0},
                graphic_offsets={"Image1": 140, "Image2": 150},
            ),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_signature_twin_start_marker_is_not_a_graphic_target(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
            ),
            catalog(
                "Image1",
                anchor_markers={"Image1": "signer_start_0"},
                field_names=("SignOfSignerStart0", "SignOfSignerEnd0"),
            ),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.unmatched_image_field_indices, (0,))
        self.assertEqual(report.ambiguous_image_field_indices, ())

    def test_reports_native_sign_end_fields_for_multiple_signers(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSenderStart†SignOfSenderEnd' mimetype='image/png'/>",
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>",
                "<field id='OrdinaryImage' mimetype='image/png'/>",
            ),
            catalog(),
        )
        self.assertEqual(report.native_sign_end_field_indices, (0, 1, 2))
        # This is only the native field-selection inventory; it must not
        # silently turn into image-to-signer or Writer-graphic assignments.
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.unmatched_image_field_indices, (0, 1, 2, 3))

    def test_generic_anchor_marker_does_not_guess_signer_index(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='SignOfSignerStart0†SignOfSignerEnd0' mimetype='image/png'/>",
                "<field id='SignOfSignerStart1†SignOfSignerEnd1' mimetype='image/png'/>",
            ),
            catalog("Image1", anchor_markers={"Image1": "signer_start"}),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.unmatched_image_field_indices, (0, 1))
        self.assertEqual(report.ambiguous_image_field_indices, ())

    def test_unique_casefold_candidate_is_only_a_review_hint(self):
        report = inspect_word_image_mapping(
            config("<field id='signature' mimetype='image/png'/>"),
            catalog("Signature"),
        )
        self.assertEqual(report.candidates[0].match_kind, "casefold")

    def test_casefold_collision_is_ambiguous(self):
        report = inspect_word_image_mapping(
            config("<field id='signature' mimetype='image/png'/>"),
            catalog("Signature", "SIGNATURE"),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0,))

    def test_one_graphic_cannot_be_assigned_to_duplicate_image_fields(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='Signature' mimetype='image/png'/>",
                "<field id='Signature' mimetype='image/png'/>",
            ),
            catalog("Signature"),
        )
        self.assertEqual(report.candidates, ())
        self.assertEqual(report.ambiguous_image_field_indices, (0, 1))

    def test_non_image_fields_are_ignored_and_unmatched_images_reported(self):
        report = inspect_word_image_mapping(
            config(
                "<field id='LetterSubject' mimetype='text/plain'>x</field>",
                "<field id='QR' mimetype='image/png'/>",
            ),
            catalog("OtherGraphic"),
        )
        self.assertEqual(report.image_field_count, 1)
        self.assertEqual(report.unmatched_image_field_indices, (1,))


if __name__ == "__main__":
    unittest.main()
