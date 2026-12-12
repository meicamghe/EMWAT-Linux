"""Writer text-field operations used by the native document bridge."""
from __future__ import annotations


class WriterFieldRefreshError(RuntimeError):
    """Raised when LibreOffice cannot refresh Writer text fields."""


class WriterTextRangeUpdateError(RuntimeError):
    """Raised when a batch of explicit Writer text ranges cannot be updated."""


def set_writer_text_ranges(
    updates: tuple[tuple[object, str], ...],
) -> None:
    """Set caller-supplied, non-overlapping UNO XTextRange objects with rollback compensation.

    Targets must be selected by a verified field mapping outside this helper.
    The helper preflights every range, snapshots its current string, then writes
    the batch. If a setter fails, it attempts reverse-order rollback; this is
    best-effort compensation, not a true UNO transaction. The caller must
    guarantee ranges do not overlap. It never searches the document or creates
    a target range.
    """
    if not isinstance(updates, tuple):
        raise TypeError("writer_text_range_updates_must_be_tuple")
    if not updates:
        return

    prepared: list[tuple[object, str, str]] = []
    seen_ranges: set[int] = set()
    for item in updates:
        if not isinstance(item, tuple) or len(item) != 2:
            raise TypeError("invalid_writer_text_range_update")
        target_range, value = item
        if target_range is None:
            raise ValueError("writer_text_range_required")
        if not isinstance(value, str):
            raise TypeError("writer_text_range_value_must_be_text")
        identity = id(target_range)
        if identity in seen_ranges:
            raise ValueError("duplicate_writer_text_range")
        seen_ranges.add(identity)
        get_string = getattr(target_range, "getString", None)
        set_string = getattr(target_range, "setString", None)
        if not callable(get_string) or not callable(set_string):
            raise TypeError("writer_text_range_interface_invalid")
        try:
            previous = get_string()
        except Exception as exc:
            raise WriterTextRangeUpdateError("writer_text_range_preflight_failed") from exc
        if not isinstance(previous, str):
            raise TypeError("writer_text_range_current_value_not_text")
        prepared.append((target_range, value, previous))

    attempted: list[tuple[object, str]] = []
    for target_range, value, previous in prepared:
        attempted.append((target_range, previous))
        try:
            target_range.setString(value)
        except Exception as exc:
            rollback_failed = False
            for attempted_range, old_value in reversed(attempted):
                try:
                    attempted_range.setString(old_value)
                except Exception:
                    rollback_failed = True
            if rollback_failed:
                raise WriterTextRangeUpdateError(
                    "writer_text_range_update_failed_and_rollback_incomplete"
                ) from exc
            raise WriterTextRangeUpdateError(
                "writer_text_range_update_failed_and_rolled_back"
            ) from exc


def refresh_writer_text_fields(document: object) -> None:
    """Refresh imported Word/Writer fields after document properties change.

    This updates displayed DOCPROPERTY results without reading their values.
    Call after a batch of custom-property updates rather than after each one.
    """
    try:
        document.getTextFields().refresh()
    except Exception as exc:
        raise WriterFieldRefreshError("writer_field_refresh_failed") from exc


__all__ = [
    "WriterFieldRefreshError",
    "WriterTextRangeUpdateError",
    "refresh_writer_text_fields",
    "set_writer_text_ranges",
]
