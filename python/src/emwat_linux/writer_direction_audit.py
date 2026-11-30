"""Metadata-only audit of Writer paragraph and text-run direction formatting.

This diagnostic never reads paragraph text, field presentation, or document values.
It records only a small allowlist of paragraph/run formatting properties so RTL
and mixed-script display issues can be compared against a known-good Writer
document without leaking letter contents.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


_PARAGRAPH_PROPERTIES = (
    "ParaStyleName", "ParaAdjust", "WritingMode", "WritingMode2",
    "ParaLeftMargin", "ParaRightMargin", "ParaFirstLineIndent",
)
_KNOWN_EMWAT_FIELD_NAMES = frozenset({
    "Receivers", "ReceiverDeps", "ccReceivers", "ccReceiverDeps",
    "LetterRegistrationDate", "LetterRegistrationNo", "ProduceDate",
})
_RUN_PROPERTIES = (
    "CharLocale", "CharLocaleComplex", "CharLocaleAsian",
    "CharFontName", "CharFontNameComplex", "CharFontNameAsian",
    "CharWeight", "CharWeightComplex", "CharWeightAsian",
    "CharPosture", "CharPostureComplex", "CharPostureAsian",
    "CharWritingMode",
)


@dataclass(frozen=True)
class WriterTextRunDirection:
    index: int
    portion_type: str | None
    field_services: tuple[str, ...]
    field_name: str | None
    properties: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class WriterParagraphDirection:
    location: str
    properties: tuple[tuple[str, str], ...]
    runs: tuple[WriterTextRunDirection, ...]


@dataclass(frozen=True)
class WriterTextDirectionAudit:
    paragraphs: tuple[WriterParagraphDirection, ...]
    tables_inspected: int
    frames_inspected: int


def _safe_value(value: object) -> str:
    if isinstance(value, (str, int, float, bool)):
        return str(value)
    locale_parts = []
    for name in ("Language", "Country", "Variant"):
        try:
            part = getattr(value, name)
        except Exception:
            continue
        if part:
            locale_parts.append(f"{name}={part}")
    if locale_parts:
        return ";".join(locale_parts)
    try:
        rendered = str(value)
    except Exception:
        return type(value).__name__
    if rendered.startswith("com.sun.star.") or rendered.isascii():
        return rendered[:160]
    return type(value).__name__


def _properties(obj: object, allowlist: tuple[str, ...]) -> tuple[tuple[str, str], ...]:
    try:
        available = {str(item.Name) for item in obj.getPropertySetInfo().getProperties()}
    except Exception:
        return ()
    values = []
    for name in allowlist:
        if name not in available:
            continue
        try:
            value = obj.getPropertyValue(name)
        except Exception:
            continue
        if value is not None:
            values.append((name, _safe_value(value)))
    return tuple(values)


def _services(obj: object) -> tuple[str, ...]:
    try:
        return tuple(str(item) for item in obj.getSupportedServiceNames())
    except Exception:
        return ()


def _enumerate(container: object) -> Iterable[object]:
    try:
        enumeration = container.createEnumeration()
    except Exception:
        return ()
    result = []
    while True:
        try:
            if not enumeration.hasMoreElements():
                break
            result.append(enumeration.nextElement())
        except Exception:
            break
    return tuple(result)


def _text_field_metadata(portion: object, portion_type: str | None) -> tuple[tuple[str, ...], str | None]:
    if portion_type != "TextField":
        return (), None
    try:
        field = portion.getPropertyValue("TextField")
    except Exception:
        return (), None
    if field is None:
        return (), None
    services = _services(field)
    field_name = None
    try:
        available = {str(item.Name) for item in field.getPropertySetInfo().getProperties()}
        if "Name" in available:
            candidate = _safe_value(field.getPropertyValue("Name"))
            if candidate in _KNOWN_EMWAT_FIELD_NAMES:
                field_name = candidate
    except Exception:
        pass
    return services, field_name


def _paragraph(paragraph: object, location: str) -> WriterParagraphDirection:
    runs = []
    for index, portion in enumerate(_enumerate(paragraph)):
        portion_props = dict(_properties(portion, ("TextPortionType",)))
        portion_type = portion_props.get("TextPortionType")
        field_services, field_name = _text_field_metadata(portion, portion_type)
        runs.append(WriterTextRunDirection(
            index=index,
            portion_type=portion_type,
            field_services=field_services,
            field_name=field_name,
            properties=_properties(portion, _RUN_PROPERTIES),
        ))
    return WriterParagraphDirection(
        location=location,
        properties=_properties(paragraph, _PARAGRAPH_PROPERTIES),
        runs=tuple(runs),
    )


def _walk_text(text: object, location: str, paragraphs: list, counters: dict, depth: int = 0) -> None:
    if depth > 8:
        return
    for index, element in enumerate(_enumerate(text)):
        element_location = f"{location}/item[{index}]"
        services = _services(element)
        if "com.sun.star.text.Paragraph" in services:
            paragraphs.append(_paragraph(element, element_location))
        elif "com.sun.star.text.TextTable" in services:
            counters["tables"] += 1
            try:
                cell_names = tuple(str(name) for name in element.getCellNames())
            except Exception:
                cell_names = ()
            for cell_name in cell_names:
                try:
                    cell_text = element.getCellByName(cell_name).getText()
                except Exception:
                    continue
                _walk_text(cell_text, f"{element_location}/cell[{cell_name}]",
                           paragraphs, counters, depth + 1)


def inspect_writer_text_direction(document: object) -> WriterTextDirectionAudit:
    """Inventory RTL-relevant formatting for body, table-cell, and frame paragraphs.

    The report contains no paragraph strings or field values and never mutates
    the document. It is intended for side-by-side diagnosis only.
    """
    paragraphs = []
    counters = {"tables": 0, "frames": 0}
    try:
        _walk_text(document.getText(), "body", paragraphs, counters)
    except Exception:
        pass
    try:
        frames = document.getTextFrames()
        frame_names = tuple(str(name) for name in frames.getElementNames())
    except Exception:
        frame_names = ()
    for frame_index, frame_name in enumerate(frame_names):
        try:
            frame_text = frames.getByName(frame_name).getText()
        except Exception:
            continue
        counters["frames"] += 1
        _walk_text(frame_text, f"frame[{frame_index}]", paragraphs, counters)
    return WriterTextDirectionAudit(tuple(paragraphs), counters["tables"], counters["frames"])


__all__ = [
    "WriterTextRunDirection", "WriterParagraphDirection",
    "WriterTextDirectionAudit", "inspect_writer_text_direction",
]
