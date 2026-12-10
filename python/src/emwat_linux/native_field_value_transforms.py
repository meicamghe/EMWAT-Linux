"""Evidence-backed transforms for three native EMWAT Word fields.

The native viewer gate is derived from the runtime TDocumentCProperty
dictionary at TWordViwer+0x64. GetDocFieldName checks its keys after
FillPrintOptionForm and FillPrintDocFields populate it. This is not the
LibreOffice custom-property list or a direct copy of wordConfig field IDs.
The Linux adapter uses a conservative positive gate: it enables this transform
only when RtlDate is present among existing Writer custom-property names.
FillPrintOptionForm adds Word CustomDocumentProperties keys to the native
dictionary before the gate check. Absence is treated as gate-off until other
field-key sources are proven.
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
    """Mirror GetDocFieldName's +0xF0 gate from the populated +0x64 dictionary.

    GetDocFieldName calls FillPrintOptionForm and FillPrintDocFields, sets
    +0xF0 false, then enumerates the current TDocumentCProperty keys at
    TWordViwer+0x64. It sets +0xF0 true if any key compares equal to "RtlDate"
    via System.SysUtils.CompareText. This happens before the later
    ShowRecAndCcOptionForm and CostumizeRecAndCC calls. The caller must supply
    that exact runtime key set; this helper does not infer it from wordConfig
    or from LibreOffice properties.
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

    The explicit flag is derived conservatively from existing Writer custom
    property names. Production wiring is limited to exact, unique custom-property
    candidates in word_config_apply.py; ambiguous and direct-range fields remain
    untouched.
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
