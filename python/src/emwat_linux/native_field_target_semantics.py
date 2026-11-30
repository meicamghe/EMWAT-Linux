"""Evidence-backed destination selection for the native FillImageField path.

This is a pure compatibility classifier only. It does not write Writer fields
or infer a Writer target from a Word field name.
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
    """Return the Word destination branch selected by native FillImageField.

    The four recipient/CC IDs bypass the TDocumentCProperty dictionary and use
    Field.Result.Text. Other IDs use CustomDocumentProperties[index] when the
    exact field ID is present in that dictionary; otherwise they use
    Field.Result.Text. This classifies the native branch, not whether a locked
    field accepts the write or which LibreOffice object should represent it.

    Exact key matching is deliberate: callers must not silently normalize
    identifiers or case until the dictionary comparer and fixture behavior
    are independently validated.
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
