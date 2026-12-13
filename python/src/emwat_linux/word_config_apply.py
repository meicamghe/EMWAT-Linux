"""Apply exact WordConfig text values to verified Writer field destinations.

CustomDocumentProperties and native Field.Result.Text destinations are
handled separately. Verified DocInfo.Custom fields are refreshed through their
exactly named user properties so the field objects survive later requests.
Image payloads, external parameters, ambiguous fields, and unverified targets
remain untouched.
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
from emwat_linux.writer_inspector import WriterDocumentCatalog, inspect_writer_document
from emwat_linux.writer_properties import (
    set_custom_document_properties_and_refresh,
    set_verified_docinfo_custom_fields_and_refresh,
)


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
    updated_result_text_field_ids: tuple[str, ...] = ()
    updated_result_text_field_indices: tuple[int, ...] = ()
    native_result_text_update_error: str | None = None
    native_result_text_unsafe_range_field_indices: tuple[int, ...] = ()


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



def _apply_native_docinfo_custom_fields(
    document: object,
    decoded_fields: tuple[object, ...],
    catalog: WriterDocumentCatalog,
    candidates: tuple[dict[str, object], ...],
    *,
    native_compatibility_enabled: bool,
) -> tuple[tuple[str, ...], tuple[int, ...]]:
    """Refresh exact verified DocInfo.Custom fields without replacing anchors.

    A DocInfo.Custom field is bound to a user-defined document property by its
    exact Name. Updating that property and refreshing Writer retains the field
    object and its code for subsequent Almas requests. Replacing the anchor via
    XTextRange.setString would flatten the field and prevent later refreshes.
    """
    eligible_candidates = tuple(
        candidate for candidate in candidates
        if candidate.get("match_kind") in {
            "custom_property_name",
            "anchor_marker_and_custom_property",
        }
    )
    if not eligible_candidates:
        return (), ()

    fields = document.getTextFields()
    enumeration = fields.createEnumeration()
    writer_objects: list[object] = []
    while enumeration.hasMoreElements():
        writer_objects.append(enumeration.nextElement())

    metadata_by_index = {
        item.enumeration_index: item for item in catalog.text_fields
    }
    prepared: list[tuple[int, int, str, str]] = []
    seen_indices: set[int] = set()
    seen_names: set[str] = set()

    for candidate in eligible_candidates:
        field_index = candidate.get("word_config_field_index")
        writer_index = candidate.get("writer_text_field_index")
        field_id = candidate.get("field_id")
        if (
            type(field_index) is not int
            or type(writer_index) is not int
            or not isinstance(field_id, str)
            or not 0 <= field_index < len(decoded_fields)
            or not 0 <= writer_index < len(writer_objects)
            or writer_index in seen_indices
            or field_id.casefold() in seen_names
        ):
            continue

        source = decoded_fields[field_index]
        metadata = metadata_by_index.get(writer_index)
        if (
            metadata is None
            or metadata.custom_property_name != field_id
            or "com.sun.star.text.TextField.DocInfo.Custom" not in metadata.supported_services
            or "Name" not in metadata.property_names
            or not metadata.anchor_present
            or metadata.anchor_text_length_chars is None
            or getattr(source, "field_id", None) != field_id
            or bool(getattr(source, "is_image", False))
            or getattr(source, "external_parameter", None)
            or (
                getattr(source, "mimetype", None)
                and str(getattr(source, "mimetype")).casefold() != "text/plain"
            )
            or not isinstance(getattr(source, "value", None), str)
            or native_fill_image_field_destination(
                field_id, catalog.custom_document_properties_in_info_order
            ) != "field_result_text"
        ):
            continue

        writer_field = writer_objects[writer_index]
        try:
            if str(writer_field.getImplementationName()) != metadata.implementation_name:
                continue
            if str(writer_field.getPropertyValue("Name")) != field_id:
                continue
            anchor = writer_field.getAnchor()
            if anchor is None:
                continue
            current = anchor.getString()
            if (
                not isinstance(current, str)
                or len(current) != metadata.anchor_text_length_chars
            ):
                continue
        except Exception:
            continue

        value = apply_native_special_field_transform(
            field_id,
            source.value,
            native_compatibility_enabled=native_compatibility_enabled,
        )
        prepared.append((writer_index, field_index, field_id, value))
        seen_indices.add(writer_index)
        seen_names.add(field_id.casefold())

    if not prepared:
        return (), ()

    updates = {item[2]: item[3] for item in prepared}
    set_verified_docinfo_custom_fields_and_refresh(document, updates)

    # Refresh must not flatten or remove the exact fields. Re-enumerate the
    # live UNO field collection and verify each exact Name and implementation.
    refreshed_enumeration = document.getTextFields().createEnumeration()
    refreshed_names: dict[str, str] = {}
    while refreshed_enumeration.hasMoreElements():
        refreshed_field = refreshed_enumeration.nextElement()
        try:
            name = str(refreshed_field.getPropertyValue("Name"))
            implementation = str(refreshed_field.getImplementationName())
        except Exception:
            continue
        if name in {item[2] for item in prepared}:
            refreshed_names[name] = implementation
    if any(
        refreshed_names.get(field_id) != metadata_by_index[writer_index].implementation_name
        for writer_index, _field_index, field_id, _value in prepared
    ):
        raise RuntimeError("verified_docinfo_field_missing_after_refresh")

    return (
        tuple(item[2] for item in prepared),
        tuple(item[1] for item in prepared),
    )


def apply_exact_word_config_fields(
    document: object,
    config: WordDocumentConfig,
    catalog: WriterDocumentCatalog,
) -> WordConfigApplyReport:
    """Apply exact native WordConfig text fields to verified Writer targets.

    The custom-property path updates exact existing document properties and
    refreshes Writer fields once. The Field.Result.Text path requires an exact
    DocInfo.Custom field name, matching Writer enumeration index and
    implementation, and an unchanged anchor-length snapshot. It updates the
    exact named user property and refreshes Writer instead of replacing the
    anchor range, preserving the field object for later requests. When the
    custom-property path runs first, the Writer catalog is rebuilt before the
    result-text candidates are applied. No fuzzy or position-based target
    selection is used.
    Image and external-parameter fields remain untouched.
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
    # The native +0x64 gate is the document's custom-property dictionary,
    # not the set of imported Writer DocInfo.Custom text fields.
    # Do not infer the native Windows RtlDate runtime gate from Writer's
    # imported custom-property list. Live Almas testing showed that this proxy
    # can reverse an already-correct date/number value. Keep the compatibility
    # transform dormant until the exact native gate can be observed reliably.
    native_gate = False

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
    result_catalog = catalog
    result_text_update_error: str | None = None
    if transformed:
        set_custom_document_properties_and_refresh(
            document, as_custom_property_update_mapping(transformed)
        )
        # Refresh may change field-result lengths. Re-inventory before using
        # the anchor snapshot so result-text writes cannot target stale ranges.
        try:
            result_catalog = inspect_writer_document(document)
        except Exception:
            result_catalog = None
            result_text_update_error = "native_result_text_catalog_refresh_failed"

    if result_catalog is not None:
        (
            native_result_text_candidates,
            native_result_text_unmapped,
            native_result_text_ambiguous,
        ) = _native_result_text_candidate_report(
            decoded,
            result_catalog,
            tuple(result_catalog.custom_document_properties_in_info_order),
        )

    updated_result_text_ids: tuple[str, ...] = ()
    updated_result_text_indices: tuple[int, ...] = ()
    if result_catalog is not None and result_text_update_error is None:
        try:
            (
                updated_result_text_ids,
                updated_result_text_indices,
            ) = _apply_native_docinfo_custom_fields(
                document,
                decoded,
                result_catalog,
                native_result_text_candidates,
                native_compatibility_enabled=native_gate,
            )
        except Exception:
            # Keep document opening best-effort; retain only a fixed diagnostic code.
            result_text_update_error = "native_docinfo_custom_field_update_failed"

    return WordConfigApplyReport(
        updated_field_ids=tuple(item.field_id for item in transformed),
        updated_field_indices=tuple(item.field_index for item in transformed),
        skipped_field_indices=tuple(sorted(skipped)),
        native_transform_gate_enabled=native_gate,
        native_transform_gate_source="native_runtime_gate_not_proven",
        native_result_text_candidates=native_result_text_candidates,
        native_result_text_unmapped_field_indices=native_result_text_unmapped,
        native_result_text_ambiguous_field_indices=native_result_text_ambiguous,
        updated_result_text_field_ids=updated_result_text_ids,
        updated_result_text_field_indices=updated_result_text_indices,
        native_result_text_update_error=result_text_update_error,
        native_result_text_unsafe_range_field_indices=(),
    )


# Backward-compatible name retained for callers from earlier bridge versions.
apply_exact_word_config_custom_properties = apply_exact_word_config_fields

__all__ = [
    "WordConfigApplyReport",
    "apply_exact_word_config_fields",
    "apply_exact_word_config_custom_properties",
]
