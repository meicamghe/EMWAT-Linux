"""Evidence-bounded image and signer metadata mapping for EMWAT WordConfig.

The native protocol identifies image payloads and 20 signer metadata slots, but
it does not provide a verified field-id-to-Writer-anchor table. This module
decodes and classifies assets and applies images only through caller-supplied,
explicit target names. It never guesses signature image anchors or parses
signData.
"""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
import math
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

from emwat_linux.emwat_field_catalog import parse_indexed_signer_field
from emwat_linux.word_config import WordDocumentConfig
from emwat_linux.word_fields import DecodedWordField, decode_word_fields


class WriterAssetMappingError(RuntimeError):
    """Raised when an explicit Writer image mapping cannot be applied safely."""


@dataclass(frozen=True)
class WordImageAsset:
    field_index: int
    field_id: str
    mimetype: str
    data: bytes
    external_parameter: str | None
    start_field_id: str | None = None
    end_field_id: str | None = None

    @property
    def is_empty(self) -> bool:
        return not self.data


@dataclass(frozen=True)
class ExternalImageParameterReference:
    field_index: int
    field_id: str
    parameter_id: str
    separator: str | None
    concater: str | None
    concator: str | None
    encryption: str | None
    mimetype: str | None


@dataclass(frozen=True)
class SignerMetadataSlot:
    """Signer text metadata only; technical image twin IDs never identify a signer."""

    index: int
    person: str = ""
    department: str = ""
    unit: str = ""
    index_unit: str = ""
    signature_number: str = ""
    behalf_name: str = ""
    # Retained as a compatibility field. It is intentionally always None:
    # SignOfSignerStartN/EndN is a technical marker, not signer identity.
    signature_image_field_index: int | None = None
    present_families: tuple[str, ...] = ()
    missing_families: tuple[str, ...] = ()


@dataclass(frozen=True)
class WordImageAssetError:
    field_index: int
    field_id: str
    error_code: str
    payload_length_bytes: int
    payload_kind: str


@dataclass(frozen=True)
class SignTextCaptionItem:
    text: str = field(repr=False)
    font_name_rtl: str | None = None
    font_name_ltr: str | None = None
    font_style_rtl: str | None = None
    font_style_ltr: str | None = None
    font_size_rtl: str | None = None
    font_size_ltr: str | None = None
    align: str | None = None
    valign: str | None = None
    source_child_index: int = -1


@dataclass(frozen=True)
class SignTextFontSettings:
    font_name: str
    font_size: int
    style_flags: int


@dataclass(frozen=True)
class SignTextFieldMetadata:
    field_id: str
    source_id: str
    occurrence_count: int
    occurrence_text_lengths: tuple[int, ...]
    matching_image_field_indices: tuple[int, ...]
    caption_items: tuple[SignTextCaptionItem, ...] = field(default=(), repr=False)
    caption_item_slots: tuple[SignTextCaptionItem, ...] = field(default=(), repr=False)


@dataclass(frozen=True)
class WordAssetInventory:
    images: tuple[WordImageAsset, ...]
    signer_slots: tuple[SignerMetadataSlot, ...]
    signer_slot_count: int
    empty_image_field_indices: tuple[int, ...]
    unresolved_external_parameter_fields: tuple[tuple[int, str], ...]
    external_image_parameters: tuple[ExternalImageParameterReference, ...] = ()
    image_errors: tuple[WordImageAssetError, ...] = ()
    sign_text_fields: tuple[SignTextFieldMetadata, ...] = ()


@dataclass(frozen=True)
class WriterGraphicUpdate:
    field_index: int
    field_id: str
    target_name: str
    mimetype: str
    data: bytes
    occurrence_index: int = 0


_IMAGE_EXTENSIONS = {
    "image/png": ".png",
    "image/jpeg": ".jpg",
    "image/jpg": ".jpg",
    "image/gif": ".gif",
    "image/tif": ".tif",
    "image/tiff": ".tif",
    "image/bmp": ".bmp",
}
_SIGNER_FAMILIES = (
    "department", "person", "unit", "index_unit",
    "signature_number", "behalf_name",
)
_MAX_SIGNER_SLOT = 19
_NATIVE_ALIGNMENT_TOKENS = (
    ("right", 1),
    ("center", 2),
    ("left", 3),
    ("top", 4),
    ("middle", 5),
    ("bottom", 6),
)
_NATIVE_FONT_STYLE_FLAGS = (
    ("bold", 0x01),
    ("italic", 0x02),
    ("underline", 0x04),
    ("strikeout", 0x08),
)


def _native_alignment_value(value: str | None, *, default: int) -> int:
    """Mirror the native GetImageResolution string-to-alignment helper."""
    if value is None or not value:
        return default
    normalized = value.casefold()
    for token, ordinal in _NATIVE_ALIGNMENT_TOKENS:
        if normalized == token:
            return ordinal
    return 0


def resolve_sign_text_alignment_values(
    item: SignTextCaptionItem,
) -> tuple[int, int]:
    """Return native (Align, VAlign) ordinals for a signText caption item.

    The native record defaults missing Align to center (2) and missing VAlign
    to bottom (6). Unknown non-empty values map to zero. The token check
    order mirrors the native helper; this function does not infer signer
    identity or any Word/Writer anchor.
    """
    return (
        _native_alignment_value(item.align, default=2),
        _native_alignment_value(item.valign, default=6),
    )


def normalize_gear32pd_resolution(
    x_resolution: int | float,
    y_resolution: int | float,
    unit_code: int,
    *,
    status: int = 0,
) -> tuple[int, int] | None:
    """Mirror EmbedTextToImage's GEAR32PD resolution normalization.

    GEAR32PD unit 2 is converted by 39.37 and unit 4 by 0.3937; the native
    code then stores the normalized values as inch-based DPI (unit 3). Other
    unit codes pass through unchanged. A positive getter status or an
    unusable X-DPI (zero or greater than 3600) makes GetCaptionItemFont skip
    ProcessWords, so return None in those cases.
    """
    if status > 0:
        return None
    if unit_code == 2:
        divisor = struct.unpack("<f", struct.pack("<f", 39.37))[0]
    elif unit_code == 4:
        divisor = struct.unpack("<f", struct.pack("<f", 0.3937))[0]
    else:
        divisor = 1.0
    try:
        x_dpi = round(float(x_resolution) / divisor)
        y_dpi = round(float(y_resolution) / divisor)
    except (TypeError, ValueError, OverflowError) as exc:
        raise WriterAssetMappingError("invalid_gear32pd_resolution") from exc
    if x_dpi <= 0 or x_dpi > 3600:
        return None
    return x_dpi, y_dpi


def native_caption_font_scale(image_width_px: int, dpi: int) -> float:
    """Return the native GetCaptionItems font scale as an IEEE-754 Single.

    ProcessWords computes bitmap_width_px / normalized_x_dpi and passes that
    Single to GetCaptionItems. It is a physical-width scale, not the DPI value
    itself and not a 96-DPI export multiplier.
    """
    if image_width_px <= 0 or dpi <= 0:
        raise WriterAssetMappingError("invalid_native_caption_scale_inputs")
    return struct.unpack(
        "<f", struct.pack("<f", image_width_px / dpi)
    )[0]


def resolve_sign_text_font_settings(
    item: SignTextCaptionItem,
    *,
    direction: int,
    scale: float,
) -> SignTextFontSettings:
    """Interpret a verified TDirection ordinal and native scale rules.

    Apply the RTTI mapping only when the caller has independently established
    that this value is a TDirection ordinal: Unknown=0, RTL=1, and LTR=2.
    Native GetCaptionItems selects the LTR triplet only for the exact value 2;
    values 0 (unknown), 1 (RTL), and other values select the RTL triplet.
    Do not pass the GetCaptionItems per-fragment selector here: that byte is
    read from an eight-byte wrap-record entry, and its semantic mapping to
    TDirection remains unresolved.

    The scale must be the value from native_caption_font_scale(image_width_px,
    normalized_x_dpi): ProcessWords computes bitmap width divided by DPI and
    stores the result as binary32 Single. Do not pass raw DPI or the 96-DPI
    export multiplier. Empty font names default to Tahoma, a zero size
    defaults to 8, the selected integer size is multiplied by that Single and
    Delphi System.Round semantics (nearest, ties-to-even), and style words
    are detected as case-insensitive substrings.
    """
    if direction != 2:
        font_name = item.font_name_rtl
        font_style = item.font_style_rtl
        raw_size = item.font_size_rtl
    else:
        font_name = item.font_name_ltr
        font_style = item.font_style_ltr
        raw_size = item.font_size_ltr

    font_name = font_name or "Tahoma"
    try:
        font_size = int(raw_size or 0)
    except (TypeError, ValueError) as exc:
        raise WriterAssetMappingError("invalid_sign_text_font_size") from exc
    if font_size == 0:
        font_size = 8

    try:
        # Native GetCaptionItems executes FILD (integer font size), FMUL
        # dword ptr [EBP+8] (IEEE-754 binary32 scale), then Delphi
        # System.Round. Quantize the incoming scale to Single first; use
        # integer arithmetic to preserve the exact product before applying
        # the same ties-to-even rule.
        scale_single = struct.unpack("<f", struct.pack("<f", float(scale)))[0]
        if not math.isfinite(scale_single):
            raise ValueError("non-finite native scale")
        numerator, denominator = scale_single.as_integer_ratio()
        product = font_size * numerator
        sign = -1 if product < 0 else 1
        quotient, remainder = divmod(abs(product), denominator)
        twice_remainder = remainder * 2
        if twice_remainder > denominator or (
            twice_remainder == denominator and quotient % 2 == 1
        ):
            quotient += 1
        scaled_size = sign * quotient
    except (TypeError, ValueError, OverflowError, struct.error) as exc:
        raise WriterAssetMappingError("invalid_sign_text_font_scale") from exc

    normalized_style = (font_style or "").lower()
    style_flags = 0
    for token, flag in _NATIVE_FONT_STYLE_FLAGS:
        if token in normalized_style:
            style_flags |= flag

    return SignTextFontSettings(
        font_name=font_name,
        font_size=scaled_size,
        style_flags=style_flags,
    )


def _resolve_image_mimetype(mimetype: str, data: bytes) -> str:
    """Resolve a native image/* descriptor from payload bytes when available.

    EMWAT templates use the generic image/* MIME value for image fields. An
    external parameter may have no inline bytes at open time, so preserve the
    wildcard in that case rather than failing the whole metadata inventory or
    guessing a concrete format. Inline payloads must have a recognized image
    signature before a concrete Writer update can be constructed.
    """
    if mimetype in _IMAGE_EXTENSIONS:
        return mimetype
    if mimetype != "image/*":
        raise WriterAssetMappingError("unsupported_image_mimetype")
    if not data:
        return mimetype
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "image/gif"
    if data.startswith((b"II*\x00", b"MM\x00*")):
        return "image/tiff"
    if data.startswith(b"BM"):
        return "image/bmp"
    raise WriterAssetMappingError("unsupported_image_payload_format")



def _image_payload_kind(data: bytes) -> str:
    """Classify a payload without retaining or exposing any payload bytes."""
    if not data:
        return "empty"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if data.startswith((b"II*\x00", b"MM\x00*")):
        return "tiff"
    if data.startswith(b"BM"):
        return "bmp"
    if len(data) >= 12 and data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "webp"
    if len(data) >= 44 and data[40:44] == b" EMF":
        return "emf"
    if data.startswith(b"\xd7\xcd\xc6\x9a"):
        return "wmf_placeable"
    if data.startswith(b"\x01\x00\x09\x00\x00\x03"):
        return "wmf"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return "unknown_binary"
    if any(ord(char) < 32 and char not in "\r\n\t" for char in text):
        # UTF-8 can decode arbitrary binary control bytes; do not misclassify
        # such payloads as text merely because decoding did not raise.
        return "unknown_binary"
    if "/" in text or chr(92) in text or ":" in text[:3]:
        return "text_path_candidate"
    return "text_payload"

def _validate_writer_graphic_payload(mimetype: str, data: bytes) -> None:
    """Require the staged bytes to match the declared Writer image format."""
    if not isinstance(data, bytes) or not data:
        raise WriterAssetMappingError("invalid_writer_graphic_payload")
    signatures = {
        "image/png": (b"\x89PNG\r\n\x1a\n",),
        "image/jpeg": (b"\xff\xd8\xff",),
        "image/jpg": (b"\xff\xd8\xff",),
        "image/gif": (b"GIF87a", b"GIF89a"),
        "image/tif": (b"II*\x00", b"MM\x00*"),
        "image/tiff": (b"II*\x00", b"MM\x00*"),
        "image/bmp": (b"BM",),
    }
    accepted = signatures.get(mimetype.casefold())
    if accepted is None:
        raise WriterAssetMappingError("unsupported_writer_graphic_mimetype")
    if not any(data.startswith(signature) for signature in accepted):
        raise WriterAssetMappingError("writer_graphic_payload_mimetype_mismatch")


def _split_image_field_pair(field_id: str) -> tuple[str | None, str | None]:
    """Return exact start/end marker names only for a single non-empty twin pair."""
    parts = field_id.split("†")
    if len(parts) != 2 or not all(part and part.strip() == part for part in parts):
        return None, None
    return parts[0], parts[1]


def _text_value(field: DecodedWordField) -> str:
    if not isinstance(field.value, str):
        raise WriterAssetMappingError("signer_metadata_must_be_text")
    return field.value



def _local_xml_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].casefold()


def _xml_node_value(node: ET.Element, name: str, *, prefer_node_text: bool = False) -> str | None:
    target = name.casefold()
    if prefer_node_text:
        value = (node.text or "").strip()
        if value:
            return value
    for key, value in node.attrib.items():
        if _local_xml_name(key) == target and value.strip():
            return value.strip()
    for child in list(node):
        if _local_xml_name(child.tag) == target:
            value = (child.text or "").strip()
            if value:
                return value
    if not prefer_node_text:
        value = (node.text or "").strip()
        if value:
            return value
    return None


def _xml_setting_value(node: ET.Element, name: str) -> str | None:
    """Read a caption setting from its attribute or named child element.

    Caption display text is not a setting value. In particular, never fall
    back to node.text for optional font/alignment settings: doing so turns
    ordinary caption text into a font name or numeric font size.
    """
    target = name.casefold()
    for key, value in node.attrib.items():
        if _local_xml_name(key) == target:
            return value.strip() or None
    for child in list(node):
        if _local_xml_name(child.tag) == target:
            value = (child.text or "").strip()
            if value:
                return value
    return None


def _parse_sign_text_caption_item(
    node: ET.Element,
    *,
    source_child_index: int = -1,
) -> SignTextCaptionItem:
    return SignTextCaptionItem(
        text=_xml_node_value(node, "Text", prefer_node_text=True) or "",
        font_name_rtl=_xml_setting_value(node, "fontNameRTL"),
        font_name_ltr=_xml_setting_value(node, "fontNameLTR"),
        font_style_rtl=_xml_setting_value(node, "fontStyleRTL"),
        font_style_ltr=_xml_setting_value(node, "fontStyleLTR"),
        font_size_rtl=_xml_setting_value(node, "fontSizeRTL"),
        font_size_ltr=_xml_setting_value(node, "fontSizeLTR"),
        align=_xml_setting_value(node, "Align"),
        valign=_xml_setting_value(node, "VAlign"),
        source_child_index=source_child_index,
    )


def _inspect_sign_text_fields(
    config: WordDocumentConfig,
    decoded_fields: Sequence[object],
) -> tuple[SignTextFieldMetadata, ...]:
    """Inventory signText children and explicit fieldId join candidates.

    Native GetCaptionItemFont passes two independent selectors to StrToAlign:
    the matched signText item index in EDX and the current path-list index in
    ECX. StrToAlign saves the former in EBX and the latter in [EBP-0x05]; the
    first selects the fieldId-matched signText item and the second selects a
    path-specific nested collection beneath it. Inside that collection,
    [EBP-0x0B] is the original child index while [EBP-0x0C] is the compacted
    non-empty TCaptionItem output index. Empty children advance the original
    index without advancing the compacted index. Therefore never derive
    source_child_index from segment_index or the compacted output index.
    The serialized XML parser still needs a verified mapping from its tree
    shape to the path-indexed interface collection; preserve all source slots
    and keep segment/Writer-target mapping fail-closed. Explicit fieldId
    matches remain metadata joins, not signer identity or Writer targets.
    """
    sources: list[tuple[str, str]] = []
    for index, attribute in enumerate(config.optional_attributes):
        if attribute.content_xml:
            label = attribute.attributes.get("id") or attribute.attributes.get("name") or str(index)
            sources.append((f"optional-attribute:{label}", attribute.content_xml))
    for index, xml_fragment in enumerate(config.extension_sections_xml):
        if xml_fragment:
            sources.append((f"extension:{index}", xml_fragment))

    image_field_indices: dict[str, list[int]] = {}
    for index, field in enumerate(decoded_fields):
        if not getattr(field, "is_image", False):
            continue
        attributes = getattr(field, "attributes", {})
        # Only the explicit same-document fieldId metadata may join a
        # signText node to an image field. Never synthesize identity from
        # SignOfSigner/SignOfSender Start-End technical field names.
        explicit_field_id = str(attributes.get("fieldId", "")).strip()
        if not explicit_field_id:
            continue
        image_field_indices.setdefault(explicit_field_id.casefold(), []).append(index)

    result: list[SignTextFieldMetadata] = []
    for source_id, xml_fragment in sources:
        try:
            root = ET.fromstring(xml_fragment)
        except ET.ParseError:
            continue
        parents = {
            child: parent
            for parent in root.iter()
            for child in list(parent)
        }
        for node in root.iter():
            if _local_xml_name(node.tag) != "signtext":
                continue
            parent = parents.get(node)
            if parent is not None and _local_xml_name(parent.tag) == "signtext":
                continue
            field_id = (
                node.attrib.get("fieldId")
                or node.attrib.get("value")
                or (node.text or "").strip()
            ).strip()
            if not field_id:
                continue
            # Preserve the signText node's direct children as raw path-slot
            # candidates. Native StrToAlign selects a signText node, then a
            # generated-path-indexed child node, then a further nested child
            # index. GetCaptionItems (0x004C2B20) consumes a TCaptionItem
            # record to build font state; it is not the XML enumerator.
            # Until the full nested XML accessor path is mapped, these parsed
            # direct-child slots are provisional metadata, not final captions.
            nested = [child for child in list(node) if isinstance(child.tag, str)]
            matches = tuple(
                image_field_indices.get(field_id.casefold(), ())
            )
            if not nested and not matches:
                continue
            parsed_items = tuple(
                _parse_sign_text_caption_item(
                    child,
                    source_child_index=child_index,
                )
                for child_index, child in enumerate(nested)
            )
            # Preserve original XML child slots independently from the
            # accepted signData path-list index. Native StrToAlign compacts
            # non-empty caption records; the exact per-invocation join from
            # its two index-like inputs to this child slot is not yet proven.
            caption_items = tuple(item for item in parsed_items if item.text)
            result.append(
                SignTextFieldMetadata(
                    field_id=field_id,
                    source_id=source_id,
                    occurrence_count=len(nested),
                    occurrence_text_lengths=tuple(
                        len(item.text) for item in parsed_items
                    ),
                    matching_image_field_indices=matches,
                    caption_items=caption_items,
                    caption_item_slots=parsed_items,
                )
            )
    return tuple(result)


def select_sign_text_caption_item_for_source_child(
    metadata: SignTextFieldMetadata,
    source_child_index: int,
) -> SignTextCaptionItem | None:
    """Select a provisional parsed direct-child slot by local index.

    This helper does not yet reproduce the full native StrToAlign selector
    chain. Native code uses a signText-item index, a compact generated-path
    index to select a nested collection, and a further child index within
    that collection. Do not treat this direct-child lookup as the final
    native source-child mapping or as a signer identity. Never derive either
    native selector from a staged segment ordinal.
    """
    if not isinstance(metadata, SignTextFieldMetadata):
        raise TypeError("invalid_sign_text_field_metadata")
    if type(source_child_index) is not int or source_child_index < 0:
        raise ValueError("invalid_source_child_index")
    if source_child_index >= len(metadata.caption_item_slots):
        return None
    item = metadata.caption_item_slots[source_child_index]
    if item.source_child_index != source_child_index:
        raise WriterAssetMappingError("sign_text_source_child_index_mismatch")
    return item if item.text else None


def inspect_word_assets(
    config: WordDocumentConfig,
    *,
    max_image_bytes: int = 20 * 1024 * 1024,
    max_total_image_bytes: int = 64 * 1024 * 1024,
    strict: bool = True,
) -> WordAssetInventory:
    """Decode image fields and preserve all observed signer slots 0..19.

    Empty image fields are retained as empty indices; they are not interpreted
    as a request to delete a pre-existing Writer graphic. Image bytes remain
    in memory only and must not be written to logs or evidence reports.
    """
    if not isinstance(config, WordDocumentConfig):
        raise TypeError("invalid_word_document_config")
    if type(max_image_bytes) is not int or max_image_bytes <= 0:
        raise ValueError("max_image_bytes_must_be_positive")
    if type(max_total_image_bytes) is not int or max_total_image_bytes <= 0:
        raise ValueError("max_total_image_bytes_must_be_positive")
    if not isinstance(strict, bool):
        raise TypeError("strict_must_be_boolean")

    decoded = decode_word_fields(config)
    sign_text_fields = _inspect_sign_text_fields(config, decoded)
    images: list[WordImageAsset] = []
    empty_indices: list[int] = []
    unresolved_external: list[tuple[int, str]] = []
    external_references: list[ExternalImageParameterReference] = []
    image_errors: list[WordImageAssetError] = []
    total_bytes = 0
    slots: dict[int, dict[str, str]] = {}

    for index, field in enumerate(decoded):
        signer_field = parse_indexed_signer_field(field.field_id)
        if signer_field is not None and signer_field.index <= _MAX_SIGNER_SLOT:
            slot = slots.setdefault(signer_field.index, {})
            family = signer_field.family
            if family in slot:
                raise WriterAssetMappingError("duplicate_signer_metadata_field")
            # Only signer text metadata is grouped into numeric slots.
            # Signature image twin IDs are deliberately not interpreted as
            # identity, even when their suffix resembles a signer index.
            slot[family] = _text_value(field)

        if field.is_image:
            mimetype = (field.mimetype or "").casefold()
            data = b""
            try:
                # A native image field may carry no inline bytes and instead
                # refer to an outer EditWord parameter (for example signData).
                if field.external_parameter and not field.value:
                    unresolved_external.append((index, field.external_parameter))
                    external_references.append(
                        ExternalImageParameterReference(
                            field_index=index,
                            field_id=field.field_id,
                            parameter_id=field.external_parameter,
                            separator=field.attributes.get("separator"),
                            concater=field.attributes.get("concater"),
                            concator=field.attributes.get("concator"),
                            encryption=field.encoding,
                            mimetype=field.mimetype,
                        )
                    )
                else:
                    if (field.encoding or "").casefold() != "base64":
                        raise WriterAssetMappingError("image_field_requires_base64")
                    if not isinstance(field.value, bytes):
                        raise WriterAssetMappingError("image_field_payload_not_binary")
                    data = field.value
                    if len(data) > max_image_bytes:
                        raise WriterAssetMappingError("image_field_size_exceeded")
                    total_bytes += len(data)
                    if total_bytes > max_total_image_bytes:
                        raise WriterAssetMappingError("total_image_payload_size_exceeded")
                    if not data:
                        empty_indices.append(index)
                mimetype = _resolve_image_mimetype(mimetype, data)
            except WriterAssetMappingError as exc:
                if strict:
                    raise
                image_errors.append(
                    WordImageAssetError(
                        field_index=index,
                        field_id=field.field_id,
                        error_code=str(exc),
                        payload_length_bytes=(
                            len(data) if data else
                            len(field.value.encode("utf-8", errors="replace"))
                            if isinstance(field.value, str) else 0
                        ),
                        payload_kind=_image_payload_kind(
                            data if data else
                            field.value.encode("utf-8", errors="replace")
                            if isinstance(field.value, str) else b""
                        ),
                    )
                )
                continue

            start_field_id, end_field_id = _split_image_field_pair(field.field_id)
            images.append(
                WordImageAsset(
                    field_index=index,
                    field_id=field.field_id,
                    mimetype=mimetype,
                    data=data,
                    external_parameter=field.external_parameter,
                    start_field_id=start_field_id,
                    end_field_id=end_field_id,
                )
            )

    signer_slots = tuple(
        SignerMetadataSlot(
            index=index,
            person=slots.get(index, {}).get("person", ""),
            department=slots.get(index, {}).get("department", ""),
            unit=slots.get(index, {}).get("unit", ""),
            index_unit=slots.get(index, {}).get("index_unit", ""),
            signature_number=slots.get(index, {}).get("signature_number", ""),
            behalf_name=slots.get(index, {}).get("behalf_name", ""),
            signature_image_field_index=None,
            present_families=tuple(
                family for family in _SIGNER_FAMILIES
                if family in slots.get(index, {})
            ),
            missing_families=tuple(
                family for family in _SIGNER_FAMILIES
                if family not in slots.get(index, {})
            ),
        )
        for index in range(_MAX_SIGNER_SLOT + 1)
    )
    return WordAssetInventory(
        images=tuple(images),
        signer_slots=signer_slots,
        signer_slot_count=len(slots),
        empty_image_field_indices=tuple(empty_indices),
        unresolved_external_parameter_fields=tuple(unresolved_external),
        external_image_parameters=tuple(external_references),
        image_errors=tuple(image_errors),
        sign_text_fields=sign_text_fields,
    )


def build_writer_graphic_updates(
    inventory: WordAssetInventory,
    target_names_by_field_index: Mapping[int, str],
) -> tuple[WriterGraphicUpdate, ...]:
    """Bind image fields to existing Writer graphic names using explicit input.

    The field index is used because duplicate XML field IDs are observed and
    therefore cannot safely act as unique keys. Missing targets are not guessed.
    """
    if not isinstance(inventory, WordAssetInventory):
        raise TypeError("invalid_word_asset_inventory")
    if not isinstance(target_names_by_field_index, Mapping):
        raise TypeError("graphic_target_map_must_be_mapping")

    assets_by_index = {asset.field_index: asset for asset in inventory.images}
    if len(assets_by_index) != len(inventory.images):
        raise WriterAssetMappingError("duplicate_image_field_index")
    unknown_indices = tuple(
        index for index in target_names_by_field_index if index not in assets_by_index
    )
    if unknown_indices:
        raise WriterAssetMappingError("graphic_target_references_unknown_field")
    targets = tuple(target_names_by_field_index.values())
    if any(not isinstance(name, str) or not name for name in targets):
        raise ValueError("graphic_target_name_required")
    if len(set(targets)) != len(targets):
        raise WriterAssetMappingError("duplicate_writer_graphic_target")

    updates: list[WriterGraphicUpdate] = []
    for field_index, target_name in target_names_by_field_index.items():
        asset = assets_by_index[field_index]
        if asset.is_empty:
            if asset.external_parameter:
                raise WriterAssetMappingError("external_image_parameter_unresolved")
            raise WriterAssetMappingError("empty_image_field_not_applied")
        _validate_writer_graphic_payload(asset.mimetype, asset.data)
        updates.append(
            WriterGraphicUpdate(
                field_index=field_index,
                field_id=asset.field_id,
                target_name=target_name,
                mimetype=asset.mimetype,
                data=asset.data,
            )
        )
    return tuple(updates)


def build_staged_writer_graphic_updates(
    staged_segments: Sequence[object],
    mapping_candidates: Sequence[object],
    inventory: WordAssetInventory,
) -> tuple[WriterGraphicUpdate, ...]:
    """Build candidate updates from a caller-supplied native-to-Writer crosswalk.

    Only a same-document graphic whose anchor offset exactly equals the
    corresponding Writer twin end-field offset is eligible. A merely
    inside-range candidate is diagnostic, not sufficient for mutation.
    The segment's original path contains raw decoded signData bytes; native
    Word rasterizes those bytes and caption metadata through ProcessWords before
    AddPicture. This helper therefore requires a distinct rasterized_path
    produced by the Linux rasterization stage and never reads the raw staging
    file as the final Writer image.
    Staged segment_index is a per-config-field accepted-path ordinal; it is
    not inherently a Writer twin occurrence index. Native Word currently
    inserts the TStringList in descending order, while Writer occurrence order
    is not proven to match it. Accordingly, this helper rejects more than one
    staged segment per field and accepts only the sole index-zero candidate.
    Even for one segment, exact native-to-Writer crosswalk proof is still
    required; the production adapter deliberately does not call this helper
    until that crosswalk is established.
    """
    if not isinstance(staged_segments, Sequence):
        raise TypeError("staged_signature_segments_must_be_sequence")
    if not isinstance(mapping_candidates, Sequence):
        raise TypeError("image_mapping_candidates_must_be_sequence")
    if not isinstance(inventory, WordAssetInventory):
        raise TypeError("invalid_word_asset_inventory")
    if not staged_segments:
        return ()

    # Native Word consumes one signData TStringList from last item to first,
    # inserting each InlineShape and a separator. Writer occurrence order is
    # not yet proven to correspond to accepted path ordinals. Until that
    # crosswalk is established, only a single segment per config field can be
    # considered; its sole occurrence is necessarily index zero.
    segment_counts: dict[int, int] = {}
    for segment in staged_segments:
        field_index = getattr(segment, "field_index", None)
        if type(field_index) is int:
            segment_counts[field_index] = segment_counts.get(field_index, 0) + 1
    if any(count > 1 for count in segment_counts.values()):
        raise WriterAssetMappingError(
            "signature_multi_segment_writer_crosswalk_unproven"
        )

    assets_by_index = {asset.field_index: asset for asset in inventory.images}
    if len(assets_by_index) != len(inventory.images):
        raise WriterAssetMappingError("duplicate_image_field_index")

    candidates_by_key: dict[tuple[int, int], list[object]] = {}
    for candidate in mapping_candidates:
        if getattr(candidate, "match_kind", None) != "twin_end_anchor_offset":
            continue
        field_index = getattr(candidate, "field_index", None)
        occurrence_index = getattr(candidate, "occurrence_index", None)
        if (
            type(field_index) is not int
            or type(occurrence_index) is not int
            or occurrence_index < 0
        ):
            continue
        candidates_by_key.setdefault(
            (field_index, occurrence_index), []
        ).append(candidate)

    staged_by_field: dict[int, set[int]] = {}
    updates: list[WriterGraphicUpdate] = []
    seen_targets: set[str] = set()
    for segment in staged_segments:
        field_index = getattr(segment, "field_index", None)
        field_id = getattr(segment, "field_id", None)
        parameter_id = getattr(segment, "parameter_id", None)
        occurrence_index = getattr(segment, "segment_index", None)
        path_value = getattr(segment, "path", None)
        rasterized_path_value = getattr(segment, "rasterized_path", None)
        if (
            type(field_index) is not int
            or type(occurrence_index) is not int
            or occurrence_index < 0
            or not isinstance(field_id, str)
            or not isinstance(parameter_id, str)
            or not isinstance(path_value, (str, Path))
        ):
            raise WriterAssetMappingError("invalid_staged_signature_segment")
        if occurrence_index != 0:
            raise WriterAssetMappingError(
                "signature_single_segment_occurrence_not_zero"
            )
        if (
            not isinstance(rasterized_path_value, (str, Path))
            or not str(rasterized_path_value)
        ):
            raise WriterAssetMappingError("signature_rasterized_output_required")
        rasterized_path = Path(rasterized_path_value)
        raw_path = Path(path_value)
        try:
            if rasterized_path.is_symlink() or not rasterized_path.is_file():
                raise WriterAssetMappingError(
                    "signature_rasterized_output_not_regular_file"
                )
            if rasterized_path.samefile(raw_path):
                raise WriterAssetMappingError(
                    "signature_rasterized_output_must_be_separate"
                )
        except OSError as exc:
            raise WriterAssetMappingError(
                "signature_rasterized_image_unavailable"
            ) from exc
        if parameter_id.casefold() != "signdata":
            raise WriterAssetMappingError("unexpected_staged_external_parameter")
        asset = assets_by_index.get(field_index)
        if asset is None or asset.field_id != field_id:
            raise WriterAssetMappingError("staged_signature_field_not_in_word_config")
        if (asset.external_parameter or "").casefold() != "signdata":
            raise WriterAssetMappingError("staged_signature_field_not_external_image")
        if not asset.end_field_id:
            raise WriterAssetMappingError("staged_signature_field_has_no_twin_end")

        candidate_matches = candidates_by_key.get(
            (field_index, occurrence_index), ()
        )
        if len(candidate_matches) != 1:
            raise WriterAssetMappingError("signature_twin_occurrence_not_unique")
        candidate = candidate_matches[0]
        if (
            getattr(candidate, "field_id", None) != field_id
            or getattr(candidate, "matched_member", None) != asset.end_field_id
            or getattr(candidate, "twin_start_field_index", None) is None
            or getattr(candidate, "twin_end_field_index", None) is None
        ):
            raise WriterAssetMappingError("signature_twin_candidate_mismatch")
        target_name = getattr(candidate, "writer_graphic_name", None)
        if not isinstance(target_name, str) or not target_name:
            raise WriterAssetMappingError("signature_graphic_target_missing")
        if target_name in seen_targets:
            raise WriterAssetMappingError("duplicate_writer_graphic_target")
        seen_targets.add(target_name)

        try:
            data = Path(rasterized_path_value).read_bytes()
        except OSError as exc:
            raise WriterAssetMappingError("signature_rasterized_image_unavailable") from exc
        # Native ProcessWords always writes the final picture with
        # TImageEnIO.SaveToFileJpeg; the source field's MIME describes the
        # incoming payload, not this rasterized output.
        mimetype = "image/jpeg"
        if not data.startswith(b"\xff\xd8\xff") or not data.endswith(b"\xff\xd9"):
            raise WriterAssetMappingError("signature_rasterized_output_not_jpeg")
        _validate_writer_graphic_payload(mimetype, data)
        updates.append(WriterGraphicUpdate(
            field_index=field_index,
            field_id=field_id,
            target_name=target_name,
            mimetype=mimetype,
            data=data,
            occurrence_index=occurrence_index,
        ))
        staged_by_field.setdefault(field_index, set()).add(occurrence_index)

    for field_index, occurrence_indices in staged_by_field.items():
        expected = set(range(len(occurrence_indices)))
        if occurrence_indices != expected:
            raise WriterAssetMappingError("signature_segment_occurrence_gap")
        matching_candidate_indices = {
            occurrence_index
            for candidate_field, occurrence_index in candidates_by_key
            if candidate_field == field_index
        }
        if matching_candidate_indices != occurrence_indices:
            raise WriterAssetMappingError("signature_twin_candidate_count_mismatch")

    update_keys = {(item.field_index, item.occurrence_index) for item in updates}
    if len(update_keys) != len(updates):
        raise WriterAssetMappingError("duplicate_signature_segment_occurrence")
    return tuple(sorted(updates, key=lambda item: (item.field_index, item.occurrence_index)))


def apply_writer_graphic_updates(
    document: object,
    updates: Sequence[WriterGraphicUpdate],
    asset_directory: Path,
) -> tuple[str, ...]:
    """Replace existing named Writer graphic objects without changing anchors.

    Image files are staged in a private session directory. Existing XGraphic
    values are captured for rollback; a readable GraphicURL is preferred when
    available, otherwise the XGraphic is restored. The caller owns the
    directory lifetime; the LibreOffice session workdir is an appropriate
    owner.
    """
    if not isinstance(updates, Sequence):
        raise TypeError("graphic_updates_must_be_sequence")
    if not updates:
        return ()
    if any(not isinstance(item, WriterGraphicUpdate) for item in updates):
        raise TypeError("invalid_writer_graphic_update")
    names = tuple(item.target_name for item in updates)
    if len(set(names)) != len(names):
        raise WriterAssetMappingError("duplicate_writer_graphic_target")
    occurrence_keys = {
        (item.field_index, item.occurrence_index) for item in updates
    }
    if len(occurrence_keys) != len(updates):
        raise WriterAssetMappingError("duplicate_signature_segment_occurrence")
    # Validate the complete batch before querying or mutating UNO objects.
    for item in updates:
        _validate_writer_graphic_payload(item.mimetype, item.data)

    try:
        container = document.getGraphicObjects()
        existing = set(str(name) for name in container.getElementNames())
        missing = tuple(name for name in names if name not in existing)
        if missing:
            raise KeyError("writer_graphic_object_not_found:" + ",".join(missing))
    except (KeyError, TypeError, ValueError):
        raise
    except Exception as exc:
        raise WriterAssetMappingError("writer_graphic_container_unavailable") from exc

    directory = Path(asset_directory)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    staged: list[tuple[object, object | None, str | None, str]] = []
    attempted: list[tuple[object, object | None, str | None]] = []
    try:
        for update in updates:
            extension = _IMAGE_EXTENSIONS.get(update.mimetype.casefold())
            if extension is None:
                raise WriterAssetMappingError("unsupported_writer_graphic_mimetype")
            path = directory / (
                f"emwat-image-{update.field_index}-{update.occurrence_index}{extension}"
            )
            path.write_bytes(update.data)
            url = path.resolve().as_uri()
            graphic = container.getByName(update.target_name)
            # Imported DOCX graphics expose GraphicURL as write-only in some
            # LibreOffice builds. Snapshot the XGraphic payload first; retain
            # the URL as a more exact rollback option when it is readable.
            try:
                previous_graphic = graphic.getPropertyValue("Graphic")
            except Exception:
                previous_graphic = None
            try:
                previous_url = str(graphic.getPropertyValue("GraphicURL"))
            except Exception:
                previous_url = None
            if previous_graphic is None and previous_url is None:
                raise WriterAssetMappingError("writer_graphic_snapshot_unavailable")
            staged.append((graphic, previous_graphic, previous_url, url))

        for graphic, previous_graphic, previous_url, url in staged:
            attempted.append((graphic, previous_graphic, previous_url))
            graphic.setPropertyValue("GraphicURL", url)
    except Exception as exc:
        rollback_failed = False
        for graphic, previous_graphic, previous_url in reversed(attempted):
            try:
                if previous_url is not None:
                    graphic.setPropertyValue("GraphicURL", previous_url)
                elif previous_graphic is not None:
                    graphic.setPropertyValue("Graphic", previous_graphic)
                else:
                    rollback_failed = True
            except Exception:
                rollback_failed = True
        if rollback_failed:
            raise WriterAssetMappingError(
                "writer_graphic_update_failed_and_rollback_incomplete"
            ) from exc
        if isinstance(exc, (KeyError, TypeError, ValueError, WriterAssetMappingError)):
            raise
        raise WriterAssetMappingError("writer_graphic_update_failed") from exc

    return names


__all__ = [
    "ExternalImageParameterReference",
    "SignerMetadataSlot",
    "SignTextCaptionItem",
    "SignTextFieldMetadata",
    "WordAssetInventory",
    "WordImageAsset",
    "WordImageAssetError",
    "WriterAssetMappingError",
    "WriterGraphicUpdate",
    "apply_writer_graphic_updates",
    "build_writer_graphic_updates",
    "build_staged_writer_graphic_updates",
    "inspect_word_assets",
]
