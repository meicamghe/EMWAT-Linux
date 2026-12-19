import unittest


class GtkDesktopRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import gi
            gi.require_version("Gtk", "4.0")
            from gi.repository import Gtk
        except (ImportError, ValueError):
            raise unittest.SkipTest("GTK 4 / PyGObject is not installed")

        from emwat_linux.gtk_desktop import create_desktop_application

        cls.Gtk = Gtk
        cls.application = create_desktop_application()
        cls.application.register(None)
        cls.application.activate()
        cls.main_window = cls.application.get_active_window()
        if cls.main_window is None:
            raise AssertionError("GTK application did not create its main window")
        cls.extra_windows = []

    @classmethod
    def tearDownClass(cls):
        for window in cls.extra_windows:
            window.close()
        cls.main_window.close()
        cls.application.quit()

    def test_application_creates_control_window(self):
        self.assertIsInstance(self.main_window, self.Gtk.ApplicationWindow)
        self.assertEqual(self.main_window.get_title(), "EMWAT Linux")

    def test_recovery_picker_selects_newest_metadata_row(self):
        from types import SimpleNamespace
        from emwat_linux.gtk_recovery_view import build_recovery_picker

        entry = SimpleNamespace(
            session_id="session-newest",
            document_name="letter.doc",
            size_bytes=128,
            updated_at=1_800_000_000.0,
        )
        state = SimpleNamespace(
            entries=(entry,),
            selected_session_id=entry.session_id,
            selected_entry=entry,
            is_empty=False,
        )
        controller = SimpleNamespace(state=lambda _selected=None: state)
        window = build_recovery_picker(self.application, controller)
        self.extra_windows.append(window)

        root = window.get_child()
        status = root.get_first_child().get_next_sibling().get_next_sibling()
        scroller = status.get_next_sibling()
        listing = scroller.get_child()
        # Gtk.ScrolledWindow may insert a Gtk.Viewport around a non-scrollable
        # child. Unwrap it rather than assuming get_child() is always ListBox.
        if isinstance(listing, self.Gtk.Viewport):
            listing = listing.get_child()
        self.assertIsInstance(listing, self.Gtk.ListBox)
        selected = listing.get_selected_row()
        self.assertIsNotNone(selected)
        self.assertEqual(selected.get_name(), "session-newest")
        actions = root.get_last_child()
        restore_button = actions.get_first_child().get_next_sibling()
        discard_button = restore_button.get_next_sibling()
        self.assertTrue(restore_button.get_sensitive())
        self.assertTrue(discard_button.get_sensitive())

    def test_recovery_picker_disables_discard_for_active_writer_session(self):
        from types import SimpleNamespace
        from emwat_linux.gtk_recovery_view import build_recovery_picker

        entry = SimpleNamespace(
            session_id="session-active",
            document_name="active-letter.doc",
            size_bytes=128,
            updated_at=1_800_000_000.0,
            active=True,
        )
        state = SimpleNamespace(
            entries=(entry,),
            selected_session_id=entry.session_id,
            selected_entry=entry,
            is_empty=False,
        )
        controller = SimpleNamespace(state=lambda _selected=None: state)
        window = build_recovery_picker(self.application, controller)
        self.extra_windows.append(window)

        actions = window.get_child().get_last_child()
        restore_button = actions.get_first_child().get_next_sibling()
        discard_button = restore_button.get_next_sibling()
        self.assertTrue(restore_button.get_sensitive())
        self.assertFalse(discard_button.get_sensitive())

    def test_z_main_window_can_reopen_while_recovery_window_is_open(self):
        self.assertTrue(self.extra_windows)
        self.main_window.close()
        self.application.activate()
        reopened = self.application.get_active_window()
        self.assertIsNotNone(reopened)
        self.assertEqual(reopened.get_title(), "EMWAT Linux")
        self.extra_windows.append(reopened)

    def test_recovery_picker_builds_with_empty_catalog(self):
        from types import SimpleNamespace
        from emwat_linux.gtk_recovery_view import build_recovery_picker

        state = SimpleNamespace(
            entries=(),
            selected_session_id=None,
            selected_entry=None,
            is_empty=True,
        )
        controller = SimpleNamespace(state=lambda _selected=None: state)
        window = build_recovery_picker(self.application, controller)
        self.extra_windows.append(window)
        self.assertEqual(window.get_title(), "EMWAT — Recovery")
        actions = window.get_child().get_last_child()
        restore_button = actions.get_first_child().get_next_sibling()
        discard_button = restore_button.get_next_sibling()
        self.assertFalse(restore_button.get_sensitive())
        self.assertFalse(discard_button.get_sensitive())
        window.present()


    @staticmethod
    def _walk_widgets(widget):
        yield widget
        child = widget.get_first_child()
        while child is not None:
            yield from GtkDesktopRuntimeTests._walk_widgets(child)
            child = child.get_next_sibling()

    def test_management_window_opens_recovery_picker(self):
        from types import SimpleNamespace
        import emwat_linux.gtk_desktop as gtk_desktop

        entry = SimpleNamespace(
            session_id="recoverable-session",
            document_name="letter.doc",
            size_bytes=256,
            updated_at=1_800_000_000.0,
        )
        state = SimpleNamespace(
            entries=(entry,),
            selected_session_id=entry.session_id,
            selected_entry=entry,
            is_empty=False,
        )
        controller = SimpleNamespace(state=lambda _selected=None: state)
        original_application_id = gtk_desktop.APPLICATION_ID
        gtk_desktop.APPLICATION_ID = "org.emwat.Linux.RecoveryLaunchTest"
        try:
            application = gtk_desktop.create_desktop_application(
                recovery_controller=controller,
                bridge_supervisor=None,
            )
        finally:
            gtk_desktop.APPLICATION_ID = original_application_id

        application.register(None)
        application.activate()
        window = application.get_active_window()
        self.extra_windows.append(window)
        self.addCleanup(application.quit)

        widgets = tuple(self._walk_widgets(window.get_child()))
        recovery_button = next(
            widget for widget in widgets
            if isinstance(widget, self.Gtk.Button)
            and widget.get_label() == "بازیابی اسناد…"
        )
        recovery_button.emit("clicked")
        recovery_windows = [
            item for item in application.get_windows()
            if item.get_title() == "EMWAT — Recovery"
        ]
        self.assertEqual(len(recovery_windows), 1)
        self.extra_windows.extend(recovery_windows)

    def test_bridge_controls_are_visible_but_disabled_without_supervisor(self):
        widgets = tuple(self._walk_widgets(self.main_window.get_child()))
        buttons = {
            widget.get_label(): widget
            for widget in widgets
            if isinstance(widget, self.Gtk.Button)
        }
        self.assertIn("شروع سرویس", buttons)
        self.assertIn("توقف سرویس", buttons)
        self.assertFalse(buttons["شروع سرویس"].get_sensitive())
        self.assertFalse(buttons["توقف سرویس"].get_sensitive())
        labels = [
            widget.get_text()
            for widget in widgets
            if isinstance(widget, self.Gtk.Label)
        ]
        self.assertTrue(
            any("پیکربندی نشده" in label for label in labels),
            labels,
        )

    def test_injected_bridge_supervisor_controls_run_off_gtk_thread(self):
        import threading
        import time
        from types import SimpleNamespace
        import emwat_linux.gtk_desktop as gtk_desktop

        class FakeSupervisor:
            def __init__(self):
                self._state = "idle"
                self._failure = None
                self.started = threading.Event()
                self.stopped = threading.Event()
                self.operation_threads = []

            @property
            def state(self):
                return SimpleNamespace(value=self._state)

            @property
            def failure(self):
                return self._failure

            def start(self):
                self.operation_threads.append(threading.current_thread())
                self._state = "running"
                self.started.set()

            def stop(self):
                self.operation_threads.append(threading.current_thread())
                self._state = "stopped"
                self.stopped.set()

        supervisor = FakeSupervisor()
        # The test fixture already owns the normal application ID. Give this
        # independent application a distinct D-Bus object path while keeping
        # the production application ID unchanged.
        original_application_id = gtk_desktop.APPLICATION_ID
        gtk_desktop.APPLICATION_ID = "org.emwat.Linux.BridgeControlTest"
        try:
            application = gtk_desktop.create_desktop_application(
                bridge_supervisor=supervisor
            )
        finally:
            gtk_desktop.APPLICATION_ID = original_application_id
        application.register(None)
        application.activate()
        window = application.get_active_window()
        self.extra_windows.append(window)
        self.addCleanup(application.quit)
        self.assertFalse(supervisor.started.is_set(), "window activation must not auto-start the Bridge")
        self.assertEqual(supervisor.state.value, "idle")

        from gi.repository import GLib
        main_context = GLib.MainContext.default()
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            while main_context.pending():
                main_context.iteration(False)
            if any(
                "idle" in item.get_text()
                for item in self._walk_widgets(window.get_child())
                if isinstance(item, self.Gtk.Label)
            ):
                break
            time.sleep(0.005)

        widgets = tuple(self._walk_widgets(window.get_child()))
        buttons = {
            widget.get_label(): widget
            for widget in widgets
            if isinstance(widget, self.Gtk.Button)
        }
        self.assertTrue(buttons["شروع سرویس"].get_sensitive())
        self.assertFalse(buttons["توقف سرویس"].get_sensitive())

        buttons["شروع سرویس"].emit("clicked")
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            while main_context.pending():
                main_context.iteration(False)
            if supervisor.started.is_set() and "running" in [
                item.get_text()
                for item in self._walk_widgets(window.get_child())
                if isinstance(item, self.Gtk.Label)
            ]:
                break
            time.sleep(0.005)
        self.assertTrue(supervisor.started.is_set(), "start operation did not run")
        self.assertTrue(supervisor.operation_threads)
        self.assertNotEqual(
            supervisor.operation_threads[0],
            threading.current_thread(),
            "supervisor operation blocked the GTK thread",
        )
        self.assertTrue(buttons["توقف سرویس"].get_sensitive())

        # Simulate an unexpected serving-thread exit without a button action.
        # The periodic GTK-main-context poll must surface it and retain Stop.
        supervisor._state = "failed"
        supervisor._failure = RuntimeError("simulated serve-loop exit")
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            while main_context.pending():
                main_context.iteration(False)
            labels = [
                item.get_text()
                for item in self._walk_widgets(window.get_child())
                if isinstance(item, self.Gtk.Label)
            ]
            if any("simulated serve-loop exit" in label for label in labels):
                break
            time.sleep(0.01)
        self.assertTrue(
            any("simulated serve-loop exit" in label for label in labels),
            labels,
        )
        self.assertTrue(buttons["توقف سرویس"].get_sensitive())

        buttons["توقف سرویس"].emit("clicked")
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            while main_context.pending():
                main_context.iteration(False)
            if supervisor.stopped.is_set() and "stopped" in [
                item.get_text()
                for item in self._walk_widgets(window.get_child())
                if isinstance(item, self.Gtk.Label)
            ]:
                break
            time.sleep(0.005)
        self.assertTrue(supervisor.stopped.is_set(), "stop operation did not run")
        self.assertTrue(buttons["شروع سرویس"].get_sensitive())
        window.close()


    def test_window_close_keeps_desktop_open_until_bridge_request_drains(self):
        import threading
        import time
        from types import SimpleNamespace
        from gi.repository import GLib
        import emwat_linux.gtk_desktop as gtk_desktop

        class FakeSupervisor:
            def __init__(self):
                self._state = "running"
                self._failure = None
                self.stop_entered = threading.Event()
                self.release_first_stop = threading.Event()
                self.stop_attempts = 0

            @property
            def state(self):
                return SimpleNamespace(value=self._state)

            @property
            def failure(self):
                return self._failure

            def stop(self):
                self.stop_attempts += 1
                if self.stop_attempts == 1:
                    self.stop_entered.set()
                    if not self.release_first_stop.wait(3):
                        raise TimeoutError("test_stop_release_timeout")
                    self._state = "failed"
                    self._failure = TimeoutError(
                        "bridge_request_workers_did_not_drain_before_timeout"
                    )
                    raise self._failure
                self._state = "stopped"
                self._failure = None

        supervisor = FakeSupervisor()
        original_application_id = gtk_desktop.APPLICATION_ID
        gtk_desktop.APPLICATION_ID = "org.emwat.Linux.WindowDrainTest"
        try:
            application = gtk_desktop.create_desktop_application(
                bridge_supervisor=supervisor
            )
        finally:
            gtk_desktop.APPLICATION_ID = original_application_id
        application.register(None)
        application.activate()
        window = application.get_active_window()
        self.extra_windows.append(window)
        self.addCleanup(application.quit)

        context = GLib.MainContext.default()
        window.close()
        self.assertTrue(supervisor.stop_entered.wait(2))
        self.assertTrue(window.get_visible(), "window must remain open during bridge drain")
        supervisor.release_first_stop.set()

        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            labels = [
                item.get_text()
                for item in self._walk_widgets(window.get_child())
                if isinstance(item, self.Gtk.Label)
            ]
            if any("توقف کامل نشد" in label for label in labels):
                break
            time.sleep(0.005)
        self.assertTrue(any("توقف کامل نشد" in label for label in labels), labels)
        self.assertTrue(window.get_visible())
        self.assertEqual(supervisor.stop_attempts, 1)

        window.close()
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            if not window.get_visible():
                break
            time.sleep(0.005)
        self.assertFalse(window.get_visible(), "window should close after successful drain")
        self.assertEqual(supervisor.stop_attempts, 2)
        self.assertEqual(supervisor.state.value, "stopped")


    def test_application_shutdown_waits_for_inflight_start_then_stops_bridge(self):
        import threading
        import time
        from types import SimpleNamespace
        import emwat_linux.gtk_desktop as gtk_desktop

        class FakeSupervisor:
            def __init__(self):
                self._state = "idle"
                self._failure = None
                self.started = threading.Event()
                self.release_start = threading.Event()
                self.stopped = threading.Event()
                self.operations = []

            @property
            def state(self):
                return SimpleNamespace(value=self._state)

            @property
            def failure(self):
                return self._failure

            def start(self):
                self.operations.append("start")
                self._state = "starting"
                self.started.set()
                if not self.release_start.wait(3.0):
                    raise TimeoutError("test_start_release_timed_out")
                self._state = "running"

            def stop(self):
                self.operations.append("stop")
                if self._state in ("running", "failed"):
                    self._state = "stopped"
                    self.stopped.set()

        supervisor = FakeSupervisor()
        original_application_id = gtk_desktop.APPLICATION_ID
        gtk_desktop.APPLICATION_ID = "org.emwat.Linux.ShutdownRaceTest"
        try:
            application = gtk_desktop.create_desktop_application(
                bridge_supervisor=supervisor
            )
        finally:
            gtk_desktop.APPLICATION_ID = original_application_id

        application.register(None)
        application.activate()
        window = application.get_active_window()
        self.extra_windows.append(window)
        self.addCleanup(application.quit)

        widgets = tuple(self._walk_widgets(window.get_child()))
        start_button = next(
            widget for widget in widgets
            if isinstance(widget, self.Gtk.Button)
            and widget.get_label() == "شروع سرویس"
        )
        start_button.emit("clicked")
        self.assertTrue(
            supervisor.started.wait(3.0),
            "bridge start worker did not enter the operation",
        )

        shutdown_finished = threading.Event()

        def emit_shutdown():
            application.emit("shutdown")
            shutdown_finished.set()

        shutdown_thread = threading.Thread(
            target=emit_shutdown,
            name="emwat-test-gtk-shutdown",
            daemon=True,
        )
        shutdown_thread.start()
        time.sleep(0.05)
        self.assertFalse(
            shutdown_finished.is_set(),
            "shutdown must wait for the in-flight start operation",
        )

        supervisor.release_start.set()
        shutdown_thread.join(timeout=3.0)
        self.assertFalse(shutdown_thread.is_alive(), "shutdown callback did not finish")
        self.assertTrue(shutdown_finished.is_set())
        self.assertTrue(supervisor.stopped.is_set())
        self.assertEqual(supervisor.operations, ["start", "stop"])
        self.assertEqual(supervisor.state.value, "stopped")


    def test_systemd_status_queries_run_off_gtk_main_context_without_overlapping(self):
        import threading
        import time
        from types import SimpleNamespace
        from gi.repository import GLib
        import emwat_linux.gtk_desktop as gtk_desktop

        class BlockingServiceController:
            def __init__(self):
                self.entered = threading.Event()
                self.release = threading.Event()
                self.calls = 0
                self.query_threads = []

            @property
            def state(self):
                self.calls += 1
                self.query_threads.append(threading.current_thread())
                self.entered.set()
                if not self.release.wait(3.0):
                    raise TimeoutError("test_status_query_release_timeout")
                return SimpleNamespace(value="running")

            @property
            def failure(self):
                return None

            def start(self):
                return None

            def stop(self):
                return None

        controller = BlockingServiceController()
        original_application_id = gtk_desktop.APPLICATION_ID
        gtk_desktop.APPLICATION_ID = "org.emwat.Linux.BackgroundStatusTest"
        try:
            application = gtk_desktop.create_desktop_application(
                bridge_supervisor=controller,
                stop_bridge_on_shutdown=False,
            )
        finally:
            gtk_desktop.APPLICATION_ID = original_application_id

        application.register(None)
        application.activate()
        window = application.get_active_window()
        self.extra_windows.append(window)
        self.addCleanup(application.quit)

        context = GLib.MainContext.default()
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline and not controller.entered.is_set():
            while context.pending():
                context.iteration(False)
            time.sleep(0.005)
        self.assertTrue(controller.entered.is_set(), "status query did not start")
        main_callback_ran = threading.Event()
        GLib.idle_add(
            lambda: main_callback_ran.set() or GLib.SOURCE_REMOVE
        )
        deadline = time.monotonic() + 0.5
        while time.monotonic() < deadline and not main_callback_ran.is_set():
            while context.pending():
                context.iteration(False)
            time.sleep(0.005)
        self.assertTrue(
            main_callback_ran.is_set(),
            "a blocking status query prevented the GTK main context from processing callbacks",
        )
        self.assertNotEqual(controller.query_threads[0], threading.current_thread())

        # Let the one-second periodic poll fire while the first query is still
        # blocked. It must not create another concurrent controller query.
        deadline = time.monotonic() + 1.2
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            time.sleep(0.005)
        self.assertEqual(controller.calls, 1, "overlapping status query was started")

        controller.release.set()
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            labels = [
                item.get_text()
                for item in self._walk_widgets(window.get_child())
                if isinstance(item, self.Gtk.Label)
            ]
            if any("running" in label for label in labels):
                break
            time.sleep(0.005)
        self.assertTrue(any("running" in label for label in labels), labels)
        window.close()

    def test_systemd_managed_bridge_controls_are_enabled_and_window_close_keeps_service_running(self):
        import time
        from types import SimpleNamespace
        import emwat_linux.gtk_desktop as gtk_desktop

        class ExternalServiceController:
            def __init__(self):
                self.state = SimpleNamespace(value="running")
                self.failure = None
                self.stop_calls = 0

            def start(self):
                self.state = SimpleNamespace(value="running")

            def stop(self):
                self.stop_calls += 1
                self.state = SimpleNamespace(value="stopped")

        controller = ExternalServiceController()
        original_application_id = gtk_desktop.APPLICATION_ID
        gtk_desktop.APPLICATION_ID = "org.emwat.Linux.SystemdControlTest"
        try:
            application = gtk_desktop.create_desktop_application(
                bridge_supervisor=controller,
                stop_bridge_on_shutdown=False,
            )
        finally:
            gtk_desktop.APPLICATION_ID = original_application_id

        application.register(None)
        application.activate()
        window = application.get_active_window()
        self.extra_windows.append(window)
        self.addCleanup(application.quit)

        widgets = tuple(self._walk_widgets(window.get_child()))
        buttons = {
            widget.get_label(): widget
            for widget in widgets
            if isinstance(widget, self.Gtk.Button)
        }
        from gi.repository import GLib
        context = GLib.MainContext.default()
        deadline = time.monotonic() + 3.0
        while time.monotonic() < deadline:
            while context.pending():
                context.iteration(False)
            if buttons["توقف سرویس"].get_sensitive():
                break
            time.sleep(0.005)
        self.assertFalse(
            buttons["شروع سرویس"].get_sensitive(),
            "Start is disabled while the healthy service is already running",
        )
        self.assertTrue(buttons["توقف سرویس"].get_sensitive())

        window.close()
        application.emit("shutdown")
        self.assertEqual(controller.stop_calls, 0)
        self.assertEqual(controller.state.value, "running")



if __name__ == "__main__":
    unittest.main()
