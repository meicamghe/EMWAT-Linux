"""Index-aware audit of native Word properties, XML fields and Writer candidates.

Native analysis establishes that the Word custom-property enumeration index is
paired with the wordConfig.fields index. The raw property name is a separate
dictionary key and need not equal the XML field ID. This report preserves that
distinction and only reports Writer name candidates; it never mutates a file.
"""
from __future__ import annotations

from dataclasses import dataclass

from emwat_linux.native_field_target_semantics import native_fill_image_field_destination
from emwat_linux.word_fields import WordCustomPropertyFieldMaps, parse_word_field_identifier
from emwat_linux.writer_inspector import WriterDocumentCatalog


_NATIVE_SPECIAL_TRANSFORM_FIELD_IDS = frozenset({
    "LetterRegistrationDate",
    "LetterRegistrationNo",
    "ProduceDate",
})


@dataclass(frozen=True)
class NativeWordWriterTargetCandidate:
    """Exact-name Writer target candidate and the source identity that matched."""

    identifier_source: str
    target_kind: str
    target_name: str


@dataclass(frozen=True)
class NativeWordFieldAlignmentRow:
    index: int
    word_property_name: str
    xml_field_id: str | None
    word_twin_members: tuple[str, ...]
    xml_twin_members: tuple[str, ...]
    xml_encryption: str | None
    xml_mimetype: str | None
    xml_external_parameter: str | None
    xml_separator: str | None
    xml_concater: str | None
    xml_concator: str | None
    xml_text_present: bool | None
    writer_target_candidates: tuple[NativeWordWriterTargetCandidate, ...]
    property_name_equals_xml_field_id: bool | None
    writer_custom_property_exists: bool
    writer_docinfo_custom_field_exists: bool
    native_fill_image_destination: str | None
    native_special_transform_candidate: bool
    special_transform_gate: str


@dataclass(frozen=True)
class NativeWordFieldAlignmentAudit:
    rows: tuple[NativeWordFieldAlignmentRow, ...]
    writer_properties_missing: tuple[str, ...]
    writer_docinfo_fields_missing: tuple[str, ...]
    property_xml_id_mismatches: tuple[tuple[str, str], ...]
    mapping_policy: str = "native_index_pairing_writer_exact_name_candidates_only"


def audit_native_word_field_alignment(
    word_maps: WordCustomPropertyFieldMaps,
    writer_catalog: WriterDocumentCatalog,
) -> NativeWordFieldAlignmentAudit:
    """Join Word property names to XML fields by native index, then audit Writer.

    The index join is grounded in the recovered AddCustomDocPropertiesToDic
    implementation. Writer custom properties and DocInfo.Custom fields are
    checked by exact name independently. A match does not prove the field's
    business meaning or display behavior. It also classifies the recovered
    FillImageField destination using the supplied ordered Word custom-property
    keys. This is a static candidate only: the native special-field transform
    gate requires the post-filter runtime key set, which this Writer catalog
    cannot establish, so the report never claims the transform is enabled.
    """
    descriptors = sorted(
        (*word_maps.singles, *word_maps.twins),
        key=lambda item: item.index,
    )
    # Native FillImageField consults the Word-side runtime dictionary keys,
    # not LibreOffice's imported custom-property inventory. Preserve that
    # distinction: descriptor names are the recovered Word keys; Writer names
    # remain candidates checked separately below.
    native_word_property_keys = tuple(item.property_name for item in descriptors)
    writer_properties = set(writer_catalog.custom_document_properties_in_info_order)
    writer_docinfo_fields = {
        field.custom_property_name
        for field in writer_catalog.text_fields
        if field.custom_property_name is not None
    }
    writer_target_groups = (
        ("custom_document_property", writer_catalog.custom_document_properties_in_info_order),
        ("docinfo_custom_text_field", tuple(writer_docinfo_fields)),
        ("bookmark", writer_catalog.bookmarks),
        ("named_range", writer_catalog.named_ranges),
        ("text_section", writer_catalog.text_sections),
        ("text_table", writer_catalog.text_tables),
        ("text_frame", writer_catalog.text_frames),
        ("graphic_object", writer_catalog.graphic_objects),
        ("document_index", writer_catalog.document_indexes),
    )

    rows: list[NativeWordFieldAlignmentRow] = []
    missing_properties: list[str] = []
    missing_docinfo: list[str] = []
    mismatches: list[tuple[str, str]] = []

    for descriptor in descriptors:
        xml_field = descriptor.xml_field
        xml_field_id = xml_field.field_id if xml_field is not None else None
        xml_attributes = xml_field.attributes if xml_field is not None else {}
        word_twin_members: tuple[str, ...] = ()
        if hasattr(descriptor, "first_field_name"):
            word_twin_members = (
                descriptor.first_field_name,
                descriptor.second_field_name,
            )
        xml_identifier = (
            parse_word_field_identifier(xml_field_id)
            if xml_field_id is not None
            else None
        )
        xml_twin_members = (
            (xml_identifier.first, xml_identifier.second or "")
            if xml_identifier is not None and xml_identifier.is_twin
            else ()
        )
        equal = (
            descriptor.property_name == xml_field_id
            if xml_field_id is not None
            else None
        )
        property_exists = descriptor.property_name in writer_properties
        docinfo_exists = descriptor.property_name in writer_docinfo_fields
        identifier_sources = [("word_property_name", descriptor.property_name)]
        if xml_field_id is not None:
            identifier_sources.append(("xml_field_id", xml_field_id))
        identifier_sources.extend(
            (f"word_twin_member_{position}", member)
            for position, member in enumerate(word_twin_members, start=1)
        )
        identifier_sources.extend(
            (f"xml_twin_member_{position}", member)
            for position, member in enumerate(xml_twin_members, start=1)
        )
        writer_candidates = tuple(
            NativeWordWriterTargetCandidate(
                identifier_source=identifier_source,
                target_kind=target_kind,
                target_name=identifier,
            )
            for identifier_source, identifier in identifier_sources
            for target_kind, target_names in writer_target_groups
            if identifier in target_names
        )
        if not property_exists:
            missing_properties.append(descriptor.property_name)
        if not docinfo_exists:
            missing_docinfo.append(descriptor.property_name)
        if equal is False:
            mismatches.append((descriptor.property_name, xml_field_id or ""))

        rows.append(NativeWordFieldAlignmentRow(
            index=descriptor.index,
            word_property_name=descriptor.property_name,
            xml_field_id=xml_field_id,
            word_twin_members=word_twin_members,
            xml_twin_members=xml_twin_members,
            xml_encryption=xml_attributes.get("encryption"),
            xml_mimetype=xml_attributes.get("mimetype"),
            xml_external_parameter=xml_attributes.get("paramId"),
            xml_separator=xml_attributes.get("separator"),
            xml_concater=xml_attributes.get("concater"),
            xml_concator=xml_attributes.get("concator"),
            xml_text_present=bool(xml_field.text) if xml_field is not None else None,
            writer_target_candidates=writer_candidates,
            property_name_equals_xml_field_id=equal,
            writer_custom_property_exists=property_exists,
            writer_docinfo_custom_field_exists=docinfo_exists,
            native_fill_image_destination=(
                native_fill_image_field_destination(xml_field_id, native_word_property_keys)
                if xml_field_id is not None
                else None
            ),
            native_special_transform_candidate=(
                xml_field_id in _NATIVE_SPECIAL_TRANSFORM_FIELD_IDS
                if xml_field_id is not None
                else False
            ),
            special_transform_gate=(
                "requires_verified_post_filter_runtime_keys"
                if xml_field_id in _NATIVE_SPECIAL_TRANSFORM_FIELD_IDS
                else "not_applicable"
            ),
        ))

    return NativeWordFieldAlignmentAudit(
        rows=tuple(rows),
        writer_properties_missing=tuple(missing_properties),
        writer_docinfo_fields_missing=tuple(missing_docinfo),
        property_xml_id_mismatches=tuple(mismatches),
    )


__all__ = [
    "NativeWordFieldAlignmentRow",
    "NativeWordFieldAlignmentAudit",
    "NativeWordWriterTargetCandidate",
    "audit_native_word_field_alignment",
]
