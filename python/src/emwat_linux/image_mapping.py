"""Read-only candidate matching for WordConfig image fields to Writer graphics.

Candidates use exact names, exact end-member anchor markers, or a unique
graphic position inside an exact Writer twin-field range. Candidates are
never applied automatically; duplicate IDs and multi-target matches stay
ambiguous until a fixture-backed registry resolves them.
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
    occurrence_index: int | None = None
    twin_start_field_index: int | None = None
    twin_end_field_index: int | None = None
    writer_text_frame_name: str | None = None


@dataclass(frozen=True)
class ImageTwinFieldPresence:
    field_index: int
    field_id: str
    start_field_id: str
    end_field_id: str
    start_present: bool
    end_present: bool
    pair_present: bool
    start_field_indices: tuple[int, ...] = ()
    end_field_indices: tuple[int, ...] = ()
    ordered_pair: tuple[int, int] | None = None
    candidate_pairs: tuple[tuple[int, int], ...] = ()
    unmatched_start_field_indices: tuple[int, ...] = ()
    unmatched_end_field_indices: tuple[int, ...] = ()
    range_status: str = "unresolved"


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


def _text_frame_sign_end_candidate(
    catalog: WriterDocumentCatalog, member: str
) -> tuple[tuple[str, str, str] | None, bool]:
    """Match a graphic whose XText anchor equals a named field's end.

    The native Word path inserts an InlineShape into a Range selected by
    the native document/field lookup; the exact numeric Range bounds are still
    being traced. Writer exposes a strong field association when the graphic
    anchor start and the named TextField portion end compare equal in the same
    XText story. This uses structural range identity without reading field
    values.
    If that exact boundary is unavailable, the weaker same-frame candidate
    remains review-only. Even with one exact match, an additional graphic in
    the frame that has no explicit field-end association makes the mapping
    ambiguous; this prevents partial replacement of multi-segment signatures.
    """
    marker_kind = _anchor_marker_kind(member)
    if marker_kind is None:
        return None, False
    matching_frames: list[tuple[object, object]] = []
    ambiguous = False
    for frame in catalog.text_frame_details:
        matching_fields = tuple(
            field
            for field in frame.contained_text_fields
            if field.custom_property_name is not None
            and field.custom_property_name.casefold() == member.casefold()
        )
        if len(matching_fields) > 1:
            ambiguous = True
        elif matching_fields:
            matching_frames.append((frame, matching_fields[0]))
    if len(matching_frames) > 1:
        ambiguous = True
    if ambiguous:
        return None, True
    if not matching_frames:
        return None, False

    frame, field = matching_frames[0]
    if not frame.name or not field.custom_property_name:
        return None, True
    exact_graphics = tuple(
        graphic
        for graphic in frame.contained_graphic_objects
        if any(
            name.casefold() == field.custom_property_name.casefold()
            for name in graphic.coincident_field_names
        )
    )
    if len(exact_graphics) > 1:
        return None, True
    if len(exact_graphics) == 1:
        # Do not silently leave additional unassociated graphics behind: they
        # may be further native signData segments for this same field.
        if any(
            not graphic.coincident_field_names
            for graphic in frame.contained_graphic_objects
        ):
            return None, True
        graphic_name = exact_graphics[0].name
        if not graphic_name:
            return None, True
        return (
            frame.name,
            graphic_name,
            "text_frame_field_end_anchor",
        ), False

    if any(
        graphic.coincident_field_names
        for graphic in frame.contained_graphic_objects
    ):
        return None, False
    if len(frame.contained_graphic_objects) > 1:
        return None, True
    if not frame.contained_graphic_objects:
        return None, False
    graphic_name = frame.contained_graphic_objects[0].name
    if not graphic_name:
        return None, True
    return (
        frame.name,
        graphic_name,
        "text_frame_co_residence_review",
    ), False


def _field_anchor_end_offset(field) -> int | None:
    """Return the end of a Writer field's anchor range when available.

    The end offset is a candidate boundary only when Writer reports both
    the field start and its result length. A separate native-import fixture
    must establish how a cached INCLUDEPICTURE graphic relates to this range.
    """
    start = field.anchor_start_offset
    if start is None:
        return None
    length = field.anchor_text_length_chars
    # Without the result length, the field's end is unknown. Treat it as
    # unresolved instead of silently assuming a zero-length result.
    return None if length is None else start + length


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
    writer_text_field_indices: dict[str, list[int]] = {}
    writer_text_fields_by_index = {
        text_field.enumeration_index: text_field for text_field in catalog.text_fields
    }
    for text_field in catalog.text_fields:
        if (
            text_field.custom_property_name is not None
            and text_field.enumeration_index is not None
        ):
            writer_text_field_indices.setdefault(
                text_field.custom_property_name.casefold(), []
            ).append(text_field.enumeration_index)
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
        candidate_pairs: tuple[tuple[int, int], ...] = ()
        members = tuple(dict.fromkeys(
            member for member in (identifier.first, identifier.second) if member
        ))
        # Native FillImgFldsForPrint selects sign-end Word fields using
        # ^sign.*end[0-2]?[0-9]?$; retain that field-aware selection as
        # metadata, without guessing which image payload belongs to it.
        is_native_sign_end = any(
            re.fullmatch(r"sign.*end[0-2]?[0-9]?", member, re.IGNORECASE)
            for member in members
        )
        if is_native_sign_end:
            native_sign_end_indices.append(field_index)
        # Native FillImgFldsForPrint selects the sign-end Word field, not the
        # start marker. For signature twin pairs, only the end member is a
        # valid graphic-name/anchor candidate; start remains a range boundary.
        mapping_members = (
            (identifier.second,)
            if is_native_sign_end and identifier.second
            else members
        )
        if identifier.first and identifier.second:
            start_present = identifier.first.casefold() in writer_docinfo_field_names
            end_present = identifier.second.casefold() in writer_docinfo_field_names
            start_indices = tuple(sorted(set(
                writer_text_field_indices.get(identifier.first.casefold(), ())
            )))
            end_indices = tuple(sorted(set(
                writer_text_field_indices.get(identifier.second.casefold(), ())
            )))
            candidate_pairs_list: list[tuple[int, int]] = []
            unmatched_starts: list[int] = []
            unmatched_ends: list[int] = []
            start_positions = {
                index: writer_text_fields_by_index[index].anchor_start_offset
                for index in start_indices
                if index in writer_text_fields_by_index
            }
            end_positions = {
                index: writer_text_fields_by_index[index].anchor_start_offset
                for index in end_indices
                if index in writer_text_fields_by_index
            }
            offsets_available = (
                len(start_positions) == len(start_indices)
                and len(end_positions) == len(end_indices)
                and all(value is not None for value in start_positions.values())
                and all(value is not None for value in end_positions.values())
            )
            # Never use UNO enumeration indices to break equal-offset ties.
            # If any two marker fields share a document offset, their relative
            # order is not established by the available anchor evidence.
            all_marker_offsets = (
                [int(value) for value in start_positions.values()]
                + [int(value) for value in end_positions.values()]
            ) if offsets_available else []
            offsets_ambiguous = (
                offsets_available
                and len(set(all_marker_offsets)) != len(all_marker_offsets)
            )
            ranges_overlap = False
            if offsets_available and not offsets_ambiguous:
                ordered_starts = sorted(
                    (int(offset), index) for index, offset in start_positions.items()
                )
                ordered_ends = sorted(
                    (int(offset), index) for index, offset in end_positions.items()
                )
                end_cursor = 0
                for start_offset, start_index in ordered_starts:
                    while (
                        end_cursor < len(ordered_ends)
                        and ordered_ends[end_cursor][0] <= start_offset
                    ):
                        unmatched_ends.append(ordered_ends[end_cursor][1])
                        end_cursor += 1
                    if end_cursor < len(ordered_ends):
                        candidate_pairs_list.append(
                            (start_index, ordered_ends[end_cursor][1])
                        )
                        end_cursor += 1
                    else:
                        unmatched_starts.append(start_index)
                unmatched_ends.extend(
                    index for _offset, index in ordered_ends[end_cursor:]
                )
                # A sequential pairing that yields intersecting ranges could
                # also represent nested markers. Anchor positions alone do
                # not prove the intended pairing, so fail closed.
                ranges_overlap = any(
                    start_positions[next_start] <= end_positions[current_end]
                    for (_start, current_end), (next_start, _next_end)
                    in zip(candidate_pairs_list, candidate_pairs_list[1:])
                )
                if ranges_overlap:
                    candidate_pairs_list.clear()
                    unmatched_starts = list(start_indices)
                    unmatched_ends = list(end_indices)
            candidate_pairs = tuple(candidate_pairs_list)
            ordered_pair = candidate_pairs[0] if len(candidate_pairs) == 1 else None
            if not start_indices and not end_indices:
                range_status = "missing_both"
            elif not start_indices:
                range_status = "missing_start"
            elif not end_indices:
                range_status = "missing_end"
            elif not offsets_available:
                range_status = "offsets_unavailable"
            elif offsets_ambiguous:
                range_status = "offsets_ambiguous"
            elif ranges_overlap:
                range_status = "overlapping_ranges"
            elif candidate_pairs and (unmatched_starts or unmatched_ends):
                range_status = "partial_candidates"
            elif len(candidate_pairs) == 1:
                range_status = "ordered_candidate"
            elif len(candidate_pairs) > 1:
                range_status = "multiple_ordered_candidates"
            else:
                range_status = "reversed"
            twin_presence.append(ImageTwinFieldPresence(
                field_index=field_index,
                field_id=field.field_id,
                start_field_id=identifier.first,
                end_field_id=identifier.second,
                start_present=start_present,
                end_present=end_present,
                pair_present=start_present and end_present,
                start_field_indices=start_indices,
                end_field_indices=end_indices,
                ordered_pair=ordered_pair,
                candidate_pairs=candidate_pairs,
                unmatched_start_field_indices=tuple(unmatched_starts),
                unmatched_end_field_indices=tuple(unmatched_ends),
                range_status=range_status,
            ))
        matches: list[ImageStructureCandidate] = []
        field_ambiguous = bool(
            identifier.first
            and identifier.second
            and (
                offsets_ambiguous
                or ranges_overlap
                or bool(unmatched_starts or unmatched_ends)
            )
        )
        for member in mapping_members:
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
        if (
            not matches
            and not field_ambiguous
            and is_native_sign_end
            and identifier.second
            and candidate_pairs
        ):
            range_candidates: list[ImageStructureCandidate] = []
            unresolved_occurrences = False
            for occurrence_index, (start_index, end_index) in enumerate(candidate_pairs):
                start_field = writer_text_fields_by_index.get(start_index)
                end_field = writer_text_fields_by_index.get(end_index)
                start_offset = (
                    start_field.anchor_start_offset if start_field is not None else None
                )
                # INCLUDEPICTURE's cached graphic is anchored after the
                # nested DOCPROPERTY result. Use the end of the end-field
                # anchor range, not the beginning of that field's text.
                end_offset = (
                    _field_anchor_end_offset(end_field)
                    if end_field is not None else None
                )
                if (
                    start_offset is None
                    or end_offset is None
                    or start_offset >= end_offset
                ):
                    unresolved_occurrences = True
                    continue
                range_graphics = tuple(
                    detail
                    for detail in graphic_details.values()
                    if detail.anchor_start_offset is not None
                    and start_offset < detail.anchor_start_offset <= end_offset
                )
                if len(range_graphics) > 1:
                    field_ambiguous = True
                    break
                if not range_graphics:
                    unresolved_occurrences = True
                    continue
                detail = range_graphics[0]
                match_kind = (
                    "twin_end_anchor_offset"
                    if detail.anchor_start_offset == end_offset
                    else "twin_range_anchor"
                )
                range_candidates.append(ImageStructureCandidate(
                    field_index,
                    field.field_id,
                    identifier.second,
                    detail.name,
                    match_kind,
                    occurrence_index,
                    start_index,
                    end_index,
                ))
            if not field_ambiguous:
                if (
                    range_candidates
                    and not unresolved_occurrences
                    and len(range_candidates) == len(candidate_pairs)
                ):
                    matches.extend(range_candidates)
                elif range_candidates:
                    field_ambiguous = True

        if (
            not matches
            and not field_ambiguous
            and len(candidate_pairs) <= 1
        ):
            anchor_matches: list[ImageStructureCandidate] = []
            for member in mapping_members:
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

        if (
            not matches
            and not field_ambiguous
            and len(candidate_pairs) <= 1
        ):
            frame_candidates: list[tuple[str, str, str, str]] = []
            frame_ambiguous = False
            for member in mapping_members:
                pair, is_ambiguous = _text_frame_sign_end_candidate(
                    catalog, member
                )
                frame_ambiguous = frame_ambiguous or is_ambiguous
                if pair is not None:
                    frame_name, graphic_name, match_kind = pair
                    frame_candidates.append(
                        (member, frame_name, graphic_name, match_kind)
                    )
            if frame_ambiguous or len(frame_candidates) > 1:
                field_ambiguous = True
            elif len(frame_candidates) == 1:
                member, frame_name, graphic_name, match_kind = frame_candidates[0]
                matches.append(ImageStructureCandidate(
                    field_index,
                    field.field_id,
                    member,
                    graphic_name,
                    match_kind,
                    writer_text_frame_name=frame_name,
                ))

        if field_ambiguous:
            ambiguous.append(field_index)
        elif matches:
            if len(matches) == 1 or all(
                match.occurrence_index is not None for match in matches
            ):
                candidates.extend(matches)
            else:
                ambiguous.append(field_index)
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
