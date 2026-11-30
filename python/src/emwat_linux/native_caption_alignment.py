"""Evidence-bounded parser for native EMWAT caption alignment metadata.

The recovered native StrToAlign helper maps six words to byte values. These
values describe caption/image placement only; they are not Writer paragraph
alignment or text-direction settings. This module is diagnostic and is not
wired into document mutation.
"""
from __future__ import annotations

from enum import IntEnum


class CaptionAlignment(IntEnum):
    UNKNOWN = 0
    RIGHT = 1
    CENTER = 2
    LEFT = 3
    TOP = 4
    MIDDLE = 5
    BOTTOM = 6


_NATIVE_CAPTION_ALIGNMENT = {
    "right": CaptionAlignment.RIGHT,
    "center": CaptionAlignment.CENTER,
    "left": CaptionAlignment.LEFT,
    "top": CaptionAlignment.TOP,
    "middle": CaptionAlignment.MIDDLE,
    "bottom": CaptionAlignment.BOTTOM,
}


def parse_native_caption_alignment(value: object) -> CaptionAlignment:
    """Map a native caption alignment token to its recovered enum value.

    Matching is deliberately exact: the available disassembly note establishes
    the six tokens and fallback, but does not establish whitespace trimming or
    case normalization. Unknown and non-string values map to native zero.
    """
    if not isinstance(value, str):
        return CaptionAlignment.UNKNOWN
    return _NATIVE_CAPTION_ALIGNMENT.get(value, CaptionAlignment.UNKNOWN)


__all__ = ["CaptionAlignment", "parse_native_caption_alignment"]
