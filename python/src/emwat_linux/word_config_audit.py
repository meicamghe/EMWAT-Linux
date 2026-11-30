"""Metadata-only audit of the parsed EMWAT wordConfig field schema.

The report intentionally excludes field text and payload bytes. It counts
raw identifiers and declared transformation metadata without interpreting
unknown attribute spellings or guessing transformation semantics.
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from emwat_linux.word_config import WordDocumentConfig
from emwat_linux.word_fields import parse_word_field_identifier


@dataclass(frozen=True)
class WordConfigFieldAuditRow:
    index: int
    field_id: str
    twin_members: tuple[str, ...]
    encoding: str | None
    mimetype: str | None
    external_parameter: str | None
    has_separator: bool
    has_concater: bool
    has_concator: bool
    native_concater_ignored: bool
    native_concator_present: bool
    empty_text: bool


@dataclass(frozen=True)
class WordConfigSchemaAudit:
    field_count: int
    rows: tuple[WordConfigFieldAuditRow, ...]
    duplicate_field_ids: tuple[str, ...]
    encoding_counts: tuple[tuple[str, int], ...]
    mimetype_counts: tuple[tuple[str, int], ...]
    external_parameter_counts: tuple[tuple[str, int], ...]
    twin_field_count: int
    fields_without_encoding: tuple[str, ...]
    fields_with_native_ignored_concater: tuple[str, ...]


def audit_word_config_schema(config: WordDocumentConfig) -> WordConfigSchemaAudit:
    """Summarize field metadata while never returning field values."""
    rows: list[WordConfigFieldAuditRow] = []
    ids: list[str] = []
    encodings: Counter[str] = Counter()
    mimetypes: Counter[str] = Counter()
    external: Counter[str] = Counter()
    no_encoding: list[str] = []
    ignored_concater: list[str] = []
    twin_count = 0

    for index, field in enumerate(config.fields):
        attrs = field.attributes
        field_id = field.field_id
        identifier = parse_word_field_identifier(field_id)
        members = (
            (identifier.first, identifier.second)
            if identifier.is_twin
            else (identifier.first,)
        )
        if identifier.is_twin:
            twin_count += 1
        encoding = attrs.get("encryption")
        mimetype = attrs.get("mimetype")
        parameter = attrs.get("paramId")
        if encoding:
            encodings[encoding] += 1
        else:
            no_encoding.append(field_id)
        if mimetype:
            mimetypes[mimetype] += 1
        if parameter:
            external[parameter] += 1
        if "concater" in attrs:
            ignored_concater.append(field_id)
        ids.append(field_id)
        rows.append(WordConfigFieldAuditRow(
            index=index,
            field_id=field_id,
            twin_members=tuple(member for member in members if member is not None),
            encoding=encoding,
            mimetype=mimetype,
            external_parameter=parameter,
            has_separator="separator" in attrs,
            has_concater="concater" in attrs,
            has_concator="concator" in attrs,
            native_concater_ignored="concater" in attrs,
            native_concator_present="concator" in attrs,
            empty_text=not field.text,
        ))

    counts = Counter(ids)
    duplicates = tuple(field_id for field_id in dict.fromkeys(ids) if counts[field_id] > 1)
    return WordConfigSchemaAudit(
        field_count=len(rows),
        rows=tuple(rows),
        duplicate_field_ids=duplicates,
        encoding_counts=tuple(sorted(encodings.items())),
        mimetype_counts=tuple(sorted(mimetypes.items())),
        external_parameter_counts=tuple(sorted(external.items())),
        twin_field_count=twin_count,
        fields_without_encoding=tuple(no_encoding),
        fields_with_native_ignored_concater=tuple(ignored_concater),
    )


__all__ = [
    "WordConfigFieldAuditRow",
    "WordConfigSchemaAudit",
    "audit_word_config_schema",
]
