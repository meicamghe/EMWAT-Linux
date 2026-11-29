"""Metadata-only audit of wordConfig references to method parameters.

A field's paramId is treated as an exact parameter-name reference for this
audit only. Values are never decoded, copied into the result, or transformed.
Raw transformation attributes are retained verbatim so later native evidence
can establish their semantics without normalizing spelling or guessing order.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from emwat_linux.word_fields import DecodedWordField


@dataclass(frozen=True)
class ExternalParameterReferenceAudit:
    field_order: int
    field_id: str
    parameter_name: str
    parameter_present: bool
    parameter_empty: bool | None
    parameter_character_length: int | None
    declared_mimetype: str | None
    declared_encoding: str | None
    separator: str | None
    concater: str | None
    concator: str | None


def audit_external_parameter_references(
    fields: Sequence[DecodedWordField],
    method_params: Mapping[str, str],
) -> tuple[ExternalParameterReferenceAudit, ...]:
    """Report paramId resolution and raw transformation metadata only.

    Parameter names are matched case-sensitively. Missing parameters have
    None for empty/length; a present empty parameter is distinct from missing.
    Attribute names and values (including the distinct spellings concater and
    concator) are preserved exactly as present in the captured XML.
    """
    results: list[ExternalParameterReferenceAudit] = []
    for field_order, field in enumerate(fields):
        parameter_name = field.external_parameter
        if not parameter_name:
            continue
        present = parameter_name in method_params
        value = method_params[parameter_name] if present else None
        attrs = field.attributes
        results.append(ExternalParameterReferenceAudit(
            field_order=field_order,
            field_id=field.field_id,
            parameter_name=parameter_name,
            parameter_present=present,
            parameter_empty=(value == "") if present else None,
            parameter_character_length=len(value) if present else None,
            declared_mimetype=field.mimetype,
            declared_encoding=field.encoding,
            separator=attrs.get("separator"),
            concater=attrs.get("concater"),
            concator=attrs.get("concator"),
        ))
    return tuple(results)


__all__ = [
    "ExternalParameterReferenceAudit",
    "audit_external_parameter_references",
]
