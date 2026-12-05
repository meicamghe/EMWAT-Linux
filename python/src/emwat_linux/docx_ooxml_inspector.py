"""Read-only OOXML structure inventory for Word field-mapping diagnostics.

Only names and field instructions are returned. Document text, field results,
custom-property values, image bytes, and relationship targets are never exposed.
"""
from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
from typing import BinaryIO
from zipfile import BadZipFile, ZipFile
import xml.etree.ElementTree as ET


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
_CUSTOM = "{http://schemas.openxmlformats.org/officeDocument/2006/custom-properties}"
_MAX_ARCHIVE_BYTES = 64 * 1024 * 1024
_MAX_PART_BYTES = 16 * 1024 * 1024
_MAX_TOTAL_UNCOMPRESSED = 64 * 1024 * 1024
_FIELD_NAME = re.compile(r"^\s*(DOCPROPERTY|MERGEFIELD|DOCVARIABLE|REF|PAGEREF)\s+(?:\"([^\"]+)\"|([^\\\s]+))", re.IGNORECASE)


@dataclass(frozen=True)
class OoxmlFieldCode:
    part_name: str
    field_kind: str
    instruction: str
    identifier: str | None


@dataclass(frozen=True)
class DocxOoxmlCatalog:
    field_codes: tuple[OoxmlFieldCode, ...]
    bookmarks: tuple[str, ...]
    content_control_tags: tuple[str, ...]
    content_control_aliases: tuple[str, ...]
    custom_property_names: tuple[str, ...]
    inspected_parts: tuple[str, ...]
    warnings: tuple[str, ...] = ()


def _field_identity(instruction: str) -> tuple[str, str | None]:
    match = _FIELD_NAME.match(instruction)
    if not match:
        return ("UNKNOWN", None)
    return (match.group(1).upper(), match.group(2) or match.group(3))


def _collect_complex_fields(root: ET.Element, part_name: str) -> list[OoxmlFieldCode]:
    """Collect field instructions across runs; never collect displayed results."""
    active: list[dict[str, object]] = []
    result: list[OoxmlFieldCode] = []
    for element in root.iter():
        if element.tag == _W + "fldChar":
            kind = element.attrib.get(_W + "fldCharType", "").casefold()
            if kind == "begin":
                active.append({"instruction": [], "collecting": True})
            elif kind == "separate":
                if active:
                    active[-1]["collecting"] = False
            elif kind == "end" and active:
                state = active.pop()
                instruction = "".join(state["instruction"]).strip()
                if instruction:
                    field_kind, identifier = _field_identity(instruction)
                    result.append(OoxmlFieldCode(part_name, field_kind, instruction, identifier))
        elif element.tag == _W + "instrText":
            fragment = element.text or ""
            for state in active:
                if state["collecting"]:
                    state["instruction"].append(fragment)
    # A truncated field is still useful evidence, but explicitly marked.
    for state in active:
        instruction = "".join(state["instruction"]).strip()
        if instruction:
            field_kind, identifier = _field_identity(instruction)
            result.append(OoxmlFieldCode(part_name, field_kind, instruction, identifier))
    return result


def _collect_simple_fields(root: ET.Element, part_name: str) -> list[OoxmlFieldCode]:
    result: list[OoxmlFieldCode] = []
    for element in root.iter(_W + "fldSimple"):
        instruction = element.attrib.get(_W + "instr", "").strip()
        if instruction:
            field_kind, identifier = _field_identity(instruction)
            result.append(OoxmlFieldCode(part_name, field_kind, instruction, identifier))
    return result


def _read_source(source: bytes | bytearray | memoryview | str | Path | BinaryIO) -> bytes:
    if isinstance(source, (bytes, bytearray, memoryview)):
        data = bytes(source)
    elif isinstance(source, (str, Path)):
        path = Path(source)
        if path.stat().st_size > _MAX_ARCHIVE_BYTES:
            raise ValueError("docx_archive_too_large")
        data = path.read_bytes()
    elif hasattr(source, "read"):
        data = source.read(_MAX_ARCHIVE_BYTES + 1)
    else:
        raise TypeError("docx_source_must_be_bytes_path_or_binary_stream")
    if len(data) > _MAX_ARCHIVE_BYTES:
        raise ValueError("docx_archive_too_large")
    return data


def inspect_docx_ooxml(source: bytes | bytearray | memoryview | str | Path | BinaryIO) -> DocxOoxmlCatalog:
    """Inventory field codes and structural identifiers from a DOCX package.

    The reader never extracts files to disk and never returns document or field
    result text. It rejects oversized packages and malformed XML parts.
    """
    data = _read_source(source)
    field_codes: list[OoxmlFieldCode] = []
    bookmarks: list[str] = []
    tags: list[str] = []
    aliases: list[str] = []
    custom_names: list[str] = []
    inspected: list[str] = []
    warnings: list[str] = []
    try:
        archive = ZipFile(BytesIO(data))
    except BadZipFile as exc:
        raise ValueError("invalid_docx_zip") from exc

    with archive:
        infos = archive.infolist()
        total_size = sum(info.file_size for info in infos)
        if total_size > _MAX_TOTAL_UNCOMPRESSED:
            raise ValueError("docx_uncompressed_size_limit")
        names = {info.filename for info in infos}
        word_parts = sorted(
            name for name in names
            if name.startswith("word/")
            and name.endswith(".xml")
            and (name == "word/document.xml"
                 or re.fullmatch(r"word/(?:header|footer|footnotes|endnotes)\d*\.xml", name))
        )
        for part_name in word_parts:
            info = archive.getinfo(part_name)
            if info.file_size > _MAX_PART_BYTES:
                warnings.append("oversized_word_part:" + part_name)
                continue
            try:
                root = ET.fromstring(archive.read(part_name))
            except (ET.ParseError, OSError, RuntimeError):
                warnings.append("malformed_word_part:" + part_name)
                continue
            inspected.append(part_name)
            field_codes.extend(_collect_complex_fields(root, part_name))
            field_codes.extend(_collect_simple_fields(root, part_name))
            for element in root.iter(_W + "bookmarkStart"):
                name = element.attrib.get(_W + "name")
                if name:
                    bookmarks.append(name)
            for element in root.iter(_W + "tag"):
                value = element.attrib.get(_W + "val")
                if value:
                    tags.append(value)
            for element in root.iter(_W + "alias"):
                value = element.attrib.get(_W + "val")
                if value:
                    aliases.append(value)

        if "docProps/custom.xml" in names:
            info = archive.getinfo("docProps/custom.xml")
            if info.file_size <= _MAX_PART_BYTES:
                try:
                    custom_root = ET.fromstring(archive.read("docProps/custom.xml"))
                    custom_names.extend(
                        element.attrib.get("name", "")
                        for element in custom_root.iter(_CUSTOM + "property")
                        if element.attrib.get("name")
                    )
                    inspected.append("docProps/custom.xml")
                except (ET.ParseError, OSError, RuntimeError):
                    warnings.append("malformed_custom_properties")
            else:
                warnings.append("oversized_custom_properties")

    return DocxOoxmlCatalog(
        field_codes=tuple(field_codes),
        bookmarks=tuple(bookmarks),
        content_control_tags=tuple(tags),
        content_control_aliases=tuple(aliases),
        custom_property_names=tuple(custom_names),
        inspected_parts=tuple(inspected),
        warnings=tuple(warnings),
    )


__all__ = ["DocxOoxmlCatalog", "OoxmlFieldCode", "inspect_docx_ooxml"]
