"""Metadata-only audit of EMWAT's native signature-end exclusion rule.

The native GetDocFieldIndex routine skips resolved active-field names matching
the exact case-sensitive regular expression documented below. This audit
reports only source order and the Boolean classification; it never returns
field names, values, payloads, or inferred signature boundaries.
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from emwat_linux.word_fields import is_native_business_signature_end


@dataclass(frozen=True)
class NativeSignatureFieldAudit:
    field_order: int
    excluded_by_native_signature_end_rule: bool


def audit_native_signature_end_fields(
    active_field_names: Sequence[str],
) -> tuple[NativeSignatureFieldAudit, ...]:
    """Classify already-resolved active-field names without exposing them.

    Callers must supply the active field names resolved by the Word-field
    lookup path. XML field IDs are not assumed to be interchangeable with
    those names. The native regex is case-sensitive and matches
    ^sign.*end[0-2]?[0-9]?$
    """
    if isinstance(active_field_names, (str, bytes)):
        raise TypeError("active_field_names_must_be_a_sequence")
    results: list[NativeSignatureFieldAudit] = []
    for index, name in enumerate(active_field_names):
        if not isinstance(name, str):
            raise TypeError("active_field_name_must_be_text")
        results.append(NativeSignatureFieldAudit(
            field_order=index,
            excluded_by_native_signature_end_rule=(
                is_native_business_signature_end(name)
            ),
        ))
    return tuple(results)


__all__ = [
    "NativeSignatureFieldAudit",
    "audit_native_signature_end_fields",
]
