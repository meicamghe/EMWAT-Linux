"""Evidence-backed destination selection for native FillImageField.

This is a pure compatibility classifier. It does not write Writer fields or
infer a Writer target from a field name.
"""
from __future__ import annotations

from collections.abc import Iterable


_NATIVE_FIELD_RESULT_TEXT_IDS = frozenset({
    "Receivers",
    "ReceiverDeps",
    "ccReceivers",
    "ccReceiverDeps",
})


def native_fill_image_field_destination(
    field_id: str,
    custom_property_keys: Iterable[str],
) -> str:
    """Return the native Word destination branch for one FillImageField ID.

    The four recipient/CC IDs always use Field.Result.Text. Other IDs use
    CustomDocumentProperties[index] when the exact field ID is present in the
    runtime dictionary; otherwise they use Field.Result.Text.

    This classifies the native Word branch only. It does not identify the
    corresponding LibreOffice object or prove that a field is unlocked.
    """
    if not isinstance(field_id, str) or not field_id:
        raise ValueError("field_id_required")
    if isinstance(custom_property_keys, (str, bytes)):
        raise TypeError("custom_property_keys_must_be_iterable")
    try:
        keys = tuple(custom_property_keys)
    except TypeError as exc:
        raise TypeError("custom_property_keys_must_be_iterable") from exc
    if any(not isinstance(key, str) for key in keys):
        raise TypeError("custom_property_key_must_be_text")

    if field_id in _NATIVE_FIELD_RESULT_TEXT_IDS:
        return "field_result_text"
    if field_id in keys:
        return "custom_document_properties"
    return "field_result_text"


__all__ = ["native_fill_image_field_destination"]
