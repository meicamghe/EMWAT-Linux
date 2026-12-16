"""Strict Writer custom-document-property updates for mapped EMWAT fields.

The caller must supply verified property names. This module never creates
properties implicitly and captures old values to compensate partial updates.
"""
from __future__ import annotations

from collections.abc import Mapping

from emwat_linux.writer_fields import refresh_writer_text_fields


class WriterPropertyUpdateError(RuntimeError):
    """Raised when a mapped Writer custom property cannot be updated."""


def set_custom_document_properties(
    document: object,
    updates: Mapping[str, str],
) -> None:
    """Update a batch of existing string properties after validating all names.

    Every property name is checked before the first mutation, so an unknown
    mapping cannot leave an otherwise valid prefix of the batch applied.
    """
    if not isinstance(updates, Mapping):
        raise TypeError("custom_property_updates_must_be_mapping")
    items = tuple(updates.items())
    if not items:
        return

    for property_name, value in items:
        if not isinstance(property_name, str) or not property_name:
            raise ValueError("custom_property_name_required")
        if not isinstance(value, str):
            raise TypeError("custom_property_value_must_be_text")

    try:
        properties = document.getDocumentProperties().getUserDefinedProperties()
        info = properties.getPropertySetInfo()
        missing = tuple(
            name for name, _value in items if not info.hasPropertyByName(name)
        )
        if missing:
            raise KeyError("custom_property_not_found:" + ",".join(missing))

        # Capture previous values before the first mutation. UNO has no
        # transaction primitive for user-defined properties, so compensate
        # all attempted entries if a setter fails.
        previous = tuple(
            (name, properties.getPropertyValue(name)) for name, _value in items
        )
        attempted: list[str] = []
        for property_name, value in items:
            # Include the currently failing setter in compensation: an UNO
            # implementation may mutate before surfacing an exception.
            attempted.append(property_name)
            try:
                properties.setPropertyValue(property_name, value)
            except Exception as exc:
                rollback_failed = False
                previous_by_name = dict(previous)
                for attempted_name in reversed(attempted):
                    try:
                        properties.setPropertyValue(
                            attempted_name, previous_by_name[attempted_name]
                        )
                    except Exception:
                        rollback_failed = True
                if rollback_failed:
                    raise WriterPropertyUpdateError(
                        "custom_property_update_failed_and_rollback_incomplete"
                    ) from exc
                raise WriterPropertyUpdateError(
                    f"custom_property_update_failed:{property_name}"
                ) from exc
    except (KeyError, TypeError, ValueError, WriterPropertyUpdateError):
        raise
    except Exception as exc:
        raise WriterPropertyUpdateError("custom_property_batch_update_failed") from exc


def set_custom_document_properties_and_refresh(
    document: object,
    updates: Mapping[str, str],
) -> None:
    """Apply existing custom properties and refresh fields as one compensated batch."""
    if not isinstance(updates, Mapping):
        raise TypeError("custom_property_updates_must_be_mapping")
    items = tuple(updates.items())
    if not items:
        return
    try:
        properties = document.getDocumentProperties().getUserDefinedProperties()
        previous = tuple(
            (name, properties.getPropertyValue(name)) for name, _value in items
        )
    except Exception as exc:
        raise WriterPropertyUpdateError("custom_property_refresh_preflight_failed") from exc

    set_custom_document_properties(document, updates)
    try:
        refresh_writer_text_fields(document)
    except Exception as exc:
        rollback_failed = False
        for name, old_value in reversed(previous):
            try:
                properties.setPropertyValue(name, old_value)
            except Exception:
                rollback_failed = True
        if not rollback_failed:
            try:
                refresh_writer_text_fields(document)
            except Exception:
                rollback_failed = True
        if rollback_failed:
            raise WriterPropertyUpdateError(
                "custom_property_refresh_failed_and_rollback_incomplete"
            ) from exc
        raise WriterPropertyUpdateError(
            "custom_property_refresh_failed_and_rolled_back"
        ) from exc



def set_verified_docinfo_custom_fields_and_refresh(
    document: object,
    updates: Mapping[str, str],
) -> None:
    """Update exact properties referenced by verified DocInfo.Custom fields.

    The caller must derive every name from a uniquely matched Writer
    com.sun.star.text.TextField.DocInfo.Custom field. Missing user-defined
    properties may be created because the exact field's Name proves the
    property binding. Updating the property and refreshing Writer preserves
    the field object; replacing its anchor text with XTextRange.setString
    destroys the field target needed by later Almas requests.
    """
    if not isinstance(updates, Mapping):
        raise TypeError("verified_docinfo_updates_must_be_mapping")
    items = tuple(updates.items())
    if not items:
        return
    for name, value in items:
        if not isinstance(name, str) or not name or name.strip() != name:
            raise ValueError("verified_docinfo_property_name_invalid")
        if not isinstance(value, str):
            raise TypeError("verified_docinfo_property_value_must_be_text")
    if len({name.casefold() for name, _ in items}) != len(items):
        raise ValueError("verified_docinfo_property_names_ambiguous")

    try:
        properties = document.getDocumentProperties().getUserDefinedProperties()
        info = properties.getPropertySetInfo()
        missing = tuple(
            name for name, _value in items if not info.hasPropertyByName(name)
        )
        previous: dict[str, str] = {}
        for name, _value in items:
            if name in missing:
                continue
            old_value = properties.getPropertyValue(name)
            if not isinstance(old_value, str):
                raise WriterPropertyUpdateError(
                    "verified_docinfo_property_type_mismatch"
                )
            previous[name] = old_value
    except WriterPropertyUpdateError:
        raise
    except Exception as exc:
        raise WriterPropertyUpdateError(
            "verified_docinfo_property_preflight_failed"
        ) from exc

    add_property = getattr(properties, "addProperty", None)
    remove_property = getattr(properties, "removeProperty", None)
    if missing and (not callable(add_property) or not callable(remove_property)):
        raise WriterPropertyUpdateError(
            "verified_docinfo_property_creation_unsupported"
        )

    attempted_existing: list[str] = []
    attempted_new: list[str] = []
    try:
        for name, value in items:
            if name in missing:
                attempted_new.append(name)
                add_property(name, 0, value)
            else:
                attempted_existing.append(name)
                properties.setPropertyValue(name, value)
        refresh_writer_text_fields(document)
        for name, value in items:
            if properties.getPropertyValue(name) != value:
                raise WriterPropertyUpdateError(
                    "verified_docinfo_property_value_not_applied"
                )
    except Exception as exc:
        rollback_failed = False
        for name in reversed(attempted_existing):
            try:
                properties.setPropertyValue(name, previous[name])
            except Exception:
                rollback_failed = True
        for name in reversed(attempted_new):
            try:
                if properties.getPropertySetInfo().hasPropertyByName(name):
                    remove_property(name)
            except Exception:
                rollback_failed = True
        try:
            refresh_writer_text_fields(document)
        except Exception:
            rollback_failed = True
        if rollback_failed:
            raise WriterPropertyUpdateError(
                "verified_docinfo_update_failed_and_rollback_incomplete"
            ) from exc
        if isinstance(exc, WriterPropertyUpdateError):
            raise
        raise WriterPropertyUpdateError(
            "verified_docinfo_update_failed_and_rolled_back"
        ) from exc


def set_custom_document_property(
    document: object,
    property_name: str,
    value: object,
) -> None:
    """Set one existing user-defined document property by its exact name."""
    if not isinstance(value, str):
        raise TypeError("custom_property_value_must_be_text")
    set_custom_document_properties(document, {property_name: value})


__all__ = [
    "WriterPropertyUpdateError",
    "set_custom_document_properties",
    "set_custom_document_properties_and_refresh",
    "set_custom_document_property",
    "set_verified_docinfo_custom_fields_and_refresh",
]
