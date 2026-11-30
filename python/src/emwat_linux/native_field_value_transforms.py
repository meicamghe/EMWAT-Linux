"""Small, evidence-backed Word field value transforms.

The native Word viewer applies FindWindowExtd to three named fields only when
an internal viewer flag is enabled. GetDocFieldName derives that flag by
scanning the runtime TDocumentCProperty dictionary: it is enabled when any key
differs from RtlDate. The pure helper mirrors that gate, but production wiring
remains disabled until the Linux request path has the corresponding verified
runtime property keys.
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
    """Reverse delimited components and their separators, preserving spelling.

    For example, 1405/09/30 becomes 30/09/1405. Mixed delimiters are reversed
    with their component boundaries (A/B-C becomes C-B/A). Repeated and
    leading/trailing delimiters are retained rather than normalized.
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
    """Apply the recovered transform only to its three native special fields.

    The explicit flag mirrors the native viewer+0xF0 gate. Derive it from
    verified runtime custom-property keys with
    should_enable_native_special_field_transform(); do not infer it from a
    guessed wordConfig Boolean.
    """
    if not isinstance(field_id, str) or not field_id:
        raise ValueError("field_id_required")
    if not isinstance(value, str):
        raise TypeError("field_value_must_be_text")
    if not native_compatibility_enabled or field_id not in _NATIVE_REVERSED_COMPONENT_FIELDS:
        return value
    return reverse_slash_hyphen_components(value)


def should_enable_native_special_field_transform(property_keys: Iterable[str]) -> bool:
    """Mirror GetDocFieldName's viewer+0xF0 gate from dictionary keys.

    GetDocFieldName runs FillPrintOptionForm's dictionary key-removal pass
    before enumerating the runtime TDocumentCProperty dictionary. The exact
    business association of every removed key is not established, so callers
    must provide the post-filter key set and must not assume the removal pass
    is equivalent to tokenizedReceivers parsing. The flag is enabled if any
    remaining key compares unequal to "RtlDate" through
    System.SysUtils.CompareText. Empty dictionaries and RtlDate-only
    dictionaries (case-insensitively) leave the flag disabled.
    """
    if isinstance(property_keys, (str, bytes)):
        raise TypeError("property_keys_must_be_iterable")
    try:
        keys = tuple(property_keys)
    except TypeError as exc:
        raise TypeError("property_keys_must_be_iterable") from exc
    for key in keys:
        if not isinstance(key, str):
            raise TypeError("property_key_must_be_text")
        if key.casefold() != "rtldate":
            return True
    return False


__all__ = [
    "reverse_slash_hyphen_components",
    "apply_native_special_field_transform",
    "should_enable_native_special_field_transform",
]
