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


def apply_exact_word_config_custom_properties(
    document: object,
    config: WordDocumentConfig,
    catalog: WriterDocumentCatalog,
    *,
    native_runtime_property_keys: tuple[str, ...] | None = None,
) -> WordConfigApplyReport:
    """Apply exact, unique text-property candidates and refresh Writer fields.

    RtlDate is a positive-only gate over the native TDocumentCProperty (+0x64)
    key set after FillPrintOptionForm and FillPrintDocFields. LibreOffice's
    custom-property inventory is not proven equivalent to that runtime key
    set, so it must never be used as a proxy. The transform remains disabled
    unless the caller supplies the corresponding native_runtime_property_keys
    captured from an evidence-equivalent runtime state.
    """
    if not isinstance(config, WordDocumentConfig):
        raise TypeError("invalid_word_document_config")
    if not isinstance(catalog, WriterDocumentCatalog):
        raise TypeError("invalid_writer_document_catalog")

    mapping = inspect_template_mapping(config, catalog)
    decoded = decode_word_fields(config)
    property_names = tuple(catalog.custom_document_properties_in_info_order)
    property_name_set = set(property_names)
    writer_text_field_names = {
        field.custom_property_name
        for field in catalog.text_fields
        if field.custom_property_name is not None
    }
    native_gate = (
        should_enable_native_special_field_transform(native_runtime_property_keys)
        if native_runtime_property_keys is not None
        else False
    )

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
            "native_runtime_property_keys"
            if native_runtime_property_keys is not None and native_gate
            else (
                "native_runtime_property_keys_without_marker"
                if native_runtime_property_keys is not None
                else "not_observed"
            )
        ),
    )


__all__ = ["WordConfigApplyReport", "apply_exact_word_config_custom_properties"]
