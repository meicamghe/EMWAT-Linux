"""Evidence-bounded routing audit for the native AddImagesToDoc MIME gate.

This is not a general image detector. It mirrors only the recovered exact,
case-insensitive image/* comparison used by AddImagesToDoc. Other native
image paths (including EmbedTextToImage) are deliberately outside its scope.
No payload is decoded, exposed, written, or inserted.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from emwat_linux.word_fields import DecodedWordField


_NATIVE_IMAGE_SENTINEL = "image/*"


@dataclass(frozen=True)
class NativeImageFieldRoute:
    field_order: int
    field_id: str
    native_add_images_gate_matches: bool
    route: str
    decoded_byte_count: int | None
    external_parameter_present: bool


def audit_native_add_images_routes(
    fields: Iterable[DecodedWordField],
) -> tuple[NativeImageFieldRoute, ...]:
    """Classify fields at the exact AddImagesToDoc MIME comparison boundary.

    Routes:
    - outside_native_add_images_gate: MIME is not exact image/*.
    - external_parameter_unresolved: the gate matches, but the bytes are
      supplied by a separate request parameter and assembly is not proven.
    - inline_binary_candidate: the gate matches and decoded bytes exist;
      this is only an insertion candidate, not an instruction to insert.
    - inline_text_unresolved: the gate matches but the value remains text.

    Presence is distinct from content: paramId="" is still a declared,
    present external parameter and must not be reclassified as inline data.
    """
    if isinstance(fields, (str, bytes)):
        raise TypeError("fields_must_be_iterable")
    try:
        items = tuple(fields)
    except TypeError as exc:
        raise TypeError("fields_must_be_iterable") from exc

    results: list[NativeImageFieldRoute] = []
    for index, field in enumerate(items):
        if not isinstance(field, DecodedWordField):
            raise TypeError("field_must_be_decoded_word_field")
        matches = bool(
            field.mimetype
            and field.mimetype.casefold() == _NATIVE_IMAGE_SENTINEL
        )
        external = field.external_parameter is not None
        if not matches:
            route = "outside_native_add_images_gate"
            byte_count = None
        elif external:
            route = "external_parameter_unresolved"
            byte_count = None
        elif isinstance(field.value, bytes):
            route = "inline_binary_candidate"
            byte_count = len(field.value)
        elif isinstance(field.value, str):
            route = "inline_text_unresolved"
            byte_count = None
        else:
            raise TypeError("decoded_field_value_must_be_text_or_bytes")

        results.append(NativeImageFieldRoute(
            field_order=index,
            field_id=field.field_id,
            native_add_images_gate_matches=matches,
            route=route,
            decoded_byte_count=byte_count,
            external_parameter_present=external,
        ))
    return tuple(results)


__all__ = ["NativeImageFieldRoute", "audit_native_add_images_routes"]
