"""Parser for the recovered inner scan-document XML payload.

The outer EMWAT method envelope remains in protocol.py. This module parses
only the document parameter carried by the runtime ScanDocument connector (the TD32 procedure label at its target is stale).
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping
import xml.etree.ElementTree as ET


class ScanRequestError(ValueError):
    """Raised when the inner scan-document XML is malformed or unsafe."""


@dataclass(frozen=True)
class ScanConfig:
    type: str | None
    driver_dialog: str | None
    image_editor: str | None
    multi_jpeg_support: str | None
    previous_image_name: str | None
    extra_attributes: Mapping[str, str]
    extra_children: tuple[str, ...]


@dataclass(frozen=True)
class ScanConstraints:
    color_depth: str | None
    min_resolution: str | None
    max_resolution: str | None
    max_file_size: str | None
    extra_attributes: Mapping[str, str]
    extra_children: tuple[str, ...]


@dataclass(frozen=True)
class ScanOutput:
    # The binary initializes this AnsiString to "no" when the attribute is absent.
    force_single_page_files: str
    constraints: ScanConstraints | None
    extra_attributes: Mapping[str, str]
    extra_children: tuple[str, ...]


@dataclass(frozen=True)
class ScanDocumentRequest:
    config: ScanConfig | None
    output: ScanOutput | None
    request_error: str | None
    extra_attributes: Mapping[str, str]
    extra_children: tuple[str, ...]


def _single_child(parent: ET.Element, tag: str) -> ET.Element | None:
    matches = [child for child in parent if child.tag == tag]
    if len(matches) > 1:
        raise ScanRequestError("duplicate_scan_document_child")
    return matches[0] if matches else None


def _extra_attributes(
    element: ET.Element,
    known: frozenset[str],
) -> Mapping[str, str]:
    return MappingProxyType({
        name: value for name, value in element.attrib.items() if name not in known
    })


def _extra_children(element: ET.Element, known: frozenset[str]) -> tuple[str, ...]:
    return tuple(child.tag for child in element if child.tag not in known)


def parse_scan_document_request(
    payload: str | bytes,
    *,
    max_bytes: int = 16 * 1024 * 1024,
) -> ScanDocumentRequest:
    """Parse scan-document while preserving unrecognized values verbatim.

    Missing Config/Output/Constraints nodes remain None. Config values are
    not defaulted because the native defaults are not fully established.
    Output.forceSinglePageFiles is the one proven absent-attribute default:
    the AnsiString literal "no".
    """
    if type(max_bytes) is not int or max_bytes <= 0:
        raise ValueError("max_bytes must be a positive integer")
    if isinstance(payload, bytes):
        raw = payload
        try:
            text = raw.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise ScanRequestError("scan_document_not_utf8") from exc
    elif isinstance(payload, str):
        text = payload
        raw = text.encode("utf-8")
    else:
        raise TypeError("scan document payload must be str or bytes")

    if not raw or len(raw) > max_bytes:
        raise ScanRequestError("scan_document_size_invalid")
    upper = raw.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ScanRequestError("scan_document_dtd_or_entity_forbidden")

    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ScanRequestError("scan_document_malformed_xml") from exc
    if root.tag != "scan-document":
        raise ScanRequestError("scan_document_unexpected_root")

    config_node = _single_child(root, "config")
    output_node = _single_child(root, "output")

    config = None
    if config_node is not None:
        config = ScanConfig(
            type=config_node.attrib.get("type"),
            driver_dialog=config_node.attrib.get("driverDialog"),
            image_editor=config_node.attrib.get("imageEditor"),
            multi_jpeg_support=config_node.attrib.get("multiJpegSupport"),
            previous_image_name=config_node.attrib.get("previousImageName"),
            extra_attributes=_extra_attributes(
                config_node,
                frozenset({
                    "type", "driverDialog", "imageEditor",
                    "multiJpegSupport", "previousImageName",
                }),
            ),
            extra_children=_extra_children(config_node, frozenset()),
        )

    output = None
    if output_node is not None:
        constraints_node = _single_child(output_node, "constraints")
        constraints = None
        if constraints_node is not None:
            constraints = ScanConstraints(
                color_depth=constraints_node.attrib.get("colorDepth"),
                min_resolution=constraints_node.attrib.get("minResolution"),
                max_resolution=constraints_node.attrib.get("maxResolution"),
                max_file_size=constraints_node.attrib.get("maxFileSize"),
                extra_attributes=_extra_attributes(
                    constraints_node,
                    frozenset({
                        "colorDepth", "minResolution",
                        "maxResolution", "maxFileSize",
                    }),
                ),
                extra_children=_extra_children(constraints_node, frozenset()),
            )
        output = ScanOutput(
            force_single_page_files=output_node.attrib.get(
                "forceSinglePageFiles", "no"
            ),
            constraints=constraints,
            extra_attributes=_extra_attributes(
                output_node, frozenset({"forceSinglePageFiles"})
            ),
            extra_children=_extra_children(output_node, frozenset({"constraints"})),
        )

    return ScanDocumentRequest(
        config=config,
        output=output,
        request_error=root.attrib.get("error"),
        extra_attributes=_extra_attributes(root, frozenset({"error"})),
        extra_children=_extra_children(root, frozenset({"config", "output"})),
    )
