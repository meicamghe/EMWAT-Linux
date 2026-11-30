"""Exact native MIME gate used by the recovered AddImagesToDoc branch.

The native code compares the supplied string to the literal "image/*" using
System.SysUtils.CompareText. This is a case-insensitive exact comparison, not
a MIME wildcard/prefix matcher. Keep this helper separate from generic MIME
family classification and do not wire it to insertion without fixture proof.
"""
from __future__ import annotations


_NATIVE_IMAGE_SENTINEL = "image/*"


def native_add_images_gate_matches(mimetype: object) -> bool:
    """Return whether a value equals the native image sentinel, case-insensitively."""
    return isinstance(mimetype, str) and mimetype.casefold() == _NATIVE_IMAGE_SENTINEL


__all__ = ["native_add_images_gate_matches"]
