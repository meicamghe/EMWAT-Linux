"""Apply only exact, unambiguous WordConfig fields to existing Writer custom fields.

This is the first native-like post-open fill stage. It never uses property order,
fuzzy matching, or guessed image anchors. Only exact WordConfig IDs that match
one existing Writer custom property and at least one DocInfo.Custom field are
eligible. Image fields, external parameters, ambiguous fields, and Word fields
whose native destination is Field.Result.Text remain untouched.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from emwat_linux.native_field_target_semantics import native_fill_image_field_destination
from emwat_linux.native_field_value_transforms import (
    apply_native_special_field_transform,
    should_enable_native_special_field_transform,
)
from emwat_linux.template_mapping import inspect_template_mapping
from emwat_linux.word_config import WordDocumentConfig
from emwat_linux.word_config_updates import (
    WordConfigTextUpdate,
    as_custom_property_update_mapping,
    build_word_config_text_updates,
)
from emwat_linux.word_fields import decode_word_fields
from emwat_linux.writer_inspector import WriterDocumentCatalog
from emwat_linux.writer_properties import set_custom_document_properties_and_refresh


@dataclass(frozen=True)
class WordConfigApplyReport:
    updated_field_ids: tuple[str, ...] = ()
    updated_field_indices: tuple[int, ...] = ()
    skipped_field_indices: tuple[int, ...] = ()
    native_transform_gate_enabled: bool = False
    native_transform_gate_source: str = "not_observed"
    native_result_text_candidates: tuple[dict[str, object], ...] = ()
    native_result_text_unmapped_field_indices: tuple[int, ...] = ()
    native_result_text_ambiguous_field_indices: tuple[int, ...] = ()


_NATIVE_RESULT_TEXT_MARKERS = {
    "LetterRegistrationDate": "letter_registration_date",
    "LetterRegistrationNo": "letter_registration_no",
    "ProduceDate": "produce_date",
    "letterId": "letter_id",
    "Receivers": "receivers",
    "ReceiverDeps": "receiver_deps",
    "ccReceivers": "cc_receivers",
    "ccReceiverDeps": "cc_receiver_deps",
}


def _native_result_text_candidate_report(
    decoded_fields: tuple[object, ...],
    catalog: WriterDocumentCatalog,
    property_names: tuple[str, ...],
) -> tuple[tuple[dict[str, object], ...], tuple[int, ...], tuple[int, ...]]:
    """Inventory exact Writer candidates for native Field.Result.Text branches.

    This is diagnostic-only. It never writes a Writer field or infers a target
    from enumeration order. A candidate requires an exact field ID marker or
    exact custom-property name and is reported with Content-property support.
    """
    candidates: list[dict[str, object]] = []
    unmapped: list[int] = []
    ambiguous: list[int] = []
    for field_index, source in enumerate(decoded_fields):
        field_id = getattr(source, "field_id", None)
        is_image = bool(getattr(source, "is_image", False))
        external_parameter = getattr(source, "external_parameter", None)
        if not isinstance(field_id, str) or is_image or external_parameter:
            continue
        if native_fill_image_field_destination(field_id, property_names) != "field_result_text":
            continue
        marker = _NATIVE_RESULT_TEXT_MARKERS.get(field_id)
        matches: list[tuple[int, object, str]] = []
        for writer_index, writer_field in enumerate(catalog.text_fields):
            marker_match = bool(
                marker
                and writer_field.anchor_marker_kind == marker
            )
            property_match = writer_field.custom_property_name == field_id
            if marker_match or property_match:
                match_kind = (
                    "anchor_marker_and_custom_property"
                    if marker_match and property_match
                    else "anchor_marker"
                    if marker_match
                    else "custom_property_name"
                )
                matches.append((writer_index, writer_field, match_kind))
        if len(matches) == 0:
            unmapped.append(field_index)
            continue
        if len(matches) > 1:
            ambiguous.append(field_index)
            continue
        writer_index, writer_field, match_kind = matches[0]
        candidates.append({
            "field_id": field_id,
            "word_config_field_index": field_index,
            "writer_text_field_index": writer_field.enumeration_index,
            "writer_implementation_name": writer_field.implementation_name,
            "anchor_marker_kind": writer_field.anchor_marker_kind,
            "content_property_available": "Content" in writer_field.property_names,
            "match_kind": match_kind,
        })
    return tuple(candidates), tuple(unmapped), tuple(ambiguous)


def apply_exact_word_config_custom_properties(
    document: object,
    config: WordDocumentConfig,
    catalog: WriterDocumentCatalog,
) -> WordConfigApplyReport:
    """Apply exact, unique text-property candidates and refresh Writer fields.

    The native RtlDate gate is checked against TDocumentCProperty (+0x64)
    after FillPrintDocFields has enumerated Word Fields. The positive-only
    Writer equivalent is the set of actual DocInfo.Custom text-field names.
    A custom document property by itself is insufficient: it can exist
    without a corresponding document field.
    """
    if not isinstance(config, WordDocumentConfig):
        raise TypeError("invalid_word_document_config")
    if not isinstance(catalog, WriterDocumentCatalog):
        raise TypeError("invalid_writer_document_catalog")

    mapping = inspect_template_mapping(config, catalog)
    decoded = decode_word_fields(config)
    property_names = tuple(catalog.custom_document_properties_in_info_order)
    property_name_set = set(property_names)
    (
        native_result_text_candidates,
        native_result_text_unmapped,
        native_result_text_ambiguous,
    ) = _native_result_text_candidate_report(decoded, catalog, property_names)
    writer_text_field_names = {
        field.custom_property_name
        for field in catalog.text_fields
        if field.custom_property_name is not None
    }
    native_gate = should_enable_native_special_field_transform(writer_text_field_names)

    eligible = tuple(
        candidate
        for candidate in mapping.config_field_property_candidates
        if candidate.match_kind == "exact"
        and candidate.field_id == candidate.custom_property_name
        and candidate.custom_property_name in property_name_set
        and candidate.custom_property_name in writer_text_field_names
        and native_fill_image_field_destination(
            candidate.field_id, property_names
        ) == "custom_document_properties"
    )
    target_counts = Counter(
        candidate.custom_property_name.casefold() for candidate in eligible
    )

    target_names_by_index: dict[int, str] = {}
    skipped: set[int] = set()
    for candidate in eligible:
        source = decoded[candidate.field_index]
        target = candidate.custom_property_name
        if target_counts[target.casefold()] != 1:
            skipped.add(candidate.field_index)
            continue
        if (
            source.external_parameter
            or source.is_image
            or (source.mimetype and source.mimetype.casefold() != "text/plain")
            or not isinstance(source.value, str)
        ):
            skipped.add(candidate.field_index)
            continue
        target_names_by_index[candidate.field_index] = target

    updates = build_word_config_text_updates(config, target_names_by_index)
    transformed = tuple(
        WordConfigTextUpdate(
            field_index=item.field_index,
            field_id=item.field_id,
            target_property_name=item.target_property_name,
            value=apply_native_special_field_transform(
                item.field_id,
                item.value,
                native_compatibility_enabled=native_gate,
            ),
        )
        for item in updates
    )
    if transformed:
        set_custom_document_properties_and_refresh(
            document, as_custom_property_update_mapping(transformed)
        )

    return WordConfigApplyReport(
        updated_field_ids=tuple(item.field_id for item in transformed),
        updated_field_indices=tuple(item.field_index for item in transformed),
        skipped_field_indices=tuple(sorted(skipped)),
        native_transform_gate_enabled=native_gate,
        native_transform_gate_source=(
            "writer_docinfo_custom_field_names"
            if native_gate
            else "writer_docinfo_custom_field_names_without_marker"
        ),
        native_result_text_candidates=native_result_text_candidates,
        native_result_text_unmapped_field_indices=native_result_text_unmapped,
        native_result_text_ambiguous_field_indices=native_result_text_ambiguous,
    )


__all__ = ["WordConfigApplyReport", "apply_exact_word_config_custom_properties"]
