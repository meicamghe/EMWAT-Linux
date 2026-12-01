"""Privacy-safe shape audit for decoded EMWAT field payloads.

The report distinguishes text from byte payloads and exposes only bounded
metadata. It never returns field identifiers, MIME strings, parameter names,
field values, or payload bytes. In particular, Base64 bytes remain opaque:
this audit does not guess whether they represent text or an image.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from emwat_linux.word_fields import DecodedWordField


_MEDIA_FAMILIES = frozenset({
    "application", "audio", "font", "image", "message", "model",
    "multipart", "text", "video",
})


@dataclass(frozen=True)
class FieldPayloadShape:
    index: int
    encoding_kind: str
    media_type_family: str
    decoded_value_kind: str
    decoded_byte_count: int
    decoded_character_count: int | None
    image_declared: bool
    external_parameter_present: bool


@dataclass(frozen=True)
class FieldPayloadAudit:
    rows: tuple[FieldPayloadShape, ...]


def _encoding_kind(value: str | None) -> str:
    normalized = (value or "").strip().casefold()
    if not normalized:
        return "none"
    if normalized in {"base64", "urlencoded"}:
        return normalized
    return "other"


def _media_type_family(value: str | None) -> str:
    if not value:
        return "none"
    family, separator, _subtype = value.partition("/")
    if not separator:
        return "other"
    normalized = family.strip().casefold()
    return normalized if normalized in _MEDIA_FAMILIES else "other"


def audit_field_payload_shapes(
    fields: Iterable[DecodedWordField],
) -> FieldPayloadAudit:
    """Return one metadata-only row per decoded field, preserving source order."""
    if isinstance(fields, (str, bytes)):
        raise TypeError("fields_must_be_iterable")
    try:
        items = tuple(fields)
    except TypeError as exc:
        raise TypeError("fields_must_be_iterable") from exc

    rows: list[FieldPayloadShape] = []
    for index, field in enumerate(items):
        if not isinstance(field, DecodedWordField):
            raise TypeError("field_must_be_decoded_word_field")
        if isinstance(field.value, bytes):
            byte_count = len(field.value)
            character_count = None
            value_kind = "binary"
        elif isinstance(field.value, str):
            byte_count = len(field.value.encode("utf-8", errors="replace"))
            character_count = len(field.value)
            value_kind = "text"
        else:
            raise TypeError("decoded_field_value_must_be_text_or_bytes")

        family = _media_type_family(field.mimetype)
        rows.append(FieldPayloadShape(
            index=index,
            encoding_kind=_encoding_kind(field.encoding),
            media_type_family=family,
            decoded_value_kind=value_kind,
            decoded_byte_count=byte_count,
            decoded_character_count=character_count,
            image_declared=family == "image",
            external_parameter_present=field.external_parameter is not None,
        ))
    return FieldPayloadAudit(tuple(rows))


__all__ = [
    "FieldPayloadShape",
    "FieldPayloadAudit",
    "audit_field_payload_shapes",
]
