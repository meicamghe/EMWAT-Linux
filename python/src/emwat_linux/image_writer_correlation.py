"""Joined, metadata-only view of native image routes and Writer candidates.

The join preserves source order and duplicates. It deliberately does not
select an anchor or claim that a field can be inserted into Writer.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from emwat_linux.image_field_anchor_audit import (
    WriterAnchorCandidate,
    audit_image_field_anchor_candidates,
)
from emwat_linux.native_image_field_route_audit import (
    audit_native_add_images_routes,
)
from emwat_linux.word_fields import DecodedWordField
from emwat_linux.writer_inspector import WriterDocumentCatalog


@dataclass(frozen=True)
class ImageWriterCorrelation:
    field_order: int
    field_id: str
    native_route: str
    native_add_images_gate_matches: bool
    decoded_byte_count: int | None
    external_parameter_present: bool
    writer_anchor_candidates: tuple[WriterAnchorCandidate, ...]
    insertion_status: str = "not_proven"

    @property
    def has_writer_anchor_candidate(self) -> bool:
        return bool(self.writer_anchor_candidates)


def correlate_image_routes_with_writer_candidates(
    fields: Iterable[DecodedWordField],
    writer_catalog: WriterDocumentCatalog,
) -> tuple[ImageWriterCorrelation, ...]:
    """Join route and structural-candidate audits without interpreting matches.

    All fields remain in source order. Only image fields receive Writer
    candidate rows; non-image fields remain visible with an empty candidate
    tuple. Duplicate IDs are not collapsed. Payload bytes and values are never
    copied into the result.
    """
    if isinstance(fields, (str, bytes)):
        raise TypeError("fields_must_be_iterable")
    if not isinstance(writer_catalog, WriterDocumentCatalog):
        raise TypeError("writer_catalog_must_be_writer_document_catalog")
    try:
        items = tuple(fields)
    except TypeError as exc:
        raise TypeError("fields_must_be_iterable") from exc

    routes = audit_native_add_images_routes(items)
    anchor_audits = audit_image_field_anchor_candidates(items, writer_catalog)
    anchors_by_order: dict[int, tuple[WriterAnchorCandidate, ...]] = {}
    anchor_index = 0
    for field_order, field in enumerate(items):
        if not field.is_image:
            continue
        anchor_audits_row = anchor_audits[anchor_index]
        anchor_index += 1
        anchors_by_order[field_order] = anchor_audits_row.candidates

    return tuple(
        ImageWriterCorrelation(
            field_order=route.field_order,
            field_id=route.field_id,
            native_route=route.route,
            native_add_images_gate_matches=route.native_add_images_gate_matches,
            decoded_byte_count=route.decoded_byte_count,
            external_parameter_present=route.external_parameter_present,
            writer_anchor_candidates=anchors_by_order.get(route.field_order, ()),
        )
        for route in routes
    )


__all__ = [
    "ImageWriterCorrelation",
    "correlate_image_routes_with_writer_candidates",
]
