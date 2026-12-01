"""Metadata-only audit of Writer paragraph and text-run direction formatting.

This diagnostic never reads paragraph text, field presentation, or document values.
It records a small allowlist of paragraph/run formatting properties in body,
tables, text frames, and page-style headers/footers so RTL and mixed-script
display issues can be compared without exposing letter contents.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable


_PARAGRAPH_PROPERTIES = (
    "ParaStyleName", "ParaAdjust", "WritingMode", "WritingMode2",
    "ParaLeftMargin", "ParaRightMargin", "ParaFirstLineIndent",
)
_PAGE_STYLE_PROPERTIES = (
    "WritingMode", "WritingMode2", "HeaderIsOn", "FooterIsOn",
    "HeaderIsShared", "FooterIsShared",
)
_STANDARD_PARAGRAPH_STYLES = frozenset({
    "Standard", "Text Body", "Body Text", "Heading", "Title", "Subtitle",
    "Caption", "Preformatted Text", "Quotations", "List", "Table Contents",
})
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
_HEADER_FOOTER_TEXT_PROPERTIES = (
    ("HeaderText", "header"),
    ("HeaderTextLeft", "header-left"),
    ("HeaderTextRight", "header-right"),
    ("FooterText", "footer"),
    ("FooterTextLeft", "footer-left"),
    ("FooterTextRight", "footer-right"),
)
_UNO_ENUM_VALUE = re.compile(
    r"com\.sun\.star(?:\.[A-Za-z_][A-Za-z0-9_]*)+\.[A-Z][A-Z0-9_]*"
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
    page_styles_inspected: int = 0
    header_footer_regions_inspected: int = 0
    page_style_properties: tuple[tuple[int, tuple[tuple[str, str], ...]], ...] = ()


def _safe_value(value: object) -> str:
    if type(value) in (str, int, float, bool):
        return str(value)
    locale_parts = []
    for name in ("Language", "Country", "Variant"):
        try:
            part = getattr(value, name)
        except Exception:
            continue
        if type(part) in (str, int, float, bool) and part:
            locale_parts.append(f"{name}={part}")
    if locale_parts:
        return ";".join(locale_parts)
    # PyUNO enum values stringify to their fully-qualified symbolic constant.
    # Do not stringify arbitrary structs/objects: their ASCII repr may contain
    # document-specific values and would violate this audit's metadata boundary.
    try:
        rendered = str(value)
    except Exception:
        return type(value).__name__
    if _UNO_ENUM_VALUE.fullmatch(rendered):
        return rendered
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
            rendered = _safe_value(value)
            # Custom template style names can contain customer or workflow
            # identifiers. Preserve only familiar built-in labels; collapse
            # all other names to a category while retaining the style signal.
            if name == "ParaStyleName" and rendered not in _STANDARD_PARAGRAPH_STYLES:
                rendered = "custom"
            values.append((name, rendered))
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
            for cell_index, cell_name in enumerate(cell_names):
                try:
                    cell_text = element.getCellByName(cell_name).getText()
                except Exception:
                    continue
                # Use an ordinal, not the template's cell identifier, in reports.
                _walk_text(cell_text, f"{element_location}/cell[{cell_index}]",
                           paragraphs, counters, depth + 1)


def _page_style_texts(document: object):
    """Yield anonymous page-style indexes and enabled header/footer text regions."""
    try:
        style_families = document.getStyleFamilies()
        page_styles = style_families.getByName("PageStyles")
        names = tuple(page_styles.getElementNames())
    except Exception:
        return (), 0, ()

    regions = []
    page_style_properties = []
    for style_index, style_name in enumerate(names):
        try:
            style = page_styles.getByName(style_name)
        except Exception:
            continue
        page_props_tuple = _properties(style, _PAGE_STYLE_PROPERTIES)
        page_props = dict(page_props_tuple)
        page_style_properties.append((style_index, page_props_tuple))
        for property_name, region_name in _HEADER_FOOTER_TEXT_PROPERTIES:
            enabled_name = "HeaderIsOn" if region_name.startswith("header") else "FooterIsOn"
            enabled = dict(page_props).get(enabled_name)
            if enabled != "True":
                continue
            try:
                available = {
                    str(item.Name)
                    for item in style.getPropertySetInfo().getProperties()
                }
                if property_name not in available:
                    continue
                text_container = style.getPropertyValue(property_name)
            except Exception:
                continue
            if text_container is not None:
                regions.append((style_index, region_name, text_container))
    return tuple(regions), len(names), tuple(page_style_properties)


def inspect_writer_text_direction(document: object) -> WriterTextDirectionAudit:
    """Inventory RTL formatting in body, tables, frames and page headers/footers.

    The report contains no paragraph strings or field values and never mutates
    the document. Template names and table-cell identifiers are not emitted.
    """
    paragraphs = []
    counters = {"tables": 0, "frames": 0, "header_footer": 0}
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

    regions, page_style_count, page_style_properties = _page_style_texts(document)
    for style_index, region_name, region_text in regions:
        counters["header_footer"] += 1
        _walk_text(
            region_text,
            f"page-style[{style_index}]/{region_name}",
            paragraphs,
            counters,
        )

    return WriterTextDirectionAudit(
        paragraphs=tuple(paragraphs),
        tables_inspected=counters["tables"],
        frames_inspected=counters["frames"],
        page_styles_inspected=page_style_count,
        header_footer_regions_inspected=counters["header_footer"],
        page_style_properties=page_style_properties,
    )


__all__ = [
    "WriterTextRunDirection", "WriterParagraphDirection",
    "WriterTextDirectionAudit", "inspect_writer_text_direction",
]
