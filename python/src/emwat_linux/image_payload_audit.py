"""Metadata-only validation of decoded inline EMWAT image fields.

This module checks container signatures and declared MIME types. It does not
write files, insert images into Writer, or expose image bytes in its results.
External-parameter fields (for example signData) remain unresolved here.
"""
from __future__ import annotations

from dataclasses import dataclass

from emwat_linux.word_fields import DecodedWordField


@dataclass(frozen=True)
class ImagePayloadAudit:
    field_id: str
    declared_mimetype: str | None
    detected_format: str | None
    byte_length: int
    status: str
    external_parameter: str | None


_SIGNATURES: tuple[tuple[str, tuple[bytes, ...]], ...] = (
    ("png", (b"\x89PNG\r\n\x1a\n",)),
    ("jpeg", (b"\xff\xd8\xff",)),
    ("gif", (b"GIF87a", b"GIF89a")),
    ("tiff", (b"II*\x00", b"MM\x00*")),
    ("bmp", (b"BM",)),
)
_FORMAT_MIME_TYPES = {
    "png": frozenset({"image/png"}),
    "jpeg": frozenset({"image/jpeg", "image/jpg"}),
    "gif": frozenset({"image/gif"}),
    "tiff": frozenset({"image/tiff", "image/x-tiff"}),
    "bmp": frozenset({"image/bmp", "image/x-ms-bmp"}),
}


def _detect_format(payload: bytes) -> str | None:
    for format_name, signatures in _SIGNATURES:
        if any(payload.startswith(signature) for signature in signatures):
            return format_name
    return None


def audit_inline_image_payloads(
    fields: tuple[DecodedWordField, ...] | list[DecodedWordField],
) -> tuple[ImagePayloadAudit, ...]:
    """Audit only fields explicitly marked with an image MIME type."""
    results: list[ImagePayloadAudit] = []
    for field in fields:
        mimetype = field.mimetype
        if not mimetype or not mimetype.casefold().startswith("image/"):
            continue

        if field.external_parameter:
            results.append(ImagePayloadAudit(
                field_id=field.field_id, declared_mimetype=mimetype,
                detected_format=None, byte_length=0,
                status="external_parameter",
                external_parameter=field.external_parameter,
            ))
            continue

        if isinstance(field.value, str):
            status = "empty" if not field.value else "not_binary"
            results.append(ImagePayloadAudit(
                field_id=field.field_id, declared_mimetype=mimetype,
                detected_format=None, byte_length=0, status=status,
                external_parameter=None,
            ))
            continue

        payload = field.value
        if not payload:
            results.append(ImagePayloadAudit(
                field_id=field.field_id, declared_mimetype=mimetype,
                detected_format=None, byte_length=0, status="empty",
                external_parameter=None,
            ))
            continue

        detected = _detect_format(payload)
        if detected is None:
            status = "unknown_signature"
        elif mimetype.casefold() == "image/*":
            status = "valid"
        elif mimetype.casefold() not in _FORMAT_MIME_TYPES.get(detected, frozenset()):
            status = "mimetype_mismatch"
        else:
            status = "valid"

        results.append(ImagePayloadAudit(
            field_id=field.field_id, declared_mimetype=mimetype,
            detected_format=detected, byte_length=len(payload),
            status=status, external_parameter=None,
        ))
    return tuple(results)


__all__ = ["ImagePayloadAudit", "audit_inline_image_payloads"]
