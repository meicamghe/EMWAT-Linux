"""Read-only candidate matching for WordConfig image fields to Writer graphics.

Candidates use exact names or exact known anchor markers. Twin-field presence
is reported separately from graphic mapping. Candidates are never applied
automatically; duplicate IDs and multi-target matches stay ambiguous until a
fixture-backed registry resolves them.
"""
from __future__ import annotations

from dataclasses import dataclass
import re

from emwat_linux.word_config import WordDocumentConfig
from emwat_linux.word_fields import parse_word_field_identifier
from emwat_linux.writer_inspector import WriterDocumentCatalog


@dataclass(frozen=True)
class ImageStructureCandidate:
    field_index: int
    field_id: str
    matched_member: str
    writer_graphic_name: str
    match_kind: str


@dataclass(frozen=True)
class ImageTwinFieldPresence:
    field_index: int
    field_id: str
    start_field_id: str
    end_field_id: str
    start_present: bool
    end_present: bool
    pair_present: bool


@dataclass(frozen=True)
class ImageMappingInventory:
    image_field_count: int
    candidates: tuple[ImageStructureCandidate, ...]
    unmatched_image_field_indices: tuple[int, ...]
    ambiguous_image_field_indices: tuple[int, ...]
    twin_field_presence: tuple[ImageTwinFieldPresence, ...] = ()
    native_sign_end_field_indices: tuple[int, ...] = ()


def _anchor_marker_kind(field_name: str) -> str | None:
    compact = "".join(field_name.casefold().split())
    signer = re.fullmatch(r"signofsigner(start|end)([0-9]{1,2})", compact)
    if signer:
        return f"signer_{signer.group(1)}_{int(signer.group(2))}"
    return {
        "signofsenderstart": "sender_start",
        "signofsenderend": "sender_end",
        "signsstart": "signs_start",
        "signsend": "signs_end",
    }.get(compact)


def inspect_word_image_mapping(
    config: WordDocumentConfig,
    catalog: WriterDocumentCatalog,
) -> ImageMappingInventory:
    """Find conservative name candidates without reading or mutating image data."""
    if not isinstance(config, WordDocumentConfig):
        raise TypeError("invalid_word_document_config")
    if not isinstance(catalog, WriterDocumentCatalog):
        raise TypeError("invalid_writer_document_catalog")

    graphic_names = catalog.graphic_objects
    graphic_details = {
        item.name: item for item in catalog.graphic_object_details
    }
    # Native Word matching uses Delphi CompareText, so twin-marker
    # presence must be case-insensitive as well as graphic-name matching.
    writer_docinfo_field_names = {
        field.custom_property_name.casefold()
        for field in catalog.text_fields
        if field.custom_property_name is not None
    }
    by_folded: dict[str, list[str]] = {}
    for name in graphic_names:
        by_folded.setdefault(name.casefold(), []).append(name)

    candidates: list[ImageStructureCandidate] = []
    unmatched: list[int] = []
    ambiguous: list[int] = []
    twin_presence: list[ImageTwinFieldPresence] = []
    native_sign_end_indices: list[int] = []
    image_count = 0
    for field_index, field in enumerate(config.fields):
        if not field.attributes.get("mimetype", "").casefold().startswith("image/"):
            continue
        image_count += 1
        identifier = parse_word_field_identifier(field.field_id)
        members = tuple(dict.fromkeys(
            member for member in (identifier.first, identifier.second) if member
        ))
        # Native FillImgFldsForPrint selects sign-end Word fields using
        # ^sign.*end[0-2]?[0-9]?$; retain that field-aware selection as
        # metadata, without guessing which image payload belongs to it.
        if any(
            re.fullmatch(r"sign.*end[0-2]?[0-9]?", member, re.IGNORECASE)
            for member in members
        ):
            native_sign_end_indices.append(field_index)
        if identifier.first and identifier.second:
            start_present = identifier.first.casefold() in writer_docinfo_field_names
            end_present = identifier.second.casefold() in writer_docinfo_field_names
            twin_presence.append(ImageTwinFieldPresence(
                field_index=field_index,
                field_id=field.field_id,
                start_field_id=identifier.first,
                end_field_id=identifier.second,
                start_present=start_present,
                end_present=end_present,
                pair_present=start_present and end_present,
            ))
        matches: list[ImageStructureCandidate] = []
        field_ambiguous = False
        for member in members:
            exact = tuple(name for name in graphic_names if name == member)
            if len(exact) == 1:
                matches.append(ImageStructureCandidate(
                    field_index, field.field_id, member, exact[0], "exact"
                ))
            elif not exact:
                folded = by_folded.get(member.casefold(), ())
                if len(folded) == 1:
                    matches.append(ImageStructureCandidate(
                        field_index, field.field_id, member, folded[0], "casefold"
                    ))
                elif len(folded) > 1:
                    field_ambiguous = True
        if not matches and not field_ambiguous:
            anchor_matches: list[ImageStructureCandidate] = []
            for member in members:
                marker_kind = _anchor_marker_kind(member)
                if marker_kind is None:
                    continue
                anchored = tuple(
                    detail.name
                    for detail in graphic_details.values()
                    if detail.anchor_marker_kind == marker_kind
                )
                if len(anchored) > 1:
                    field_ambiguous = True
                elif len(anchored) == 1:
                    anchor_matches.append(ImageStructureCandidate(
                        field_index, field.field_id, member, anchored[0], "anchor_marker"
                    ))
            matches.extend(anchor_matches)

        if field_ambiguous or len(matches) > 1:
            ambiguous.append(field_index)
        elif len(matches) == 1:
            candidates.append(matches[0])
        else:
            unmatched.append(field_index)

    target_owners: dict[str, list[int]] = {}
    for candidate in candidates:
        target_owners.setdefault(candidate.writer_graphic_name, []).append(
            candidate.field_index
        )
    collisions = {
        index
        for owners in target_owners.values()
        if len(owners) > 1
        for index in owners
    }
    if collisions:
        ambiguous.extend(sorted(collisions))
        candidates = [
            candidate for candidate in candidates
            if candidate.field_index not in collisions
        ]
    ambiguous_tuple = tuple(sorted(set(ambiguous)))
    return ImageMappingInventory(
        image_field_count=image_count,
        candidates=tuple(candidates),
        unmatched_image_field_indices=tuple(unmatched),
        ambiguous_image_field_indices=ambiguous_tuple,
        twin_field_presence=tuple(twin_presence),
        native_sign_end_field_indices=tuple(native_sign_end_indices),
    )


__all__ = [
    "ImageMappingInventory",
    "ImageTwinFieldPresence",
    "ImageStructureCandidate",
    "inspect_word_image_mapping",
]
