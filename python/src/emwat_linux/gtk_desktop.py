"""GTK 4 desktop shell for EMWAT Linux diagnostics, recovery, and bridge control.

The normal entry point injects the captured loopback deployment configuration.
Explicit operation discard remains fail-closed with a local 409 response; this
is a safety policy, not a claim of Windows wire compatibility.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import threading
from typing import Any, Sequence


APPLICATION_ID = "org.emwat.Linux"
BRIDGE_STATUS_POLL_SECONDS = 1



def _stop_bridge_supervisor_on_shutdown(bridge_supervisor: Any | None) -> None:
    """Stop an injected bridge before GTK exits, including after a failed run."""
    if bridge_supervisor is None:
        return
    state = bridge_supervisor.state
    if getattr(state, "value", state) in ("running", "failed"):
        bridge_supervisor.stop()


def create_default_recovery_controller() -> Any:
    """Connect the desktop picker to the default per-user recovery store."""
    from emwat_linux.recovery_controller import RecoveryPickerController
    from emwat_linux.recovery_service import RecoverySnapshotService
    from emwat_linux.recovery_store import RecoverySnapshotStore

    return RecoveryPickerController(
        RecoverySnapshotService(RecoverySnapshotStore())
    )


def create_desktop_application(
    *,
    recovery_controller: Any | None = None,
    bridge_supervisor: Any | None = None,
    auto_start_bridge: bool = False,
    stop_bridge_on_shutdown: bool = True,
) -> Any:
    """Create GTK with optional bridge control and explicit shutdown ownership."""
    if type(auto_start_bridge) is not bool:
        raise ValueError("auto_start_bridge must be a boolean")
    if type(stop_bridge_on_shutdown) is not bool:
        raise ValueError("stop_bridge_on_shutdown must be a boolean")
    if auto_start_bridge and bridge_supervisor is None:
        raise ValueError("auto_start_bridge_requires_bridge_supervisor")
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gio, Gtk
    except (ImportError, ValueError) as exc:
        raise RuntimeError(
            "GTK 4 and PyGObject are required; install python3-gi and gir1.2-gtk-4.0"
        ) from exc

    from emwat_linux.doctor import collect_checks

    application = Gtk.Application(
        application_id=APPLICATION_ID,
        flags=Gio.ApplicationFlags.NON_UNIQUE,
    )
    windows: dict[str, Any] = {"main": None, "recovery": None}
    bridge_operation_lock = threading.RLock()
    shutting_down = False
    close_worker_active = False
    close_approved = False

    def shutdown_bridge(_app: Any) -> None:
        nonlocal shutting_down
        if bridge_supervisor is None or not stop_bridge_on_shutdown:
            return
        # Serialize shutdown with button-triggered start/stop workers. Mark
        # shutdown first so a worker not yet scheduled cannot start afterward.
        with bridge_operation_lock:
            shutting_down = True
            _stop_bridge_supervisor_on_shutdown(bridge_supervisor)

    application.connect("shutdown", shutdown_bridge)

    def activate(app: Any) -> None:
        if windows["main"] is not None:
            windows["main"].present()
            return

        window = Gtk.ApplicationWindow(application=app)
        windows["main"] = window
        window_alive = True
        close_failure_visible = False
        window.set_title("EMWAT Linux")
        window.set_default_size(620, 460)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(20)
        root.set_margin_bottom(20)
        root.set_margin_start(20)
        root.set_margin_end(20)
        window.set_child(root)

        title = Gtk.Label(label="EMWAT — کنترل و عیب‌یابی")
        title.set_xalign(0)
        title.add_css_class("title-1")
        root.append(title)

        description = Gtk.Label(
            label="پل محلی الماس گام و LibreOffice Writer برای Linux"
        )
        description.set_xalign(0)
        description.set_wrap(True)
        root.append(description)

        heading = Gtk.Label(label="وضعیت وابستگی‌های سیستم")
        heading.set_xalign(0)
        heading.add_css_class("heading")
        root.append(heading)

        checks_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        root.append(checks_box)
        checks = collect_checks()
        for check in checks:
            if check.available:
                state = "آماده"
            elif check.required:
                state = "نیازمند نصب"
            else:
                state = "اختیاری / نصب‌نشده"
            line = Gtk.Label(label=f"{state} — {check.name}: {check.detail}")
            line.set_xalign(0)
            line.set_wrap(True)
            checks_box.append(line)

        missing = [item.name for item in checks if item.required and not item.available]
        summary = Gtk.Label(
            label=(
                "وابستگی‌های اصلی نصب هستند."
                if not missing
                else "برای اجرای هسته، وابستگی‌های ضروری بالا را نصب کنید."
            )
        )
        summary.set_xalign(0)
        summary.set_wrap(True)
        root.append(summary)

        device_heading = Gtk.Label(label="مدیریت چاپگر و اسکنر")
        device_heading.set_xalign(0)
        device_heading.add_css_class("heading")
        root.append(device_heading)

        device_actions = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=8
        )
        root.append(device_actions)
        printer_button = Gtk.Button(label="مدیریت چاپگرها")
        scanner_button = Gtk.Button(label="اسکن سند")
        device_actions.append(printer_button)
        device_actions.append(scanner_button)
        printer_command = shutil.which("system-config-printer")
        scanner_command = shutil.which("simple-scan")
        printer_button.set_sensitive(printer_command is not None)
        scanner_button.set_sensitive(scanner_command is not None)
        device_status = Gtk.Label(
            label=(
                "مدیریت چاپگر با CUPS و اسکن با SANE انجام می‌شود؛ "
                "برای بعضی دستگاه‌ها ممکن است درایور سازنده لازم باشد."
            )
        )
        device_status.set_xalign(0)
        device_status.set_wrap(True)
        root.append(device_status)

        def launch_device_tool(command: str | None, tool_name: str) -> None:
            if command is None:
                device_status.set_text(f"ابزار {tool_name} نصب نیست.")
                return
            try:
                subprocess.Popen(
                    [command],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                device_status.set_text(f"ابزار {tool_name} اجرا شد.")
            except OSError as exc:
                device_status.set_text(f"اجرای {tool_name} ناموفق بود: {exc}")

        printer_button.connect(
            "clicked",
            lambda _button: launch_device_tool(printer_command, "مدیریت چاپگر"),
        )
        scanner_button.connect(
            "clicked",
            lambda _button: launch_device_tool(scanner_command, "اسکنر"),
        )

        bridge_heading = Gtk.Label(label="سرویس ارتباط با الماس گام")
        bridge_heading.set_xalign(0)
        bridge_heading.add_css_class("heading")
        root.append(bridge_heading)

        bridge_status = Gtk.Label(
            label=(
                "وضعیت: در حال بررسی سرویس…"
                if bridge_supervisor is not None
                else "وضعیت: مدیریت‌شده توسط systemd؛ برای جزئیات emwat-linux-doctor را اجرا کنید"
            )
        )
        bridge_status.set_xalign(0)
        bridge_status.set_wrap(True)
        root.append(bridge_status)

        bridge_actions = Gtk.Box(
            orientation=Gtk.Orientation.HORIZONTAL, spacing=8
        )
        root.append(bridge_actions)
        bridge_start = Gtk.Button(label="شروع سرویس")
        bridge_stop = Gtk.Button(label="توقف سرویس")
        bridge_actions.append(bridge_start)
        bridge_actions.append(bridge_stop)
        # A controller query can involve systemd and HTTP timeouts. Never
        # perform it while constructing or updating GTK widgets.
        bridge_start.set_sensitive(False)
        bridge_stop.set_sensitive(False)

        if bridge_supervisor is not None:
            from gi.repository import GLib

            status_poll_lock = threading.Lock()
            status_poll_active = False

            def apply_bridge_snapshot(state_value: str, failure: Any) -> bool:
                nonlocal status_poll_active
                with status_poll_lock:
                    status_poll_active = False
                if not window_alive or close_failure_visible:
                    return GLib.SOURCE_REMOVE
                bridge_status.set_text(
                    f"وضعیت: {state_value}"
                    + (f" — خطا: {failure}" if failure is not None else "")
                )
                busy = state_value in ("starting", "stopping")
                bridge_start.set_sensitive(
                    not busy and state_value in ("idle", "stopped", "failed")
                )
                bridge_stop.set_sensitive(
                    not busy and state_value in ("running", "failed")
                )
                return GLib.SOURCE_REMOVE

            def refresh_bridge_controls() -> bool:
                nonlocal status_poll_active
                if not window_alive or close_failure_visible:
                    return GLib.SOURCE_REMOVE
                with status_poll_lock:
                    if status_poll_active:
                        return GLib.SOURCE_REMOVE
                    status_poll_active = True

                def query_status() -> None:
                    try:
                        state = bridge_supervisor.state
                        state_value = str(getattr(state, "value", state))
                        failure = bridge_supervisor.failure
                    except BaseException as exc:
                        state_value = "failed"
                        failure = f"service_status_query_failed:{type(exc).__name__}"
                    GLib.idle_add(apply_bridge_snapshot, state_value, failure)

                threading.Thread(
                    target=query_status,
                    name="emwat-bridge-status-query",
                    daemon=True,
                ).start()
                return GLib.SOURCE_REMOVE

            def poll_bridge_state() -> bool:
                if not window_alive:
                    return GLib.SOURCE_REMOVE
                refresh_bridge_controls()
                return GLib.SOURCE_CONTINUE

            # The GTK main context only schedules status work. systemctl and
            # health HTTP queries run in one bounded background worker at a time.
            GLib.idle_add(refresh_bridge_controls)
            GLib.timeout_add_seconds(BRIDGE_STATUS_POLL_SECONDS, poll_bridge_state)

            def run_bridge_operation(operation: Any) -> None:
                nonlocal close_failure_visible
                close_failure_visible = False
                bridge_start.set_sensitive(False)
                bridge_stop.set_sensitive(False)
                bridge_status.set_text("وضعیت: عملیات سرویس در حال اجراست…")

                def worker() -> None:
                    try:
                        with bridge_operation_lock:
                            if shutting_down:
                                return
                            operation()
                    except BaseException:
                        # The controller retains the authoritative failure.
                        pass
                    GLib.idle_add(refresh_bridge_controls)

                threading.Thread(
                    target=worker,
                    name="emwat-bridge-ui-operation",
                    daemon=True,
                ).start()

            bridge_start.connect(
                "clicked", lambda _button: run_bridge_operation(bridge_supervisor.start)
            )
            bridge_stop.connect(
                "clicked", lambda _button: run_bridge_operation(bridge_supervisor.stop)
            )

            def request_window_close(_window: Any) -> bool:
                nonlocal close_worker_active, close_approved, shutting_down
                nonlocal close_failure_visible, window_alive
                if close_approved:
                    window_alive = False
                    windows["main"] = None
                    return False
                if close_worker_active:
                    return True

                close_worker_active = True
                close_failure_visible = False
                bridge_start.set_sensitive(False)
                bridge_stop.set_sensitive(False)
                bridge_status.set_text(
                    "در حال بررسی/توقف سرویس؛ اگر سندی در Writer باز باشد، "
                    "بسته‌شدن سرویس تا پایان کار سند منتظر می‌ماند…"
                )

                def stop_before_close() -> None:
                    nonlocal shutting_down
                    failure: BaseException | None = None
                    current_state_value = "failed"
                    current_failure: Any = None
                    try:
                        # All potentially blocking controller reads and stop
                        # operations stay off the GTK main context.
                        with bridge_operation_lock:
                            shutting_down = True
                            state = bridge_supervisor.state
                            state_value = str(getattr(state, "value", state))
                            if state_value not in ("idle", "stopped"):
                                bridge_supervisor.stop()
                            state_after = bridge_supervisor.state
                            current_state_value = str(
                                getattr(state_after, "value", state_after)
                            )
                            current_failure = bridge_supervisor.failure
                            if current_state_value not in ("idle", "stopped"):
                                shutting_down = False
                    except BaseException as exc:
                        failure = exc
                        with bridge_operation_lock:
                            shutting_down = False
                        try:
                            state_after = bridge_supervisor.state
                            current_state_value = str(
                                getattr(state_after, "value", state_after)
                            )
                            current_failure = bridge_supervisor.failure
                        except BaseException:
                            current_state_value = "failed"

                    def finish_close() -> bool:
                        nonlocal close_worker_active, close_approved, close_failure_visible
                        close_worker_active = False
                        if (
                            failure is None
                            and current_state_value in ("idle", "stopped")
                        ):
                            close_approved = True
                            window.close()
                        else:
                            apply_bridge_snapshot(
                                current_state_value, current_failure or failure
                            )
                            close_failure_visible = True
                            bridge_status.set_text(
                                "توقف کامل نشد؛ اگر سند Writer باز است آن را ببندید، "
                                "سپس دوباره پنجره را ببندید. "
                                + f"جزئیات: {current_failure or failure or 'service_not_stopped'}"
                            )
                        return GLib.SOURCE_REMOVE

                    GLib.idle_add(finish_close)

                threading.Thread(
                    target=stop_before_close,
                    name="emwat-bridge-window-close",
                    daemon=False,
                ).start()
                return True

            if stop_bridge_on_shutdown:
                window.connect("close-request", request_window_close)
            else:
                def close_without_stopping(*_args: Any) -> bool:
                    nonlocal window_alive
                    window_alive = False
                    windows["main"] = None
                    return False

                window.connect("close-request", close_without_stopping)
        else:
            def close_without_controller(*_args: Any) -> bool:
                nonlocal window_alive
                window_alive = False
                windows["main"] = None
                return False

            window.connect("close-request", close_without_controller)

        if recovery_controller is None:
            recovery = Gtk.Button(label="بازیابی اسناد — هنوز پیکربندی نشده")
            recovery.set_sensitive(False)
        else:
            recovery = Gtk.Button(label="بازیابی اسناد…")

            def open_recovery(_button: Any) -> None:
                current = windows["recovery"]
                if current is None:
                    from emwat_linux.gtk_recovery_view import build_recovery_picker

                    current = build_recovery_picker(app, recovery_controller)
                    windows["recovery"] = current
                    current.connect(
                        "close-request",
                        lambda *_args: windows.__setitem__("recovery", None) or False,
                    )
                current.present()

            recovery.connect("clicked", open_recovery)
        root.append(recovery)

        note = Gtk.Label(
            label=(
                "Bridge فقط روی 127.0.0.1:1984 و با Origin ثبت‌شده الماس گام اجرا می‌شود. "
                "Discard صریح تا زمان بازیابی پاسخ ویندوز با خطای محلی 409 متوقف می‌شود."
                if bridge_supervisor is not None
                else "سرویس پس‌زمینه توسط systemd مدیریت می‌شود؛ بستن این پنجره سرویس را متوقف نمی‌کند."
            )
        )
        note.set_xalign(0)
        note.set_wrap(True)
        note.add_css_class("dim-label")
        root.append(note)

        window.present()
        if auto_start_bridge and bridge_supervisor is not None and not missing:
            run_bridge_operation(bridge_supervisor.start)

    application.connect("activate", activate)
    return application


def main(argv: Sequence[str] | None = None) -> int:
    """Launch GTK management for the installed per-user systemd bridge."""
    parser = argparse.ArgumentParser(
        prog="emwat-linux",
        description="Open EMWAT Linux diagnostics and recovery controls.",
    )
    parser.parse_args(argv)
    # The headless bridge is owned by emwat-linux-bridge.service. The GTK process
    # controls that unit but must never create a second listener or stop it
    # merely because the management window closes.
    from emwat_linux.systemd_user_service import (
        create_default_systemd_user_service_controller,
    )

    application = create_desktop_application(
        recovery_controller=create_default_recovery_controller(),
        bridge_supervisor=create_default_systemd_user_service_controller(),
        auto_start_bridge=False,
        stop_bridge_on_shutdown=False,
    )
    return int(application.run([]))


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = ["APPLICATION_ID", "create_desktop_application", "main"]
