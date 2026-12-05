"""Evidence-backed transforms for three native EMWAT Word fields.

The recovered Word viewer applies FindWindowExtd only when an internal
viewer flag is enabled. The flag's request/configuration source is not mapped,
so callers must opt in explicitly; this module never enables it implicitly.
"""
from __future__ import annotations

from typing import Final


_NATIVE_REVERSED_COMPONENT_FIELDS: Final[frozenset[str]] = frozenset({
    "LetterRegistrationDate",
    "LetterRegistrationNo",
    "ProduceDate",
})


def reverse_slash_hyphen_components(value: str) -> str:
    """Reverse components separated by '/' or '-', preserving delimiters.

    Examples: 1405/09/30 -> 30/09/1405, 2026-11-30 -> 30-11-2026,
    and A/B-C -> C-B/A. Empty components and repeated delimiters are kept.
    """
    if not isinstance(value, str):
        raise TypeError("field_value_must_be_text")
    tokens: list[str] = []
    separators: list[str] = []
    token: list[str] = []
    for char in value:
        if char in "/-":
            tokens.append("".join(token))
            token.clear()
            separators.append(char)
        else:
            token.append(char)
    tokens.append("".join(token))
    if len(tokens) <= 1:
        return value

    reversed_tokens = list(reversed(tokens))
    reversed_separators = list(reversed(separators))
    output = [reversed_tokens[0]]
    for separator, next_token in zip(reversed_separators, reversed_tokens[1:]):
        output.extend((separator, next_token))
    return "".join(output)


def apply_native_special_field_transform(
    field_id: str,
    value: str,
    *,
    native_compatibility_enabled: bool,
) -> str:
    """Mirror the native flag gate for the exact three special field IDs.

    This is deliberately not wired into document-open or field population:
    native_compatibility_enabled must not be inferred until the source of the
    viewer flag has been traced from a real request/configuration fixture.
    """
    if not isinstance(field_id, str) or not field_id:
        raise ValueError("field_id_required")
    if not isinstance(value, str):
        raise TypeError("field_value_must_be_text")
    if not native_compatibility_enabled or field_id not in _NATIVE_REVERSED_COMPONENT_FIELDS:
        return value
    return reverse_slash_hyphen_components(value)


__all__ = [
    "reverse_slash_hyphen_components",
    "apply_native_special_field_transform",
]
