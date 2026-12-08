"""Evidence-backed transforms for three native EMWAT Word fields.

The native viewer gate is derived from the post-filter Word custom-property
dictionary keys. This module mirrors that pure gate but is not wired into the
LibreOffice document path until matching runtime keys and Writer targets are
verified.
"""
from __future__ import annotations

from collections.abc import Iterable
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


def should_enable_native_special_field_transform(property_keys: Iterable[str]) -> bool:
    """Mirror GetDocFieldName's +0xF0 gate from post-filter dictionary keys.

    Native code enables the flag when any remaining TDocumentCProperty key
    compares equal to "RtlDate" via System.SysUtils.CompareText. The caller
    must supply the keys after both FillPrintOptionForm and FillPrintDocFields
    have completed their removal passes. This helper does not infer that set
    from wordConfig or from LibreOffice properties.
    """
    if isinstance(property_keys, (str, bytes)):
        raise TypeError("property_keys_must_be_iterable")
    try:
        keys = tuple(property_keys)
    except TypeError as exc:
        raise TypeError("property_keys_must_be_iterable") from exc
    has_rtl_date = False
    for key in keys:
        if not isinstance(key, str):
            raise TypeError("property_key_must_be_text")
        if key.casefold() == "rtldate":
            has_rtl_date = True
    return has_rtl_date


def apply_native_special_field_transform(
    field_id: str,
    value: str,
    *,
    native_compatibility_enabled: bool,
) -> str:
    """Apply the recovered transform only to its three native special fields.

    The explicit flag must be derived from a verified post-filter key set with
    should_enable_native_special_field_transform(); production wiring remains
    intentionally disabled pending a matching request/template fixture.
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
    "should_enable_native_special_field_transform",
    "apply_native_special_field_transform",
]
