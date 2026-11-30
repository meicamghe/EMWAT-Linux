"""LibreOffice UNO adapter for close-driven EMWAT document sessions.

This is the first concrete office-engine adapter. It opens the captured
Word document in a visible LibreOffice instance, writes private periodic
recovery snapshots while it is open, snapshots a Word-compatible final copy
during close, and returns those bytes after close. Recovery snapshots use the
Linux-native owner-only store, not the Windows .easz archive format.

EMWAT-specific field IDs, signData, permissions, and cancellation semantics
are intentionally not guessed here. Those mappings require verified fixtures.
"""
from __future__ import annotations

import importlib
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
from threading import Event, Lock, RLock, Thread
import time
from typing import Callable

from emwat_linux.editword_request import EditWordDocumentRequest
from emwat_linux.office_adapter import CloseDisposition, OfficeCloseEvent
from emwat_linux.recovery_store import RecoverySnapshotStore
from emwat_linux.writer_fields import refresh_writer_text_fields
from emwat_linux.writer_direction_audit import WriterTextDirectionAudit, inspect_writer_text_direction
from emwat_linux.writer_inspector import WriterDocumentCatalog, inspect_writer_document
from emwat_linux.writer_properties import set_custom_document_properties


_CFB_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
_ZIP_SIGNATURES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")



def _default_user_profile_path() -> Path:
    """Return LibreOffice's normal Linux user profile root."""
    configured = os.environ.get("XDG_CONFIG_HOME")
    config_home = Path(configured).expanduser() if configured else Path.home() / ".config"
    if not config_home.is_absolute():
        config_home = Path.home() / ".config"
    return config_home / "libreoffice" / "4"


def _running_libreoffice_pids(proc_root: Path = Path("/proc")) -> tuple[int, ...]:
    """Find existing LibreOffice processes without requiring psutil."""
    found: list[int] = []
    try:
        entries = tuple(proc_root.iterdir())
    except OSError:
        return ()
    for entry in entries:
        if not entry.name.isdigit():
            continue
        try:
            if hasattr(os, "getuid") and entry.stat().st_uid != os.getuid():
                continue
            process_name = (entry / "comm").read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if process_name in {"soffice.bin", "soffice"}:
            found.append(int(entry.name))
    return tuple(sorted(found))


def _file_url(path: Path) -> str:
    """Return a file URL without relying on platform-specific string joins."""
    return path.resolve().as_uri()


def _ensure_document_window_visible(document: object) -> bool:
    """Restore the Writer frame and its standard menu bar after UNO loading.

    LibreOffice can inherit a hidden layout-manager state from its user profile.
    Explicitly expose the normal menubar and frame for Almas-opened documents.
    LibreOffice retains ownership of its normal UI-state persistence behavior.
    """
    try:
        frame = document.getCurrentController().getFrame()
    except Exception:
        return False

    changed = False
    try:
        layout_manager = frame.LayoutManager
    except Exception:
        try:
            layout_manager = frame.getPropertyValue("LayoutManager")
        except Exception:
            layout_manager = None

    if layout_manager is not None:
        try:
            layout_manager.setVisible(True)
            menubar_url = "private:resource/menubar/menubar"
            if not layout_manager.showElement(menubar_url):
                # Some profile states have the menu resource hidden/uncreated.
                layout_manager.createElement(menubar_url)
                layout_manager.showElement(menubar_url)
            layout_manager.doLayout()
            changed = True
        except Exception:
            # Keep the document usable even on LO versions with a different
            # layout-manager implementation; the container window is tried next.
            pass

    try:
        frame.ContainerWindow.setVisible(True)
        changed = True
    except Exception:
        pass
    return changed


def _unused_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _stop_process(
    process: subprocess.Popen[bytes],
    *,
    terminate_timeout: float,
    kill_timeout: float,
) -> None:
    """Stop a child process and always attempt to reap it after SIGKILL."""
    if process.poll() is not None:
        return
    try:
        process.terminate()
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=terminate_timeout)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        process.kill()
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=kill_timeout)
    except subprocess.TimeoutExpired:
        # The OS still owns the process; don't block bridge shutdown forever.
        return


def _source_extension(data: bytes) -> str:
    """Recognize the two common Word containers; retain .doc fallback for CFB."""
    if data.startswith(_CFB_SIGNATURE):
        return ".doc"
    if data.startswith(_ZIP_SIGNATURES):
        return ".docx"
    raise ValueError("unsupported_word_document_container")


def _uno_listener_proxy(
    delegate: object,
    *,
    uno_module: object,
    interface_name: str,
    methods: tuple[str, ...],
) -> object:
    """Wrap a Python delegate in a real PyUNO interface implementation."""
    unohelper = importlib.import_module("unohelper")
    interface = uno_module.getClass(interface_name)

    def initialize(self: object) -> None:
        unohelper.Base.__init__(self)
        self._delegate = delegate

    namespace: dict[str, object] = {"__init__": initialize}
    for method_name in methods:
        def make_dispatch(name: str) -> Callable[..., object]:
            def dispatch(self: object, *args: object) -> object:
                return getattr(self._delegate, name)(*args)
            return dispatch
        namespace[method_name] = make_dispatch(method_name)

    proxy_type = type(
        f"EMWAT_{interface_name}_Proxy",
        (unohelper.Base, interface),
        namespace,
    )
    return proxy_type()


class _ModifyListener:
    def __init__(self, callback: Callable[[], int]) -> None:
        self._callback = callback

    def modified(self, _event: object) -> None:
        self._callback()

    def disposing(self, _event: object) -> None:
        return


class _DocumentCloseListener:
    """Snapshot the final document before close and stop periodic recovery after close."""

    def __init__(
        self,
        document: object,
        output_url: str,
        on_closed: Callable[[], None],
        snapshot_properties: tuple[object, ...],
        snapshot_lock: Lock,
        recovery_stop: Event,
        uno_lock: Lock | None = None,
    ) -> None:
        self._document = document
        self._uno_lock = uno_lock or _NullLock()
        self._output_url = output_url
        self._on_closed = on_closed
        self._snapshot_properties = snapshot_properties
        self._snapshot_lock = snapshot_lock
        self._recovery_stop = recovery_stop
        self.snapshot_error: Exception | None = None
        self.snapshot_ready = Event()

    def queryClosing(self, _event: object, _gets_ownership: bool) -> None:
        # A close attempt can be vetoed/cancelled by the office UI and retried.
        # Reset only this attempt's result; periodic recovery remains active until
        # notifyClosing confirms that the document is really closing.
        self.snapshot_error = None
        self.snapshot_ready.clear()
        try:
            # storeToURL writes a copy and does not change the document's URL.
            with self._snapshot_lock, self._uno_lock:
                self._document.storeToURL(self._output_url, self._snapshot_properties)
        except Exception as exc:  # retained internally; never returned to browser
            self.snapshot_error = exc
        finally:
            self.snapshot_ready.set()

    def notifyClosing(self, _event: object) -> None:
        # This is the XCloseListener confirmation that the close was accepted
        # and the document is really closing. Do not wait for disposing(),
        # which is a later component-lifetime notification.
        self._recovery_stop.set()
        self._on_closed()

    def disposing(self, _event: object) -> None:
        self._recovery_stop.set()
        self._on_closed()


class _DocumentEventListener:
    """Forward save-complete and unload events from the Writer document."""

    _SAVE_EVENTS = frozenset({"OnSaveDone", "OnSaveAsDone"})
    _UNLOAD_EVENTS = frozenset({"OnUnload"})

    def __init__(
        self,
        callback: Callable[[], None],
        on_unloaded: Callable[[], None] | None = None,
    ) -> None:
        self._callback = callback
        self._on_unloaded = on_unloaded

    def documentEventOccured(self, event: object) -> None:
        event_name = getattr(event, "EventName", "")
        if event_name in self._SAVE_EVENTS:
            self._callback()
        elif event_name in self._UNLOAD_EVENTS and self._on_unloaded is not None:
            # XDocumentEventListener.OnUnload is an independent confirmation
            # path if a UI close does not deliver the close-listener callback.
            self._on_unloaded()

    def disposing(self, _event: object) -> None:
        return


class _LibreOfficeRuntime:
    """One shared LibreOffice process and UNO Desktop for this adapter."""

    def __init__(self, *, process, context, desktop, port, profile_path):
        self.process = process
        self.context = context
        self.desktop = desktop
        self.port = port
        self.profile_path = profile_path
        self.uno_lock = RLock()
        self.handles = set()


class _NullLock:
    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class _OfficeHandle:
    def __init__(
        self,
        *,
        process: subprocess.Popen[bytes] | None,
        document: object,
        close_listener: _DocumentCloseListener | None,
        work_dir: Path,
        recovery_session_id: str,
        profile_lock_held: bool = False,
        runtime: _LibreOfficeRuntime | None = None,
    ) -> None:
        self.process = process
        self.runtime = runtime
        self.document = document
        self.close_listener = close_listener
        self.work_dir = work_dir
        self.recovery_session_id = recovery_session_id
        self.profile_lock_held = profile_lock_held
        self.closed = Event()
        self.recovery_stop = Event()
        self.snapshot_lock = Lock()
        self.recovery_thread: Thread | None = None
        self.recovery_error: Exception | None = None
        self.snapshot_properties: tuple[object, ...] = ()
        self._closed_once = False
        self.cleanup_requested = Event()
        self.cleanup_started = False
        self.cleanup_lock = Lock()

    def mark_closed(self) -> None:
        if not self._closed_once:
            self._closed_once = True
            self.closed.set()


class LibreOfficeAdapter:
    """Reuse one supervised LibreOffice instance for independent document sessions.

    The supervisor owns the shared desktop profile and UNO process. Document
    handles own only their Writer component and document-scoped resources.
    An unrelated LibreOffice process without our UNO listener remains a
    fail-closed condition; no competing process is launched against its profile.
    """

    def __init__(
        self,
        *,
        soffice_path: str = "soffice",
        connect_timeout_seconds: float = 20.0,
        poll_interval_seconds: float = 0.1,
        process_factory: Callable[..., subprocess.Popen[bytes]] = subprocess.Popen,
        uno_module: object | None = None,
        headless: bool = False,
        close_timeout_seconds: float | None = None,
        recovery_store: RecoverySnapshotStore | None = None,
        recovery_interval_seconds: float = 10.0,
        user_profile_path: Path | None = None,
    ) -> None:
        if connect_timeout_seconds <= 0 or poll_interval_seconds <= 0:
            raise ValueError("connection and polling timeouts must be positive")
        if close_timeout_seconds is not None and close_timeout_seconds <= 0:
            raise ValueError("close timeout must be positive when configured")
        if recovery_interval_seconds <= 0:
            raise ValueError("recovery interval must be positive")
        self._soffice_path = soffice_path
        self._connect_timeout = connect_timeout_seconds
        self._poll_interval = poll_interval_seconds
        self._process_factory = process_factory
        self._uno = uno_module
        self._headless = headless
        self._close_timeout = close_timeout_seconds
        self._recovery_store = recovery_store if recovery_store is not None else RecoverySnapshotStore()
        self._recovery_interval = recovery_interval_seconds
        self._user_profile_path = (
            Path(user_profile_path).expanduser() if user_profile_path is not None else None
        )
        self._runtime_lock = RLock()
        self._runtime: _LibreOfficeRuntime | None = None
        self._shutdown_requested = False

    def _uno_runtime(self) -> object:
        if self._uno is None:
            try:
                self._uno = importlib.import_module("uno")
            except ImportError as exc:
                raise RuntimeError("python_uno_not_installed") from exc
        return self._uno

    def _connect(self, port: int, process: subprocess.Popen[bytes]) -> object:
        uno = self._uno_runtime()
        local_context = uno.getComponentContext()
        resolver = local_context.ServiceManager.createInstanceWithContext(
            "com.sun.star.bridge.UnoUrlResolver", local_context
        )
        target = (
            "uno:socket,host=127.0.0.1,port="
            + str(port)
            + ";urp;StarOffice.ComponentContext"
        )
        deadline = time.monotonic() + self._connect_timeout
        last_error: Exception | None = None
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("libreoffice_process_exited_before_uno_ready")
            try:
                return resolver.resolve(target)
            except Exception as exc:
                last_error = exc
                time.sleep(self._poll_interval)
        raise RuntimeError("libreoffice_uno_connection_timeout") from last_error

    def _get_runtime(self) -> _LibreOfficeRuntime:
        """Return the healthy shared process, starting it once when necessary."""
        with self._runtime_lock:
            runtime = self._runtime
            if runtime is not None:
                if runtime.process.poll() is None:
                    return runtime
                if runtime.handles:
                    raise RuntimeError("libreoffice_supervisor_exited_with_active_documents")
                self._runtime = None
            if _running_libreoffice_pids():
                raise RuntimeError("libreoffice_user_profile_in_use_close_existing_instance")
            profile_path = self._user_profile_path or _default_user_profile_path()
            port = _unused_loopback_port()
            accept = f"--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ServiceManager"
            process = self._process_factory(
                [
                    self._soffice_path, accept, "--nologo", "--norestore", "--nodefault",
                    *(["--headless"] if self._headless else []),
                    "--nofirststartwizard", f"-env:UserInstallation={_file_url(profile_path)}",
                ],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL, start_new_session=True,
            )
            try:
                context = self._connect(port, process)
                desktop = context.ServiceManager.createInstanceWithContext(
                    "com.sun.star.frame.Desktop", context
                )
                runtime = _LibreOfficeRuntime(
                    process=process, context=context, desktop=desktop,
                    port=port, profile_path=profile_path,
                )
                self._runtime = runtime
                return runtime
            except Exception:
                _stop_process(process, terminate_timeout=3, kill_timeout=2)
                raise

    def start_supervisor(self) -> None:
        """Start the shared office instance before desktop applications use it."""
        self._get_runtime()

    def open_document(
        self,
        request: EditWordDocumentRequest,
        *,
        on_modified: Callable[[], int],
        on_saved: Callable[[], None],
    ) -> object:
        """Open a new independent Writer document in the shared UNO Desktop."""
        work_dir: Path | None = None
        recovery_session_id: str | None = None
        handle: _OfficeHandle | None = None
        runtime: _LibreOfficeRuntime | None = None
        try:
            work_dir = Path(tempfile.mkdtemp(prefix="emwat-lo-"))
            recovery_session_id = self._recovery_store.create_session()
            source_path = work_dir / ("incoming" + _source_extension(request.document_bytes))
            output_path = work_dir / "final.doc"
            source_path.write_bytes(request.document_bytes)
            runtime = self._get_runtime()
            uno = self._uno_runtime()
            properties = (
                self._property(uno, "Hidden", self._headless),
                self._property(uno, "ReadOnly", False),
                self._property(uno, "MacroExecutionMode", 4),
                self._property(uno, "UpdateDocMode", 3),
            )
            with runtime.uno_lock:
                if runtime.process.poll() is not None:
                    raise RuntimeError("libreoffice_supervisor_exited_before_document_open")
                document = runtime.desktop.loadComponentFromURL(
                    _file_url(source_path), "_blank", 0, properties
                )
            if document is None:
                raise RuntimeError("libreoffice_failed_to_open_document")
            if not self._headless:
                with runtime.uno_lock:
                    _ensure_document_window_visible(document)
            snapshot_properties = (
                self._property(uno, "FilterName", "MS Word 97"),
                self._property(uno, "Overwrite", True),
            )
            handle = _OfficeHandle(
                process=runtime.process, document=document, close_listener=None,
                work_dir=work_dir, recovery_session_id=recovery_session_id,
                profile_lock_held=False, runtime=runtime,
            )
            handle.snapshot_properties = snapshot_properties
            def on_document_closed() -> None:
                handle.mark_closed()
                if handle.cleanup_requested.is_set():
                    # Do not perform filesystem cleanup or nested UNO calls from
                    # inside a PyUNO close callback. Defer it to a worker thread.
                    Thread(
                        target=self._cleanup,
                        args=(handle,),
                        name=f"emwat-cleanup-{recovery_session_id[:8]}",
                        daemon=True,
                    ).start()

            close_listener = _DocumentCloseListener(
                document, _file_url(output_path), on_document_closed,
                snapshot_properties, handle.snapshot_lock, handle.recovery_stop,
                runtime.uno_lock,
            )
            handle.close_listener = close_listener
            modify_listener = _ModifyListener(on_modified)
            save_listener = _DocumentEventListener(on_saved, on_document_closed)
            modify_proxy = _uno_listener_proxy(
                modify_listener, uno_module=uno,
                interface_name="com.sun.star.util.XModifyListener",
                methods=("modified", "disposing"),
            )
            save_proxy = _uno_listener_proxy(
                save_listener, uno_module=uno,
                interface_name="com.sun.star.document.XDocumentEventListener",
                methods=("documentEventOccured", "disposing"),
            )
            close_proxy = _uno_listener_proxy(
                close_listener, uno_module=uno,
                interface_name="com.sun.star.util.XCloseListener",
                methods=("queryClosing", "notifyClosing", "disposing"),
            )
            with runtime.uno_lock:
                document.addModifyListener(modify_proxy)
                document.addDocumentEventListener(save_proxy)
                document.addCloseListener(close_proxy)
            handle.modify_listener = modify_listener
            handle.modify_proxy = modify_proxy
            handle.save_listener = save_listener
            handle.save_proxy = save_proxy
            handle.close_proxy = close_proxy
            handle.desktop = runtime.desktop
            handle.output_path = output_path
            handle.source_path = source_path
            handle.profile_path = runtime.profile_path
            handle.context = runtime.context
            with self._runtime_lock:
                if self._runtime is not runtime or runtime.process.poll() is not None:
                    raise RuntimeError("libreoffice_supervisor_unavailable")
                runtime.handles.add(handle)
            handle.recovery_thread = Thread(
                target=self._recovery_loop, args=(handle,),
                name=f"emwat-recovery-{recovery_session_id[:8]}", daemon=True,
            )
            handle.recovery_thread.start()
            return handle
        except Exception:
            if handle is not None:
                handle.recovery_stop.set()
                if handle.recovery_thread is not None and handle.recovery_thread.is_alive():
                    handle.recovery_thread.join(timeout=2)
                if runtime is not None:
                    with self._runtime_lock:
                        runtime.handles.discard(handle)
                try:
                    if not handle.closed.is_set():
                        with runtime.uno_lock if runtime is not None else _NullLock():
                            handle.document.close(True)
                except Exception:
                    pass
            if work_dir is not None:
                shutil.rmtree(work_dir, ignore_errors=True)
            if recovery_session_id is not None:
                try:
                    self._recovery_store.remove_session(recovery_session_id)
                except Exception:
                    pass
            raise

    def _recovery_loop(self, handle: _OfficeHandle) -> None:
        """Persist an owner-only snapshot every interval while the document is open."""
        temporary_path = handle.work_dir / "recovery-snapshot.doc"
        while not handle.recovery_stop.wait(self._recovery_interval):
            try:
                with handle.snapshot_lock:
                    if handle.recovery_stop.is_set():
                        break
                    runtime_lock = handle.runtime.uno_lock if handle.runtime is not None else _NullLock()
                    with runtime_lock:
                        handle.document.storeToURL(
                            _file_url(temporary_path),
                            handle.snapshot_properties,
                        )
                    payload = temporary_path.read_bytes()
                    self._recovery_store.save_snapshot(handle.recovery_session_id, payload)
                    handle.recovery_error = None
            except Exception as exc:
                # A transient snapshot failure must not close or fail the live Word session.
                handle.recovery_error = exc
            finally:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass

    @staticmethod
    def _property(uno: object, name: str, value: object) -> object:
        prop = uno.createUnoStruct("com.sun.star.beans.PropertyValue")
        prop.Name = name
        prop.Value = value
        return prop

    def inspect_document(self, handle: object) -> WriterDocumentCatalog:
        """Inventory Writer structure without exposing document text or values."""
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        runtime_lock = handle.runtime.uno_lock if handle.runtime is not None else _NullLock()
        with handle.snapshot_lock, runtime_lock:
            return inspect_writer_document(handle.document)

    def inspect_text_direction(self, handle: object) -> WriterTextDirectionAudit:
        """Inspect RTL-relevant paragraph/run formatting without reading text."""
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        runtime_lock = handle.runtime.uno_lock if handle.runtime is not None else _NullLock()
        with handle.snapshot_lock, runtime_lock:
            return inspect_writer_text_direction(handle.document)

    def apply_custom_property_updates(
        self,
        handle: object,
        updates: object,
    ) -> None:
        """Apply verified existing custom-property values and refresh fields once.

        The caller owns the EMWAT-field-to-property mapping. This adapter only
        applies exact names already present in the document and refreshes
        imported DOCPROPERTY results after the batch succeeds.
        """
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        runtime_lock = handle.runtime.uno_lock if handle.runtime is not None else _NullLock()
        with handle.snapshot_lock, runtime_lock:
            set_custom_document_properties(handle.document, updates)
            if updates:
                refresh_writer_text_fields(handle.document)

    def wait_for_close(self, handle: object) -> OfficeCloseEvent:
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        deadline = (
            time.monotonic() + self._close_timeout
            if self._close_timeout is not None
            else None
        )
        while not handle.closed.wait(self._poll_interval):
            if handle.process.poll() is not None:
                self._cleanup(handle)
                raise RuntimeError("libreoffice_exited_without_document_close")
            if deadline is not None and time.monotonic() >= deadline:
                # Timeout means the caller stopped waiting, not that Writer
                # closed. Keep the document, output path, recovery session and
                # runtime ownership alive until notifyClosing/disposing arrives.
                handle.cleanup_requested.set()
                if handle.closed.is_set():
                    self._cleanup(handle)
                raise RuntimeError("libreoffice_close_timeout")
        handle.recovery_stop.set()
        if handle.recovery_thread is not None:
            handle.recovery_thread.join(timeout=self._connect_timeout)
            if handle.recovery_thread.is_alive():
                self._cleanup(handle)
                raise RuntimeError("libreoffice_recovery_thread_timeout")
        if handle.close_listener is None:
            self._cleanup(handle)
            raise RuntimeError("libreoffice_close_listener_missing")
        if not handle.close_listener.snapshot_ready.wait(self._connect_timeout):
            self._cleanup(handle)
            raise RuntimeError("libreoffice_final_snapshot_timeout")
        if handle.close_listener.snapshot_error is not None:
            error = handle.close_listener.snapshot_error
            self._cleanup(handle)
            raise RuntimeError("libreoffice_final_snapshot_failed") from error
        if not (handle.work_dir / "final.doc").is_file():
            self._cleanup(handle)
            raise RuntimeError("libreoffice_final_document_missing")
        return OfficeCloseEvent(CloseDisposition.CLOSED)

    def export_final_document(self, handle: object) -> bytes:
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        output_path = handle.work_dir / "final.doc"
        try:
            payload = output_path.read_bytes()
            if not payload.startswith(_CFB_SIGNATURE):
                raise RuntimeError("libreoffice_export_not_legacy_word_format")
            try:
                self._recovery_store.remove_session(handle.recovery_session_id)
            except Exception as exc:
                # A cleanup failure must not suppress a valid final document response.
                handle.recovery_error = exc
            return payload
        finally:
            self._cleanup(handle)

    @staticmethod
    def _has_open_documents(runtime: _LibreOfficeRuntime) -> bool:
        """Fail safe: never terminate the office process if any document is open."""
        try:
            with runtime.uno_lock:
                return bool(runtime.desktop.getComponents().hasElements())
        except Exception:
            # If UNO cannot prove that the desktop is empty, preserve user work.
            return True

    def _cleanup(self, handle: _OfficeHandle) -> None:
        """Release one document only after its recovery worker has stopped."""
        with handle.cleanup_lock:
            if handle.cleanup_started:
                return
            handle.cleanup_started = True
        handle.recovery_stop.set()
        recovery_thread = handle.recovery_thread
        if recovery_thread is not None and recovery_thread.is_alive():
            # UNO snapshot calls can block. Do not hold up a close callback or
            # delete its scratch directory while the worker may still read/write it.
            recovery_thread.join(timeout=2)
            if recovery_thread.is_alive():
                Thread(
                    target=self._finish_cleanup_after_recovery,
                    args=(handle, recovery_thread),
                    name=f"emwat-cleanup-wait-{handle.recovery_session_id[:8]}",
                    daemon=True,
                ).start()
                return
        self._finish_cleanup(handle)

    def _finish_cleanup_after_recovery(
        self,
        handle: _OfficeHandle,
        recovery_thread: Thread,
    ) -> None:
        """Wait without blocking UNO callbacks, then release document resources."""
        recovery_thread.join()
        self._finish_cleanup(handle)

    def _finish_cleanup(self, handle: _OfficeHandle) -> None:
        runtime = handle.runtime
        process_to_stop = None
        if runtime is not None:
            with self._runtime_lock:
                runtime.handles.discard(handle)
                if (
                    self._shutdown_requested
                    and not runtime.handles
                    and self._runtime is runtime
                    and not self._has_open_documents(runtime)
                ):
                    self._runtime = None
                    process_to_stop = runtime.process
        shutil.rmtree(handle.work_dir, ignore_errors=True)
        try:
            if not self._recovery_store.has_snapshot(handle.recovery_session_id):
                self._recovery_store.remove_session(handle.recovery_session_id)
        except Exception as exc:
            handle.recovery_error = exc
        if process_to_stop is not None:
            _stop_process(process_to_stop, terminate_timeout=5, kill_timeout=2)

    def shutdown(self) -> bool:
        """Request supervisor shutdown, deferring it until active documents close."""
        with self._runtime_lock:
            self._shutdown_requested = True
            runtime = self._runtime
            if runtime is None:
                return True
            if runtime.handles or self._has_open_documents(runtime):
                return False
            self._runtime = None
        _stop_process(runtime.process, terminate_timeout=5, kill_timeout=2)
        return True


__all__ = ["LibreOfficeAdapter"]
