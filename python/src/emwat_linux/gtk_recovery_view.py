"""GTK 4 recovery picker view over the toolkit-neutral controller.

PyGObject is imported only when a window is built, so protocol, recovery,
and headless test processes do not need GTK installed.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from emwat_linux.recovery_store import RecoveryStoreError


def _format_timestamp(timestamp: float) -> str:
    """Format catalog timestamps without allowing extreme values to crash GTK."""
    try:
        return datetime.fromtimestamp(timestamp).astimezone().strftime("%Y-%m-%d %H:%M")
    except (OverflowError, OSError, ValueError):
        return "زمان نامعتبر"


def _restore_error_message(error: RecoveryStoreError) -> str:
    """Translate stable store error codes into actionable picker feedback."""
    messages = {
        "recovery_restore_destination_exists": (
            "فایل مقصد از قبل وجود دارد؛ نام دیگری انتخاب کنید."
        ),
        "recovery_restore_extension_mismatch": (
            "پسوند فایل مقصد با نوع سند بازیابی‌شده سازگار نیست."
        ),
        "recovery_restore_directory_missing": "پوشه مقصد وجود ندارد.",
    }
    return messages.get(
        str(error), "بازیابی انجام نشد. مقصد و نسخه انتخاب‌شده را بررسی کنید."
    )


def _show_error(Gtk: Any, parent: Any, message: str) -> None:
    dialog = Gtk.MessageDialog(
        transient_for=parent,
        modal=True,
        message_type=Gtk.MessageType.ERROR,
        buttons=Gtk.ButtonsType.CLOSE,
        text=message,
    )
    dialog.connect("response", lambda widget, _response: widget.destroy())
    dialog.show()


def build_recovery_picker(application: Any, controller: Any) -> Any:
    """Build a GTK 4 recovery window using RecoveryPickerController.

    The controller remains responsible for catalog validation, restore safety,
    and destructive-action authorization. This view never reads store paths or
    document contents.
    """
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gtk
    except (ImportError, ValueError) as exc:
        raise RuntimeError("GTK 4 and PyGObject are required for the desktop UI") from exc

    window = Gtk.ApplicationWindow(application=application)
    window.set_title("EMWAT — Recovery")
    window.set_default_size(680, 420)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    outer.set_margin_top(18)
    outer.set_margin_bottom(18)
    outer.set_margin_start(18)
    outer.set_margin_end(18)
    window.set_child(outer)

    heading = Gtk.Label(label="بازیابی اسناد")
    heading.set_xalign(0)
    outer.append(heading)

    explanation = Gtk.Label(
        label=(
            "این نسخه‌ها فقط کپی‌های بازیابی محلی هستند و جایگزین سند نهایی "
            "ثبت‌شده در الماس گام نیستند."
        )
    )
    explanation.set_xalign(0)
    explanation.set_wrap(True)
    explanation.add_css_class("dim-label")
    outer.append(explanation)

    status = Gtk.Label(label="")
    status.set_xalign(0)
    outer.append(status)

    scroller = Gtk.ScrolledWindow()
    scroller.set_vexpand(True)
    outer.append(scroller)

    listing = Gtk.ListBox()
    listing.set_selection_mode(Gtk.SelectionMode.SINGLE)
    scroller.set_child(listing)

    actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    outer.append(actions)
    refresh_button = Gtk.Button(label="بروزرسانی")
    restore_button = Gtk.Button(label="بازیابی…")
    discard_button = Gtk.Button(label="حذف نسخه پشتیبان…")
    actions.append(refresh_button)
    actions.append(restore_button)
    actions.append(discard_button)

    selected_session: str | None = None
    current_entries: tuple[Any, ...] = ()

    def selected_id() -> str | None:
        row = listing.get_selected_row()
        return row.get_name() if row is not None else None

    def update_actions() -> None:
        session_id = selected_id()
        selected = next(
            (entry for entry in current_entries if entry.session_id == session_id),
            None,
        )
        restore_button.set_sensitive(selected is not None)
        discard_button.set_sensitive(selected is not None and not getattr(selected, "active", False))

    def refresh(_button: Any = None, *, prefer_newest: bool = False) -> None:
        nonlocal selected_session, current_entries
        previous = None if prefer_newest else (selected_id() or selected_session)
        try:
            state = controller.state(previous)
        except Exception:
            status.set_text("خواندن فهرست بازیابی ناموفق بود.")
            _show_error(Gtk, window, "فهرست نسخه‌های بازیابی قابل خواندن نیست.")
            return

        child = listing.get_first_child()
        while child is not None:
            following = child.get_next_sibling()
            listing.remove(child)
            child = following

        selected_session = state.selected_session_id
        current_entries = state.entries
        for entry in state.entries:
            stamp = _format_timestamp(entry.updated_at)
            active_label = "  ·  در حال استفاده در Writer" if getattr(entry, "active", False) else ""
            details = (
                f"{entry.document_name}  ·  {entry.size_bytes:,} bytes  ·  "
                f"{stamp}{active_label}"
            )
            row = Gtk.ListBoxRow()
            label = Gtk.Label(label=details)
            label.set_xalign(0)
            label.set_margin_top(8)
            label.set_margin_bottom(8)
            label.set_margin_start(8)
            label.set_margin_end(8)
            row.set_child(label)
            row.set_name(entry.session_id)
            listing.append(row)
            if entry.session_id == selected_session:
                listing.select_row(row)

        status.set_text(
            "نسخه بازیابی موجود نیست." if state.is_empty
            else f"{len(state.entries)} نسخه بازیابی"
        )
        update_actions()

    def restore(_button: Any) -> None:
        session_id = selected_id()
        if session_id is None:
            update_actions()
            return
        try:
            state = controller.state(session_id)
        except Exception:
            _show_error(Gtk, window, "نسخه بازیابی انتخاب‌شده دیگر در دسترس نیست.")
            refresh()
            return
        entry = state.selected_entry
        if entry is None:
            refresh()
            return
        chooser = Gtk.FileChooserNative.new(
            "ذخیره سند بازیابی‌شده",
            window,
            Gtk.FileChooserAction.SAVE,
            "_ذخیره",
            "_لغو",
        )
        chooser.set_current_name(Path(entry.document_name).name or "recovered-document")
        def on_file_response(dialog: Any, response: Any) -> None:
            try:
                if response == Gtk.ResponseType.ACCEPT:
                    target = dialog.get_file()
                    destination = target.get_path() if target is not None else None
                    if not destination:
                        raise ValueError("invalid_restore_destination")
                    controller.restore(session_id, destination)
                    status.set_text("سند بازیابی شد.")
            except RecoveryStoreError as exc:
                _show_error(Gtk, window, _restore_error_message(exc))
            except Exception:
                _show_error(Gtk, window, "بازیابی انجام نشد. مقصد و نسخه انتخاب‌شده را بررسی کنید.")
            finally:
                dialog.destroy()
        chooser.connect("response", on_file_response)
        chooser.show()

    def discard(_button: Any) -> None:
        session_id = selected_id()
        if session_id is None:
            update_actions()
            return
        try:
            state = controller.state(session_id)
        except Exception:
            _show_error(Gtk, window, "نسخه بازیابی انتخاب‌شده دیگر در دسترس نیست.")
            refresh()
            return
        entry = state.selected_entry
        if entry is None:
            refresh()
            return
        if getattr(entry, "active", False):
            _show_error(Gtk, window, "این نسخه متعلق به سند باز در Writer است و تا بسته‌شدن آن قابل حذف نیست.")
            return
        dialog = Gtk.MessageDialog(
            transient_for=window,
            modal=True,
            message_type=Gtk.MessageType.WARNING,
            buttons=Gtk.ButtonsType.OK_CANCEL,
            text=f"نسخه بازیابی «{entry.document_name}» حذف شود؟",
        )
        def on_confirm(widget: Any, response: Any) -> None:
            try:
                if response == Gtk.ResponseType.OK:
                    controller.discard(session_id, confirmed=True)
                    refresh(prefer_newest=True)
            except Exception:
                _show_error(Gtk, window, "حذف نسخه بازیابی انجام نشد.")
            finally:
                widget.destroy()
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        dialog.connect("response", on_confirm)
        dialog.show()

    listing.connect("row-selected", lambda *_args: update_actions())
    refresh_button.connect("clicked", refresh)
    restore_button.connect("clicked", restore)
    discard_button.connect("clicked", discard)
    refresh()
    return window


__all__ = ["build_recovery_picker"]
