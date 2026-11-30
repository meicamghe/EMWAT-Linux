"""Focused, privacy-safe projection of EMWAT Writer field direction metadata.

The source audit records paragraph and run formatting without reading text.
This projection selects known EMWAT field runs and carries their containing
paragraph formatting so recipient/CC direction can be inspected without
serializing document strings or field presentation.
"""
from __future__ import annotations

from dataclasses import dataclass

from emwat_linux.writer_direction_audit import WriterTextDirectionAudit


@dataclass(frozen=True)
class EmwatFieldDirectionSummary:
    field_name: str
    location: str
    paragraph_properties: tuple[tuple[str, str], ...]
    run_properties: tuple[tuple[str, str], ...]
    field_services: tuple[str, ...]


def summarize_emwat_field_directions(
    audit: WriterTextDirectionAudit,
) -> tuple[EmwatFieldDirectionSummary, ...]:
    """Return one row per recognized EMWAT field run, preserving audit order."""
    rows = []
    for paragraph in audit.paragraphs:
        for run in paragraph.runs:
            if run.field_name is None:
                continue
            rows.append(EmwatFieldDirectionSummary(
                field_name=run.field_name,
                location=paragraph.location,
                paragraph_properties=paragraph.properties,
                run_properties=run.properties,
                field_services=run.field_services,
            ))
    return tuple(rows)


__all__ = ["EmwatFieldDirectionSummary", "summarize_emwat_field_directions"]
