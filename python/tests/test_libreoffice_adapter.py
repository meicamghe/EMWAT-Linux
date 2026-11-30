import os
import tempfile
import unittest
from unittest.mock import patch
from threading import Event, Lock
from pathlib import Path
from types import SimpleNamespace

from emwat_linux.libreoffice_adapter import (
    _CFB_SIGNATURE,
    LibreOfficeAdapter,
    _DocumentCloseListener,
    _ModifyListener,
    _default_user_profile_path,
    _ensure_document_window_visible,
    _DocumentEventListener,
    _file_url,
    _running_libreoffice_pids,
    _source_extension,
    _stop_process,
)


class FakeProperty:
    def __init__(self):
        self.Name = ""
        self.Value = None


class FakeUno:
    @staticmethod
    def createUnoStruct(_name):
        return FakeProperty()


def fake_snapshot_properties():
    filter_name = FakeProperty()
    filter_name.Name = "FilterName"
    filter_name.Value = "MS Word 97"
    overwrite = FakeProperty()
    overwrite.Name = "Overwrite"
    overwrite.Value = True
    return (filter_name, overwrite)


class FakeDocument:
    def __init__(self, *, fail=False):
        self.calls = []
        self.fail = fail

    def storeToURL(self, url, properties):
        if self.fail:
            raise RuntimeError("synthetic export error")
        self.calls.append((url, [(p.Name, p.Value) for p in properties]))


class FakeProcess:
    def __init__(self):
        self.returncode = None
        self.terminated = False
        self.killed = False
        self.wait_calls = []

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True

    def kill(self):
        self.killed = True

    def wait(self, timeout=None):
        self.wait_calls.append(timeout)
        if not self.killed:
            import subprocess
            raise subprocess.TimeoutExpired("soffice", timeout)
        self.returncode = -9
        return self.returncode

class FakeSharedDocument(FakeDocument):
    def __init__(self):
        super().__init__()
        self.closed = False

    def addModifyListener(self, listener):
        self.modify_listener = listener

    def addDocumentEventListener(self, listener):
        self.event_listener = listener

    def addCloseListener(self, listener):
        self.close_listener = listener

    def close(self, _deliver_ownership):
        self.closed = True


class FakeSharedProcess:
    def __init__(self):
        self.returncode = None
        self.terminated = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        self.returncode = 0

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        self.returncode = -9


class FakeDesktop:
    def __init__(self):
        self.documents = []

    def loadComponentFromURL(self, *_args):
        document = FakeSharedDocument()
        self.documents.append(document)
        return document

    def getComponents(self):
        return SimpleNamespace(
            hasElements=lambda: any(not document.closed for document in self.documents)
        )


class FakeServiceManager:
    def __init__(self, desktop):
        self.desktop = desktop

    def createInstanceWithContext(self, *_args):
        return self.desktop


class FakeContext:
    def __init__(self, desktop):
        self.ServiceManager = FakeServiceManager(desktop)


class LibreOfficeAdapterUnitTests(unittest.TestCase):
    def test_close_timeout_preserves_document_resources_until_real_close(self):
        with tempfile.TemporaryDirectory() as directory:
            desktop = FakeDesktop()
            context = FakeContext(desktop)
            process = FakeSharedProcess()
            from emwat_linux.recovery_store import RecoverySnapshotStore
            store = RecoverySnapshotStore(Path(directory) / "recovery")
            adapter = LibreOfficeAdapter(
                process_factory=lambda *_a, **_k: process,
                uno_module=FakeUno(),
                recovery_store=store,
                recovery_interval_seconds=3600,
                user_profile_path=Path(directory) / "profile",
                close_timeout_seconds=0.01,
                poll_interval_seconds=0.001,
            )
            with (
                patch("emwat_linux.libreoffice_adapter._running_libreoffice_pids", return_value=()),
                patch("emwat_linux.libreoffice_adapter._unused_loopback_port", return_value=43218),
                patch.object(adapter, "_connect", return_value=context),
                patch("emwat_linux.libreoffice_adapter._uno_listener_proxy", side_effect=lambda delegate, **_kw: delegate),
            ):
                request = SimpleNamespace(document_bytes=_CFB_SIGNATURE + b"timeout-fixture")
                handle = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                work_dir = handle.work_dir
                session_id = handle.recovery_session_id

                with self.assertRaisesRegex(RuntimeError, "libreoffice_close_timeout"):
                    adapter.wait_for_close(handle)

                self.assertTrue(work_dir.is_dir())
                self.assertIn(handle, handle.runtime.handles)
                self.assertFalse(handle.cleanup_started)
                self.assertFalse(handle.recovery_stop.is_set())
                self.assertFalse(process.terminated)

                handle.document.closed = True
                handle.close_listener.notifyClosing(None)
                deadline = __import__("time").monotonic() + 2
                while work_dir.exists() and __import__("time").monotonic() < deadline:
                    Event().wait(0.01)

                self.assertFalse(work_dir.exists())
                self.assertNotIn(handle, handle.runtime.handles)
                self.assertFalse(store.has_snapshot(session_id))
                self.assertFalse(process.terminated)
                self.assertTrue(adapter.shutdown())

    def test_cleanup_retains_work_directory_until_recovery_worker_stops(self):
        class BlockedRecoveryThread:
            def __init__(self):
                self.release = Event()
                self.waiting = Event()

            def is_alive(self):
                return not self.release.is_set()

            def join(self, timeout=None):
                if timeout is None:
                    self.waiting.set()
                    self.release.wait()

        with tempfile.TemporaryDirectory() as directory:
            desktop = FakeDesktop()
            context = FakeContext(desktop)
            process = FakeSharedProcess()
            from emwat_linux.recovery_store import RecoverySnapshotStore
            store = RecoverySnapshotStore(Path(directory) / "recovery")
            adapter = LibreOfficeAdapter(
                process_factory=lambda *_a, **_k: process,
                uno_module=FakeUno(),
                recovery_store=store,
                recovery_interval_seconds=3600,
                user_profile_path=Path(directory) / "profile",
            )
            with (
                patch("emwat_linux.libreoffice_adapter._running_libreoffice_pids", return_value=()),
                patch("emwat_linux.libreoffice_adapter._unused_loopback_port", return_value=43219),
                patch.object(adapter, "_connect", return_value=context),
                patch("emwat_linux.libreoffice_adapter._uno_listener_proxy", side_effect=lambda delegate, **_kw: delegate),
            ):
                request = SimpleNamespace(document_bytes=_CFB_SIGNATURE + b"recovery-cleanup-fixture")
                handle = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                real_recovery_thread = handle.recovery_thread
                handle.recovery_stop.set()
                real_recovery_thread.join(timeout=2)
                self.assertFalse(real_recovery_thread.is_alive())

                blocked_thread = BlockedRecoveryThread()
                handle.recovery_thread = blocked_thread
                work_dir = handle.work_dir
                adapter._cleanup(handle)

                self.assertTrue(blocked_thread.waiting.wait(timeout=2))
                self.assertTrue(work_dir.is_dir())
                self.assertIn(handle, handle.runtime.handles)

                blocked_thread.release.set()
                deadline = __import__("time").monotonic() + 2
                while work_dir.exists() and __import__("time").monotonic() < deadline:
                    Event().wait(0.01)

                self.assertFalse(work_dir.exists())
                self.assertNotIn(handle, handle.runtime.handles)

    def test_two_documents_share_one_process_and_cleanup_is_document_scoped(self):
        with tempfile.TemporaryDirectory() as directory:
            desktop = FakeDesktop()
            context = FakeContext(desktop)
            process = FakeSharedProcess()
            process_factory_calls = []

            def process_factory(*_args, **_kwargs):
                process_factory_calls.append(_args[0])
                return process

            from emwat_linux.recovery_store import RecoverySnapshotStore
            adapter = LibreOfficeAdapter(
                process_factory=process_factory,
                uno_module=FakeUno(),
                recovery_store=RecoverySnapshotStore(Path(directory) / "recovery"),
                recovery_interval_seconds=3600,
                user_profile_path=Path(directory) / "profile",
            )
            with (
                patch("emwat_linux.libreoffice_adapter._running_libreoffice_pids", return_value=()),
                patch("emwat_linux.libreoffice_adapter._unused_loopback_port", return_value=43219),
                patch.object(adapter, "_connect", return_value=context),
                patch("emwat_linux.libreoffice_adapter._uno_listener_proxy", side_effect=lambda delegate, **_kw: delegate),
            ):
                adapter.start_supervisor()
                self.assertEqual(len(process_factory_calls), 1)
                self.assertIn("--nologo", process_factory_calls[0])
                request = SimpleNamespace(document_bytes=_CFB_SIGNATURE + b"fixture")
                first = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                second = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                self.assertEqual(len(process_factory_calls), 1)
                self.assertEqual(len(desktop.documents), 2)
                self.assertIs(first.runtime, second.runtime)
                self.assertIsNot(first.document, second.document)
                self.assertEqual(len(first.runtime.handles), 2)
                unrelated = FakeSharedDocument()
                desktop.documents.append(unrelated)

                self.assertFalse(adapter.shutdown())
                self.assertFalse(process.terminated)

                first.document.closed = True
                adapter._cleanup(first)
                self.assertFalse(process.terminated)
                self.assertEqual(first.runtime.handles, {second})

                second.document.closed = True
                adapter._cleanup(second)
                self.assertFalse(process.terminated)
                self.assertEqual(second.runtime.handles, set())
                self.assertFalse(adapter.shutdown())

                unrelated.closed = True
                self.assertTrue(adapter.shutdown())
                self.assertTrue(process.terminated)

    def test_shutdown_preserves_unrelated_open_desktop_document(self):
        with tempfile.TemporaryDirectory() as directory:
            desktop = FakeDesktop()
            context = FakeContext(desktop)
            process = FakeSharedProcess()
            from emwat_linux.recovery_store import RecoverySnapshotStore
            adapter = LibreOfficeAdapter(
                process_factory=lambda *_a, **_k: process,
                uno_module=FakeUno(),
                recovery_store=RecoverySnapshotStore(Path(directory) / "recovery"),
                recovery_interval_seconds=3600,
                user_profile_path=Path(directory) / "profile",
            )
            with (
                patch("emwat_linux.libreoffice_adapter._running_libreoffice_pids", return_value=()),
                patch("emwat_linux.libreoffice_adapter._unused_loopback_port", return_value=43220),
                patch.object(adapter, "_connect", return_value=context),
                patch("emwat_linux.libreoffice_adapter._uno_listener_proxy", side_effect=lambda delegate, **_kw: delegate),
            ):
                request = SimpleNamespace(document_bytes=_CFB_SIGNATURE + b"fixture")
                handle = adapter.open_document(
                    request, on_modified=lambda: 1, on_saved=lambda: None
                )
                unrelated = FakeSharedDocument()
                desktop.documents.append(unrelated)
                handle.document.closed = True
                adapter._cleanup(handle)

                self.assertFalse(adapter.shutdown())
                self.assertFalse(process.terminated)
                unrelated.closed = True
                self.assertTrue(adapter.shutdown())
                self.assertTrue(process.terminated)

    def test_supervisor_refuses_preexisting_unmanaged_libreoffice(self):
        with tempfile.TemporaryDirectory() as directory:
            process_factory_calls = []
            adapter = LibreOfficeAdapter(
                process_factory=lambda *_a, **_k: process_factory_calls.append(True),
                uno_module=FakeUno(),
                user_profile_path=Path(directory) / "profile",
            )
            with patch(
                "emwat_linux.libreoffice_adapter._running_libreoffice_pids",
                return_value=(12345,),
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "libreoffice_user_profile_in_use_close_existing_instance"
                ):
                    adapter.start_supervisor()
            self.assertEqual(process_factory_calls, [])
            self.assertTrue(adapter.shutdown())

    def test_default_profile_matches_desktop_xdg_profile(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"XDG_CONFIG_HOME": directory}):
                self.assertEqual(
                    _default_user_profile_path(),
                    Path(directory) / "libreoffice" / "4",
                )

    def test_default_profile_ignores_relative_xdg_config_home(self):
        with patch.dict(os.environ, {"XDG_CONFIG_HOME": "relative-config"}):
            self.assertEqual(
                _default_user_profile_path(),
                Path.home() / ".config" / "libreoffice" / "4",
            )

    def test_detects_existing_libreoffice_processes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for pid, name in ((123, "soffice.bin"), (456, "python")):
                process_dir = root / str(pid)
                process_dir.mkdir()
                (process_dir / "comm").write_text(name, encoding="utf-8")
            self.assertEqual(_running_libreoffice_pids(root), (123,))

    def test_stop_process_reaps_after_kill(self):
        process = FakeProcess()
        _stop_process(process, terminate_timeout=1, kill_timeout=2)
        self.assertTrue(process.terminated)
        self.assertTrue(process.killed)
        self.assertEqual(process.wait_calls, [1, 2])

    def test_stop_process_does_not_touch_exited_process(self):
        process = FakeProcess()
        process.returncode = 0
        _stop_process(process, terminate_timeout=1, kill_timeout=2)
        self.assertFalse(process.terminated)
        self.assertFalse(process.killed)
        self.assertEqual(process.wait_calls, [])

    def test_detects_legacy_word_compound_file(self):
        self.assertEqual(_source_extension(_CFB_SIGNATURE + b"payload"), ".doc")

    def test_detects_docx_zip_container(self):
        self.assertEqual(_source_extension(bytes.fromhex("504b0304") + b"payload"), ".docx")

    def test_rejects_unknown_document_container(self):
        with self.assertRaisesRegex(ValueError, "unsupported_word_document_container"):
            _source_extension(b"not-a-word-document")

    def test_file_url_is_absolute_and_escaped(self):
        with tempfile.TemporaryDirectory(prefix="emwat space ") as directory:
            path = Path(directory) / "document.doc"
            url = _file_url(path)
            self.assertTrue(url.startswith("file://"))
            self.assertIn("emwat%20space", url)

    def test_close_listener_snapshots_word_97_before_close(self):
        document = FakeDocument()
        closed = []
        listener = _DocumentCloseListener(
            document,
            "file:///tmp/final.doc",
            lambda: closed.append(True),
            fake_snapshot_properties(),
            Lock(),
            Event(),
        )
        listener.queryClosing(object(), False)
        self.assertTrue(listener.snapshot_ready.is_set())
        self.assertIsNone(listener.snapshot_error)
        self.assertEqual(
            document.calls,
            [("file:///tmp/final.doc", [("FilterName", "MS Word 97"), ("Overwrite", True)])],
        )
        listener.notifyClosing(object())
        self.assertEqual(closed, [True])

    def test_close_listener_retains_snapshot_error_for_caller(self):
        listener = _DocumentCloseListener(
            FakeDocument(fail=True),
            "file:///tmp/final.doc",
            lambda: None,
            (FakeUno().createUnoStruct("com.sun.star.beans.PropertyValue"),),
            Lock(),
            Event(),
        )
        listener.queryClosing(object(), False)
        self.assertTrue(listener.snapshot_ready.is_set())
        self.assertIsInstance(listener.snapshot_error, RuntimeError)

    def test_modify_listener_forwards_document_change(self):
        changes = []
        listener = _ModifyListener(lambda: changes.append("changed") or 1)
        listener.modified(object())
        listener.disposing(object())
        self.assertEqual(changes, ["changed"])


    def test_document_window_visibility_restores_menubar_and_frame(self):
        calls = []
        layout = SimpleNamespace(
            setVisible=lambda value: calls.append(("layout_visible", value)),
            showElement=lambda value: calls.append(("show_element", value)) or True,
            doLayout=lambda: calls.append(("layout",)),
        )
        container = SimpleNamespace(
            setVisible=lambda value: calls.append(("window_visible", value))
        )
        frame = SimpleNamespace(LayoutManager=layout, ContainerWindow=container)
        controller = SimpleNamespace(getFrame=lambda: frame)
        document = SimpleNamespace(getCurrentController=lambda: controller)

        self.assertTrue(_ensure_document_window_visible(document))
        self.assertIn(("show_element", "private:resource/menubar/menubar"), calls)
        self.assertIn(("window_visible", True), calls)

    def test_document_unload_event_confirms_close_independently(self):
        saved = []
        unloaded = []
        listener = _DocumentEventListener(
            lambda: saved.append(True),
            lambda: unloaded.append(True),
        )
        listener.documentEventOccured(SimpleNamespace(EventName="OnSaveDone"))
        self.assertEqual(saved, [True])
        self.assertEqual(unloaded, [])
        listener.documentEventOccured(SimpleNamespace(EventName="OnUnload"))
        self.assertEqual(unloaded, [True])


if __name__ == "__main__":
    unittest.main()
