"""Read-only audit of EMWAT field IDs against Writer custom-property names.

An exact spelling match is only a candidate. This module does not infer
semantic equivalence, rely on UNO enumeration order, read property values,
or mutate the document.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from emwat_linux.word_config import WordDocumentConfig
from emwat_linux.writer_inspector import WriterDocumentCatalog


@dataclass(frozen=True)
class WordFieldPropertyCandidate:
    field_id: str
    candidate_property_name: str | None
    status: str


@dataclass(frozen=True)
class WriterFieldAlignmentAudit:
    fields: tuple[WordFieldPropertyCandidate, ...]
    unmatched_property_names: tuple[str, ...]


def audit_word_field_property_alignment(
    config: WordDocumentConfig,
    catalog: WriterDocumentCatalog,
) -> WriterFieldAlignmentAudit:
    """Report exact-name candidates without claiming they are valid mappings.

    Duplicate EMWAT field IDs are marked ambiguous even if the ID exactly
    matches a Writer property. Property names are compared as exact strings;
    no case folding, positional matching, or alias guessing is performed.
    """
    field_ids = tuple(field.field_id for field in config.fields)
    counts = Counter(field_ids)
    property_names = set(catalog.custom_document_properties)

    results: list[WordFieldPropertyCandidate] = []
    matched_candidates: set[str] = set()
    for field_id in field_ids:
        if counts[field_id] > 1:
            results.append(
                WordFieldPropertyCandidate(
                    field_id=field_id,
                    candidate_property_name=None,
                    status="duplicate_field_id",
                )
            )
        elif field_id in property_names:
            results.append(
                WordFieldPropertyCandidate(
                    field_id=field_id,
                    candidate_property_name=field_id,
                    status="exact_name_candidate",
                )
            )
            matched_candidates.add(field_id)
        else:
            results.append(
                WordFieldPropertyCandidate(
                    field_id=field_id,
                    candidate_property_name=None,
                    status="unmatched",
                )
            )

    return WriterFieldAlignmentAudit(
        fields=tuple(results),
        unmatched_property_names=tuple(
            sorted(property_names - matched_candidates)
        ),
    )


__all__ = [
    "WriterFieldAlignmentAudit",
    "WordFieldPropertyCandidate",
    "audit_word_field_property_alignment",
]
