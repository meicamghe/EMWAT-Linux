"""Metadata-only audit of wordConfig references to method parameters.

A field's paramId is treated as an exact parameter-name reference for this
audit only. Values are never decoded, copied into the result, or transformed;
this does not establish the native concatenation or image-placement rules.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from emwat_linux.word_fields import DecodedWordField


@dataclass(frozen=True)
class ExternalParameterReferenceAudit:
    field_id: str
    parameter_name: str
    parameter_present: bool
    parameter_empty: bool | None
    parameter_character_length: int | None


def audit_external_parameter_references(
    fields: tuple[DecodedWordField, ...] | list[DecodedWordField],
    method_params: Mapping[str, str],
) -> tuple[ExternalParameterReferenceAudit, ...]:
    """Report exact paramId presence without exposing or decoding values.

    Parameter names are matched case-sensitively, matching the parser's
    dictionary semantics. A missing parameter has None for empty/length;
    a present empty parameter is distinct from a missing parameter.
    """
    results: list[ExternalParameterReferenceAudit] = []
    for field in fields:
        parameter_name = field.external_parameter
        if not parameter_name:
            continue
        if parameter_name not in method_params:
            results.append(ExternalParameterReferenceAudit(
                field_id=field.field_id,
                parameter_name=parameter_name,
                parameter_present=False,
                parameter_empty=None,
                parameter_character_length=None,
            ))
            continue
        value = method_params[parameter_name]
        results.append(ExternalParameterReferenceAudit(
            field_id=field.field_id,
            parameter_name=parameter_name,
            parameter_present=True,
            parameter_empty=(value == ""),
            parameter_character_length=len(value),
        ))
    return tuple(results)


__all__ = [
    "ExternalParameterReferenceAudit",
    "audit_external_parameter_references",
]
