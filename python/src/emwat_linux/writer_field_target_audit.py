"""Evidence-bounded alignment audit for EMWAT XML fields and Writer structures.

All matches are exact, case-sensitive name intersections. They are candidates
for template investigation, not proof that Word and Writer use equivalent
field semantics. This module never reads document text or property values and
never mutates a Writer document.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from emwat_linux.word_fields import parse_word_field_identifier
from emwat_linux.writer_inspector import WriterDocumentCatalog


@dataclass(frozen=True)
class WriterFieldTargetCandidates:
    """Exact-name candidates for one raw EMWAT field identifier."""

    field_id: str
    twin_members: tuple[str, ...]
    custom_properties: tuple[str, ...]
    docinfo_custom_fields: tuple[str, ...]
    bookmarks: tuple[str, ...]
    named_ranges: tuple[str, ...]
    text_sections: tuple[str, ...]
    text_tables: tuple[str, ...]
    text_frames: tuple[str, ...]
    graphic_objects: tuple[str, ...]
    document_indexes: tuple[str, ...]

    @property
    def has_candidate(self) -> bool:
        return any((
            self.custom_properties, self.docinfo_custom_fields, self.bookmarks,
            self.named_ranges, self.text_sections, self.text_tables,
            self.text_frames, self.graphic_objects, self.document_indexes,
        ))


@dataclass(frozen=True)
class WriterFieldTargetAudit:
    """Read-only alignment report retaining source field order and duplicates."""

    fields: tuple[WriterFieldTargetCandidates, ...]
    duplicate_field_ids: tuple[str, ...]
    unmatched_field_ids: tuple[str, ...]
    match_policy: str = "exact_case_sensitive_name_candidate_only"


def _ordered_intersections(names: tuple[str, ...], candidates: set[str]) -> tuple[str, ...]:
    return tuple(name for name in names if name in candidates)


def audit_word_fields_against_writer(
    field_ids: tuple[str, ...] | list[str],
    writer: WriterDocumentCatalog,
) -> WriterFieldTargetAudit:
    """Compare raw IDs and twin members against all inventoried Writer targets.

    For a twin ID, the raw combined ID and each non-empty member are checked.
    Results remain separated by Writer structure type; no priority or target
    selection is inferred. Duplicate source IDs remain separate report rows.
    """
    if any(not isinstance(field_id, str) or not field_id for field_id in field_ids):
        raise ValueError("field_ids_must_be_nonempty_text")

    custom_properties = set(writer.custom_document_properties_in_info_order)
    docinfo_names = tuple(
        item.custom_property_name
        for item in writer.text_fields
        if item.custom_property_name is not None
    )
    target_groups = (
        ("custom_properties", writer.custom_document_properties_in_info_order),
        ("docinfo_custom_fields", docinfo_names),
        ("bookmarks", writer.bookmarks),
        ("named_ranges", writer.named_ranges),
        ("text_sections", writer.text_sections),
        ("text_tables", writer.text_tables),
        ("text_frames", writer.text_frames),
        ("graphic_objects", writer.graphic_objects),
        ("document_indexes", writer.document_indexes),
    )
    counters = Counter(field_ids)
    duplicates = tuple(field_id for field_id in dict.fromkeys(field_ids) if counters[field_id] > 1)
    rows: list[WriterFieldTargetCandidates] = []

    for field_id in field_ids:
        identifier = parse_word_field_identifier(field_id)
        members = (
            (identifier.first, identifier.second)
            if identifier.is_twin
            else (identifier.first,)
        )
        names_to_check = tuple(dict.fromkeys((field_id, *members)))
        matches = {
            group_name: _ordered_intersections(
                group_names, set(names_to_check)
            )
            for group_name, group_names in target_groups
        }
        rows.append(WriterFieldTargetCandidates(
            field_id=field_id,
            twin_members=tuple(member for member in members if member is not None),
            **matches,
        ))

    unmatched = tuple(row.field_id for row in rows if not row.has_candidate)
    return WriterFieldTargetAudit(
        fields=tuple(rows),
        duplicate_field_ids=duplicates,
        unmatched_field_ids=unmatched,
    )


__all__ = [
    "WriterFieldTargetAudit",
    "WriterFieldTargetCandidates",
    "audit_word_fields_against_writer",
]
