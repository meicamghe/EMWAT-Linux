"""Evidence-bounded candidate matching for EMWAT image fields and Writer anchors.

This module reports exact-name structural coincidences only. It does not
assume that Word field names are Writer anchors, infer placement semantics,
read document content, or mutate the Writer document.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from emwat_linux.word_fields import DecodedWordField
from emwat_linux.writer_inspector import WriterDocumentCatalog


@dataclass(frozen=True)
class WriterAnchorCandidate:
    field_part: str
    anchor_kind: str
    anchor_name: str


@dataclass(frozen=True)
class ImageFieldAnchorAudit:
    field_id: str
    candidates: tuple[WriterAnchorCandidate, ...]


def audit_image_field_anchor_candidates(
    fields: Sequence[DecodedWordField],
    writer_catalog: WriterDocumentCatalog,
) -> tuple[ImageFieldAnchorAudit, ...]:
    """Find exact structural-name intersections for image field identifiers.

    For a twin field, the full identifier and both dagger-separated members
    are checked independently. Besides document structures, this includes
    custom-property names and DocInfo.Custom field references. All matches
    are case-sensitive and preserve catalog order. They are leads for manual
    verification, never proof of an insertion anchor.
    """
    structures = (
        ("bookmark", writer_catalog.bookmarks),
        ("named_range", writer_catalog.named_ranges),
        ("text_section", writer_catalog.text_sections),
        ("text_table", writer_catalog.text_tables),
        ("text_frame", writer_catalog.text_frames),
        ("graphic_object", writer_catalog.graphic_objects),
        ("document_index", writer_catalog.document_indexes),
        ("custom_document_property", writer_catalog.custom_document_properties_in_info_order),
        (
            "docinfo_custom_text_field",
            tuple(
                field.custom_property_name
                for field in writer_catalog.text_fields
                if field.custom_property_name is not None
            ),
        ),
    )
    audits: list[ImageFieldAnchorAudit] = []
    for field in fields:
        if not field.is_image:
            continue
        identifier_parts = [("full", field.field_id)]
        if field.identifier.is_twin:
            identifier_parts.extend((
                ("first", field.identifier.first),
                ("second", field.identifier.second or ""),
            ))
        candidates: list[WriterAnchorCandidate] = []
        for field_part, name in identifier_parts:
            if not name:
                continue
            for anchor_kind, names in structures:
                if name in names:
                    candidates.append(WriterAnchorCandidate(
                        field_part=field_part,
                        anchor_kind=anchor_kind,
                        anchor_name=name,
                    ))
        audits.append(ImageFieldAnchorAudit(
            field_id=field.field_id,
            candidates=tuple(candidates),
        ))
    return tuple(audits)


__all__ = [
    "WriterAnchorCandidate",
    "ImageFieldAnchorAudit",
    "audit_image_field_anchor_candidates",
]
