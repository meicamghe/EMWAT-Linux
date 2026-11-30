"""Privacy-safe shape audit for decoded recipient/CC payloads.

Only counts and boolean shape flags are returned; no recipient text is retained
or emitted. This helps distinguish malformed/expanded input values from
Writer paragraph-direction and shaping problems.
"""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from emwat_linux.word_fields import DecodedOptionalAttribute, DecodedWordField


_RECEIVER_FIELD_IDS = frozenset({
    "Receivers",
    "ReceiverDeps",
    "ccReceivers",
    "ccReceiverDeps",
})
_TOKENIZED_RECEIVERS_ID = "tokenizedReceivers"


@dataclass(frozen=True)
class ReceiverTextShape:
    field_id: str
    value_kind: str
    character_count: int | None
    byte_count: int | None
    space_count: int | None
    repeated_space_count: int | None
    leading_whitespace: bool | None
    trailing_whitespace: bool | None
    tab_count: int | None
    newline_count: int | None
    dagger_count: int | None
    plus_count: int | None


@dataclass(frozen=True)
class ReceiverShapeAudit:
    rows: tuple[ReceiverTextShape, ...]


def _shape(field_id: str, value: str | bytes) -> ReceiverTextShape:
    if isinstance(value, bytes):
        return ReceiverTextShape(
            field_id=field_id,
            value_kind="binary",
            character_count=None,
            byte_count=len(value),
            space_count=None,
            repeated_space_count=None,
            leading_whitespace=None,
            trailing_whitespace=None,
            tab_count=None,
            newline_count=None,
            dagger_count=None,
            plus_count=None,
        )
    if not isinstance(value, str):
        raise TypeError("receiver_value_must_be_text_or_bytes")
    return ReceiverTextShape(
        field_id=field_id,
        value_kind="text",
        character_count=len(value),
        byte_count=None,
        space_count=value.count(" "),
        repeated_space_count=sum(
            1 for index in range(len(value) - 1)
            if value[index] == " " and value[index + 1] == " "
        ),
        leading_whitespace=bool(value) and value[0].isspace(),
        trailing_whitespace=bool(value) and value[-1].isspace(),
        tab_count=value.count("\t"),
        newline_count=value.count("\n") + value.count("\r"),
        dagger_count=value.count("\u2020"),
        plus_count=value.count("+"),
    )


def audit_receiver_text_shapes(
    fields: Iterable[DecodedWordField],
    optional_attributes: Iterable[DecodedOptionalAttribute] = (),
) -> ReceiverShapeAudit:
    """Return shape-only metrics for the four native fields and tokenized list."""
    rows: list[ReceiverTextShape] = []
    for field in fields:
        if field.field_id not in _RECEIVER_FIELD_IDS:
            continue
        rows.append(_shape(field.field_id, field.value))
    for attribute in optional_attributes:
        if attribute.attribute_id != _TOKENIZED_RECEIVERS_ID:
            continue
        rows.append(_shape(attribute.attribute_id, attribute.value))
    return ReceiverShapeAudit(tuple(rows))


__all__ = [
    "ReceiverTextShape",
    "ReceiverShapeAudit",
    "audit_receiver_text_shapes",
]
