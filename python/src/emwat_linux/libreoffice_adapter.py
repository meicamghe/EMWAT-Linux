"""LibreOffice UNO adapter for close-driven EMWAT document sessions.

This is the first concrete office-engine adapter. It opens the captured
Word document in a visible LibreOffice instance, writes private periodic
recovery snapshots while it is open, tracks the last confirmed-saved Word
copy separately, and returns that copy after close. Recovery snapshots use
the Linux-native owner-only store, not the Windows .easz archive format.

Only exact, unique text custom-property mappings are applied after open.
Direct-range fields, image/signData anchors, permissions, and cancellation
semantics still require separate verified mappings.
"""
from __future__ import annotations

import importlib
import math
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import tempfile
from threading import Event, Lock, RLock, Thread
import time
from typing import Callable, Mapping

from emwat_linux.close_trace import CloseLifecycleEvent, CloseLifecycleTrace
from emwat_linux.editword_request import EditWordDocumentRequest
from emwat_linux.word_external_parameters import (
    ExternalParameterResolutionError,
    StagedExternalParameterSegment,
    decode_external_parameter_segments,
    stage_external_parameter_segments,
)
from emwat_linux.office_adapter import CloseDisposition, OfficeCloseEvent
from emwat_linux.recovery_store import RecoverySnapshotStore
from emwat_linux.writer_fields import refresh_writer_text_fields, set_writer_text_ranges
from emwat_linux.word_assets import (
    WordAssetInventory,
    WriterAssetMappingError,
    apply_writer_graphic_updates,
    build_writer_graphic_updates,
    build_staged_writer_graphic_updates,
    inspect_word_assets,
)
from emwat_linux.writer_inspector import (
    WriterDocumentCatalog,
    WriterProtectionReport,
    inspect_writer_document,
    inspect_writer_protection,
    protection_allows_automatic_writes,
)
from emwat_linux.writer_properties import set_custom_document_properties
from emwat_linux.template_mapping import (
    TemplateMappingInventory,
    inspect_template_mapping,
)
from emwat_linux.image_mapping import ImageMappingInventory, inspect_word_image_mapping
from emwat_linux.primary_profile_manager import (
    OfficeProcessLease,
    PrimaryProfileOfficeManager,
)
from emwat_linux.primary_profile_probe import PrimaryProfileProbe, probe_primary_profile
from emwat_linux.local_diagnostics import LocalDiagnosticCollector
from emwat_linux.word_config import WordDocumentConfig
from emwat_linux.word_config_apply import (
    WordConfigApplyReport,
    apply_exact_word_config_fields,
)
from emwat_linux.word_config_updates import (
    as_custom_property_update_mapping,
    build_word_config_text_range_updates,
    build_word_config_text_updates,
)
from emwat_linux.emwat_field_catalog import (
    WordConfigFieldCatalog,
    build_word_config_field_catalog,
)
from emwat_linux.word_writer_evidence import (
    WordWriterEvidenceReport,
    build_word_writer_evidence_report,
)


_CFB_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
_ZIP_SIGNATURES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_SAFE_SIGNATURE_GRAPHIC_ERROR_CODES = frozenset({
    "invalid_staged_signature_segment",
    "unexpected_staged_external_parameter",
    "staged_signature_field_not_in_word_config",
    "staged_signature_field_not_external_image",
    "staged_signature_field_has_no_twin_end",
    "signature_twin_occurrence_not_unique",
    "signature_twin_candidate_mismatch",
    "signature_graphic_target_missing",
    "duplicate_writer_graphic_target",
    "staged_signature_image_unavailable",
    "signature_segment_occurrence_gap",
    "signature_twin_candidate_count_mismatch",
    "duplicate_signature_segment_occurrence",
    "unsupported_image_payload_format",
    "unsupported_image_mimetype",
    "writer_graphic_payload_mimetype_mismatch",
    "writer_graphic_container_unavailable",
    "writer_graphic_update_failed",
    "writer_graphic_update_failed_and_rollback_incomplete",
    "unsupported_writer_graphic_mimetype",
    "signature_graphic_target_not_found",
    "signature_graphic_update_failed",
})

_SAFE_ASSET_INVENTORY_ERROR_CODES = frozenset({
    "unsupported_image_mimetype",
    "unsupported_image_payload_format",
    "signer_metadata_must_be_text",
    "duplicate_signer_metadata_field",
    "signer_signature_field_not_image",
    "image_field_requires_base64",
    "image_field_payload_not_binary",
    "image_field_size_exceeded",
    "total_image_payload_size_exceeded",
})


def _file_url(path: Path) -> str:
    """Return a file URL without relying on platform-specific string joins."""
    return path.resolve().as_uri()


def _unused_loopback_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _process_group_exists(process_group_id: int) -> bool:
    try:
        os.killpg(process_group_id, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _process_group_has_live_members(process_group_id: int) -> bool:
    """Check /proc for non-zombie members; zombies cannot use the profile."""
    proc_root = Path("/proc")
    try:
        process_entries = tuple(proc_root.iterdir())
    except OSError:
        return _process_group_exists(process_group_id)

    for entry in process_entries:
        if not entry.name.isdecimal():
            continue
        try:
            stat = (entry / "stat").read_text(encoding="utf-8")
        except (FileNotFoundError, ProcessLookupError, PermissionError, OSError):
            continue
        closing_paren = stat.rfind(")")
        if closing_paren < 0:
            continue
        fields = stat[closing_paren + 2 :].split()
        if len(fields) < 3:
            continue
        state = fields[0]
        try:
            member_group_id = int(fields[2])
        except ValueError:
            continue
        if member_group_id == process_group_id and state not in ("Z", "X"):
            return True
    return False


def _wait_for_process_group_exit(process_group_id: int, timeout: float) -> bool:
    deadline = time.monotonic() + timeout
    while _process_group_has_live_members(process_group_id):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return False
        time.sleep(min(0.02, remaining))
    return True


def _stop_single_process(
    process: subprocess.Popen[bytes],
    *,
    terminate_timeout: float,
    kill_timeout: float,
) -> None:
    """Fallback for injected process factories without an owned process group."""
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


def _stop_process(
    process: subprocess.Popen[bytes],
    *,
    terminate_timeout: float,
    kill_timeout: float,
) -> None:
    """Stop and reap the complete process group created for this EMWAT office.

    Production launches LibreOffice with start_new_session=True, making the
    Popen PID the private process-group ID. Signal that group rather than only
    the oosplash parent: soffice.bin may outlive its launcher, including when
    the Popen parent has already exited. Never target the user's normal desktop
    LibreOffice group.
    """
    process_group_id = getattr(process, "pid", None)
    if type(process_group_id) is not int or process_group_id <= 0:
        _stop_single_process(
            process,
            terminate_timeout=terminate_timeout,
            kill_timeout=kill_timeout,
        )
        return

    try:
        os.killpg(process_group_id, signal.SIGTERM)
    except ProcessLookupError:
        # The group may be gone even when Popen has not yet been reaped.
        try:
            process.wait(timeout=kill_timeout)
        except subprocess.TimeoutExpired:
            return
        return
    except PermissionError:
        # A custom process factory may not own a dedicated session. Fall back
        # to its Popen handle rather than signaling a group we do not own.
        _stop_single_process(
            process,
            terminate_timeout=terminate_timeout,
            kill_timeout=kill_timeout,
        )
        return

    # Wait for the parent and all descendants in the private group. The parent
    # may exit before a child, so do not treat Popen.poll() alone as completion.
    terminate_deadline = time.monotonic() + terminate_timeout
    while time.monotonic() < terminate_deadline:
        process.poll()  # Reap the parent promptly when it exits.
        if not _process_group_exists(process_group_id):
            break
        time.sleep(min(0.02, max(0.0, terminate_deadline - time.monotonic())))

    if _process_group_has_live_members(process_group_id):
        try:
            os.killpg(process_group_id, signal.SIGKILL)
        except ProcessLookupError:
            pass

    try:
        process.wait(timeout=kill_timeout)
    except subprocess.TimeoutExpired:
        # Keep the existing bounded shutdown contract even if the OS does not
        # reap the launcher promptly.
        pass
    if not _wait_for_process_group_exit(process_group_id, kill_timeout):
        raise RuntimeError("libreoffice_process_group_cleanup_timeout")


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
    """Observe close lifecycle and stop recovery without exporting live edits."""

    def __init__(
        self,
        document: object,
        output_url: str,
        on_closed: Callable[[], None],
        snapshot_properties: tuple[object, ...],
        snapshot_lock: Lock,
        recovery_stop: Event,
        trace: CloseLifecycleTrace | None = None,
    ) -> None:
        self._document = document
        self._output_url = output_url
        self._on_closed = on_closed
        self._snapshot_properties = snapshot_properties
        self._snapshot_lock = snapshot_lock
        self._recovery_stop = recovery_stop
        self._trace = trace
        # The native Save / Don't Save choice is not resolved at queryClosing.
        # Never export the live document here: that could capture edits discarded
        # by the user's subsequent Don't Save choice.
        self.snapshot_error: Exception | None = None
        self.snapshot_ready = Event()

    def queryClosing(self, _event: object, _gets_ownership: bool) -> None:
        if self._trace is not None:
            self._trace.record("query_closing")

    def notifyClosing(self, _event: object) -> None:
        if self._trace is not None:
            self._trace.record("notify_closing")

    def notifyClosed(self, _event: object) -> None:
        if self._trace is not None:
            self._trace.record("notify_closed")
        self._recovery_stop.set()
        self._on_closed()

    def disposing(self, _event: object) -> None:
        if self._trace is not None:
            self._trace.record("disposing")
        self._recovery_stop.set()
        self._on_closed()


class _DocumentEventListener:
    """Forward confirmed UNO save-complete document events."""

    _SAVE_EVENTS = frozenset({"OnSaveDone", "OnSaveAsDone"})

    def __init__(
        self,
        callback: Callable[[], None],
        trace: CloseLifecycleTrace | None = None,
    ) -> None:
        self._callback = callback
        self._trace = trace

    def documentEventOccured(self, event: object) -> None:
        event_name = getattr(event, "EventName", "")
        if event_name in self._SAVE_EVENTS:
            if self._trace is not None:
                self._trace.record(
                    "save_done" if event_name == "OnSaveDone" else "save_as_done"
                )
            self._callback()

    def disposing(self, _event: object) -> None:
        return


class _OfficeHandle:
    def __init__(
        self,
        *,
        process: subprocess.Popen[bytes],
        document: object,
        close_listener: _DocumentCloseListener | None,
        work_dir: Path,
        recovery_session_id: str,
        read_only: bool = False,
        process_lease: OfficeProcessLease | None = None,
        shared_process: bool = False,
    ) -> None:
        self.process = process
        self.process_lease = process_lease
        self.shared_process = shared_process
        self.document = document
        self.close_listener = close_listener
        self.work_dir = work_dir
        self.recovery_session_id = recovery_session_id
        self.read_only = bool(read_only)
        self.closed = Event()
        self.recovery_stop = Event()
        self.snapshot_lock = RLock()
        self.recovery_thread: Thread | None = None
        self.recovery_thread_lock = Lock()
        self.recovery_error: Exception | None = None
        self.word_protection_report: WriterProtectionReport | None = None
        self.snapshot_properties: tuple[object, ...] = ()
        self.saved_document_path: Path | None = None
        self.saved_state_is_original = False
        self.saved_snapshot_error: Exception | None = None
        self.saved_snapshot_in_progress = False
        self.export_succeeded = False
        self._closed_once = False
        self.close_trace = CloseLifecycleTrace()
        self.word_writer_evidence: WordWriterEvidenceReport | None = None
        self.word_writer_evidence_error: str | None = None
        self.template_mapping_inventory: TemplateMappingInventory | None = None
        self.template_mapping_inventory_error: str | None = None
        self.word_image_mapping_inventory: ImageMappingInventory | None = None
        self.word_image_mapping_inventory_error: str | None = None
        self.word_asset_inventory: WordAssetInventory | None = None
        self.word_asset_inventory_error: str | None = None
        self.word_config_field_catalog: WordConfigFieldCatalog | None = None
        self.word_config_field_catalog_error: str | None = None
        self.word_config_apply_report: WordConfigApplyReport | None = None
        self.word_config_apply_error: str | None = None
        self.staged_signature_segments: tuple[StagedExternalParameterSegment, ...] = ()
        self.signature_staging_error: str | None = None
        self.signature_graphic_application_status = "not_attempted"
        self.signature_graphic_application_error: str | None = None
        self.signature_graphic_application_targets: tuple[str, ...] = ()

    def mark_closed(self) -> None:
        if not self._closed_once:
            self._closed_once = True
            self.closed.set()


class LibreOfficeAdapter:
    """Manage LibreOffice document sessions in isolated or primary-profile mode.

    The default mode launches an isolated process/profile per document. The
    production application explicitly enables primary-profile mode, where one
    bridge-owned process and UNO desktop serve multiple document leases while
    the user's standard LibreOffice profile remains under exclusive ownership.
    Both modes use a private loopback UNO listener. The adapter expects
    python-uno to be available to the bridge interpreter (normally via distro
    packages).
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
        diagnostics_enabled: bool = False,
        diagnostics_root: str | Path | None = None,
        use_primary_profile: bool = False,
        primary_profile_root: str | Path | None = None,
        primary_profile_probe: Callable[..., PrimaryProfileProbe] = probe_primary_profile,
    ) -> None:
        def positive_finite_seconds(value: object) -> bool:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False
            try:
                finite = math.isfinite(float(value))
            except (OverflowError, ValueError):
                return False
            return finite and value > 0

        if not positive_finite_seconds(connect_timeout_seconds) or not positive_finite_seconds(poll_interval_seconds):
            raise ValueError("connection and polling timeouts must be finite positive numbers")
        if close_timeout_seconds is not None and not positive_finite_seconds(close_timeout_seconds):
            raise ValueError("close timeout must be a finite positive number when configured")
        if not positive_finite_seconds(recovery_interval_seconds):
            raise ValueError("recovery interval must be a finite positive number")
        self._soffice_path = soffice_path
        self._connect_timeout = connect_timeout_seconds
        self._poll_interval = poll_interval_seconds
        self._process_factory = process_factory
        self._uno = uno_module
        self._headless = headless
        self._close_timeout = close_timeout_seconds
        self._recovery_store = recovery_store if recovery_store is not None else RecoverySnapshotStore()
        self._recovery_interval = recovery_interval_seconds
        if not isinstance(diagnostics_enabled, bool):
            raise TypeError("diagnostics_enabled_must_be_boolean")
        if not isinstance(use_primary_profile, bool):
            raise TypeError("use_primary_profile_must_be_boolean")
        self._diagnostics = LocalDiagnosticCollector(diagnostics_root) if diagnostics_enabled else None
        self._primary_profile_manager = (
            PrimaryProfileOfficeManager(
                soffice_path=self._soffice_path,
                process_factory=self._process_factory,
                connector=self._connect,
                profile_root=primary_profile_root,
                probe=primary_profile_probe,
                headless=self._headless,
            )
            if use_primary_profile else None
        )

    def shutdown(self) -> None:
        """Shut down the adapter-owned primary-profile process after all leases release."""
        if self._primary_profile_manager is not None:
            self._primary_profile_manager.shutdown()

    def _record_lifecycle(
        self,
        session_id: str | None,
        event: str,
        *,
        process: object | None = None,
    ) -> None:
        """Write value-free lifecycle metadata and optional owned process identity."""
        if self._diagnostics is None or session_id is None:
            return
        try:
            process_pid = getattr(process, "pid", None)
            process_fields: dict[str, int] = {}
            if type(process_pid) is int and process_pid > 0:
                # Every production launch uses start_new_session=True, so its
                # Popen PID is also the private process-group ID.
                process_fields = {
                    "process_pid": process_pid,
                    "process_group_id": process_pid,
                }
            self._diagnostics.write_office_lifecycle_event(
                session_id=session_id,
                event=event,
                **process_fields,
            )
        except Exception:
            return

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
            process_alive = (
                self._primary_profile_manager.is_process_alive(process)
                if self._primary_profile_manager is not None
                else process.poll() is None
            )
            if not process_alive:
                raise RuntimeError("libreoffice_process_exited_before_uno_ready")
            try:
                return resolver.resolve(target)
            except Exception as exc:
                last_error = exc
                time.sleep(self._poll_interval)
        raise RuntimeError("libreoffice_uno_connection_timeout") from last_error

    def open_document(
        self,
        request: EditWordDocumentRequest,
        *,
        on_modified: Callable[[], int],
        on_saved: Callable[[], None],
    ) -> object:
        """Open the captured Word payload and attach isolated UNO listeners.

        Apply only exact, unique text fields whose IDs match existing Writer
        custom properties or verified DocInfo.Custom result-text anchors.
        Ambiguous/unmapped fields and all image/signData fields remain untouched.
        """
        work_dir = Path(tempfile.mkdtemp(prefix="emwat-lo-"))
        staged_signature_segments: list[StagedExternalParameterSegment] = []
        signature_staging_error: str | None = None
        # The native caller decodes each signData segment, writes qualifying
        # payload bytes to a temporary .jpg-suffixed file, then passes that
        # path to ImageGear. Stage the same bounded input in this session's
        # private work directory. This does not yet assign a Writer graphic:
        # the same-document Word-field-to-Writer-anchor crosswalk is separate.
        for binding in request.external_parameter_bindings:
            if binding.parameter_id != "signData":
                continue
            if not (binding.mimetype or "").casefold().startswith("image/"):
                continue
            try:
                decoded_segments = decode_external_parameter_segments(binding)
                staged_signature_segments.extend(
                    stage_external_parameter_segments(
                        decoded_segments,
                        work_dir / "signature-assets" / f"field-{binding.field_index}",
                    )
                )
            except (ExternalParameterResolutionError, OSError, TypeError, ValueError):
                for staged in staged_signature_segments:
                    staged.path.unlink(missing_ok=True)
                staged_signature_segments.clear()
                signature_staging_error = "external_signature_staging_unavailable"
                break

        process: subprocess.Popen[bytes] | None = None
        lease: OfficeProcessLease | None = None
        document: object | None = None
        recovery_session_id: str | None = None
        handle: _OfficeHandle | None = None
        try:
            recovery_session_id = self._recovery_store.create_session()
            acquire_recovery_lease = getattr(
                self._recovery_store, "acquire_session_lease", None
            )
            if callable(acquire_recovery_lease):
                acquire_recovery_lease(recovery_session_id)
            self._record_lifecycle(recovery_session_id, "request_accepted")
            extension = _source_extension(request.document_bytes)
            source_path = work_dir / ("incoming" + extension)
            saved_state_path = work_dir / "last-saved.doc"
            profile_path = work_dir / "profile"
            source_path.write_bytes(request.document_bytes)
            if self._primary_profile_manager is not None:
                lease = self._primary_profile_manager.acquire()
                process = lease.process
                port = lease.port
                context = lease.context
                desktop = lease.desktop
                self._record_lifecycle(
                    recovery_session_id, "shared_process_attached", process=process
                )
            else:
                port = _unused_loopback_port()
                accept = (
                    f"--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ServiceManager"
                )
                profile_url = _file_url(profile_path)
                process = self._process_factory(
                    [
                        self._soffice_path,
                        accept,
                        "--norestore",
                        "--nodefault",
                        *(["--headless"] if self._headless else []),
                        "--nofirststartwizard",
                        f"-env:UserInstallation={profile_url}",
                    ],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                self._record_lifecycle(recovery_session_id, "process_started", process=process)
                context = self._connect(port, process)
                self._record_lifecycle(recovery_session_id, "uno_connected")
                manager = context.ServiceManager
                desktop = manager.createInstanceWithContext(
                    "com.sun.star.frame.Desktop", context
                )
            uno = self._uno_runtime()
            properties = (
                self._property(uno, "Hidden", self._headless),
                self._property(uno, "ReadOnly", request.config.open_read_only),
                self._property(uno, "MacroExecutionMode", 4),  # NEVER_EXECUTE
                self._property(uno, "UpdateDocMode", 3),  # NO_UPDATE
            )
            document = desktop.loadComponentFromURL(
                _file_url(source_path), "_blank", 0, properties
            )
            if document is None:
                raise RuntimeError("libreoffice_failed_to_open_document")
            self._record_lifecycle(recovery_session_id, "document_loaded")
            protection_report = inspect_writer_protection(document)
            # A failed/incomplete inspection is not proof that the document is
            # unprotected. Fail closed: preserve the incoming Word bytes and
            # never perform automatic WordConfig writes until protection state
            # is positively established as unprotected.
            protection_state_safe_for_auto_writes = protection_allows_automatic_writes(
                protection_report
            )

            snapshot_properties = (
                self._property(uno, "FilterName", "MS Word 97"),
                self._property(uno, "Overwrite", True),
            )
            word_config_apply_report = None
            word_config_apply_error = None
            if request.config.is_editable and not protection_state_safe_for_auto_writes:
                # Word's Restrict Editing / legacy ProtectForm state is separate
                # from the EMWAT status and the file-open ReadOnly flag. Do not
                # bypass it with automatic WordConfig field writes.
                word_config_apply_error = (
                    "document_protection_unknown"
                    if not protection_report.inspection_available
                    else "document_protected"
                )
            elif request.config.is_editable:
                try:
                    writer_catalog = inspect_writer_document(document)
                    word_config_apply_report = apply_exact_word_config_fields(
                        document, request.config, writer_catalog
                    )
                except Exception:
                    # Field application is best-effort; never block opening the letter
                    # or retain UNO exception text that may contain document details.
                    word_config_apply_error = "word_config_field_update_unavailable"
            else:
                # Viewing a protected/unknown-state letter must be non-mutating.
                # The read-only Writer load property is applied above; do not
                # inspect-and-write custom properties or result-text anchors.
                word_config_apply_error = "document_read_only"

            # Editable sessions need a Writer-exported baseline after the
            # evidence-backed initial field fill. Read-only/unknown-state
            # sessions must never be saved or re-serialized by Writer: retain
            # the exact incoming Word bytes and return them unchanged on close.
            if request.config.is_editable and protection_state_safe_for_auto_writes:
                document.storeToURL(_file_url(saved_state_path), snapshot_properties)
                if not saved_state_path.is_file():
                    raise RuntimeError("libreoffice_initial_saved_state_missing")
                initial_saved_payload = saved_state_path.read_bytes()
                if not initial_saved_payload.startswith(_CFB_SIGNATURE):
                    raise RuntimeError("libreoffice_initial_saved_state_invalid")
            else:
                saved_state_path.write_bytes(request.document_bytes)
                initial_saved_payload = request.document_bytes
            # Publish a recovery baseline immediately. Read-only sessions use
            # the original payload; they do not need periodic Writer snapshots.
            self._recovery_store.save_snapshot(
                recovery_session_id, initial_saved_payload
            )
            self._record_lifecycle(recovery_session_id, "initial_snapshot_saved")
            handle = _OfficeHandle(
                process=process,
                document=document,
                close_listener=None,  # attached below once callback is available
                work_dir=work_dir,
                recovery_session_id=recovery_session_id,
                read_only=request.config.open_read_only,
                process_lease=lease,
                shared_process=lease is not None,
            )
            handle.snapshot_properties = snapshot_properties
            handle.saved_document_path = saved_state_path
            handle.saved_state_is_original = (
                not request.config.is_editable or not protection_state_safe_for_auto_writes
            )
            handle.word_config_apply_report = word_config_apply_report
            handle.word_config_apply_error = word_config_apply_error
            handle.word_protection_report = protection_report
            handle.staged_signature_segments = tuple(staged_signature_segments)
            handle.signature_staging_error = signature_staging_error
            set_modified = getattr(document, "setModified", None)
            if callable(set_modified):
                try:
                    set_modified(False)
                except Exception:
                    pass
            # Stage-A inventories are read-only. A separate exact-end-anchor
            # signature materialization may update only an existing graphic
            # transiently; any mapping failure must never block document open.
            self._capture_word_writer_evidence(
                handle,
                request.config,
                request.external_parameter_bindings,
                request.extra_parameters,
            )
            close_listener = _DocumentCloseListener(
                document,
                _file_url(saved_state_path),
                handle.mark_closed,
                snapshot_properties,
                handle.snapshot_lock,
                handle.recovery_stop,
                handle.close_trace,
            )
            handle.close_listener = close_listener
            def on_writer_modified() -> int:
                try:
                    return on_modified()
                finally:
                    if request.config.is_editable and not protection_state_safe_for_auto_writes:
                        # Protected or unknown-state documents are not reserialized just to
                        # create a baseline. Start periodic recovery only after
                        # Writer reports a real user modification (for example,
                        # after the user unlocks or fills an allowed form field).
                        try:
                            self._start_recovery_worker(handle)
                        except Exception:
                            handle.recovery_error = RuntimeError(
                                "recovery_worker_start_failed"
                            )

            modify_listener = _ModifyListener(on_writer_modified)
            save_listener = _DocumentEventListener(
                lambda: self._capture_confirmed_saved_state(handle, on_saved),
                handle.close_trace,
            )
            modify_proxy = _uno_listener_proxy(
                modify_listener,
                uno_module=uno,
                interface_name="com.sun.star.util.XModifyListener",
                methods=("modified", "disposing"),
            )
            save_proxy = _uno_listener_proxy(
                save_listener,
                uno_module=uno,
                interface_name="com.sun.star.document.XDocumentEventListener",
                methods=("documentEventOccured", "disposing"),
            )
            close_proxy = _uno_listener_proxy(
                close_listener,
                uno_module=uno,
                interface_name="com.sun.star.util.XCloseListener",
                methods=("queryClosing", "notifyClosing", "notifyClosed", "disposing"),
            )
            document.addModifyListener(modify_proxy)
            document.addDocumentEventListener(save_proxy)
            document.addCloseListener(close_proxy)
            # Keep strong references: PyUNO listeners must outlive their registrations.
            handle.modify_listener = modify_listener
            handle.modify_proxy = modify_proxy
            handle.save_listener = save_listener
            handle.save_proxy = save_proxy
            handle.close_proxy = close_proxy
            handle.desktop = desktop
            handle.source_path = source_path
            handle.profile_path = profile_path
            handle.context = context
            if request.config.is_editable and protection_state_safe_for_auto_writes:
                self._start_recovery_worker(handle)
            return handle
        except Exception:
            self._record_lifecycle(recovery_session_id, "open_failed")
            if process is not None:
                process_alive = (
                    self._primary_profile_manager.is_process_alive(process)
                    if lease is not None and self._primary_profile_manager is not None
                    else process.poll() is None
                )
                if not process_alive:
                    self._record_lifecycle(
                        recovery_session_id, "process_exited", process=process
                    )
            self._record_lifecycle(recovery_session_id, "cleanup_started", process=process)
            if handle is not None:
                handle.recovery_stop.set()
                if handle.recovery_thread is not None and handle.recovery_thread.is_alive():
                    handle.recovery_thread.join(timeout=2)
            if lease is not None:
                if document is not None:
                    try:
                        document.close(True)
                    except Exception:
                        try:
                            document.dispose()
                        except Exception:
                            # Keep the lease active: the shared process must not
                            # shut down while a partially opened document may live.
                            self._record_lifecycle(
                                recovery_session_id, "partial_document_close_failed",
                                process=process,
                            )
                            raise RuntimeError("libreoffice_partial_document_close_failed")
                self._primary_profile_manager.release(lease)
            elif process is not None:
                try:
                    _stop_process(process, terminate_timeout=3, kill_timeout=2)
                except Exception:
                    self._record_lifecycle(
                        recovery_session_id, "cleanup_failed", process=process
                    )
                    raise
            shutil.rmtree(work_dir, ignore_errors=True)
            if recovery_session_id is not None:
                try:
                    release_recovery_lease = getattr(
                        self._recovery_store, "release_session_lease", None
                    )
                    if callable(release_recovery_lease):
                        release_recovery_lease(recovery_session_id)
                    if not self._recovery_store.has_snapshot(recovery_session_id):
                        self._recovery_store.remove_session(recovery_session_id)
                except Exception:
                    pass
            self._record_lifecycle(
                recovery_session_id, "cleanup_completed", process=process
            )
            raise

    def _capture_confirmed_saved_state(
        self,
        handle: _OfficeHandle,
        on_saved: Callable[[], None],
    ) -> None:
        """Atomically retain the document bytes after a confirmed Writer save."""
        destination = handle.saved_document_path
        if destination is None:
            handle.saved_snapshot_error = RuntimeError("saved_state_path_missing")
            return
        temporary = destination.with_name("last-saved.pending.doc")
        try:
            with handle.snapshot_lock:
                if handle.saved_snapshot_in_progress:
                    return
                handle.saved_snapshot_in_progress = True
                try:
                    handle.document.storeToURL(_file_url(temporary), handle.snapshot_properties)
                    if not temporary.is_file():
                        raise RuntimeError("confirmed_saved_state_export_missing")
                    if not temporary.read_bytes().startswith(_CFB_SIGNATURE):
                        raise RuntimeError("confirmed_saved_state_export_invalid")
                    temporary.replace(destination)
                    handle.saved_state_is_original = False
                    handle.saved_snapshot_error = None
                    try:
                        self._recovery_store.save_snapshot(
                            handle.recovery_session_id, destination.read_bytes()
                        )
                        handle.recovery_error = None
                    except Exception as recovery_exc:
                        # The Word save is confirmed even if the separate
                        # recovery store is temporarily unavailable.
                        handle.recovery_error = recovery_exc
                finally:
                    handle.saved_snapshot_in_progress = False
            handle.close_trace.record("saved_state_succeeded")
        except Exception as exc:
            handle.saved_snapshot_error = exc
            handle.close_trace.record("saved_state_failed")
            return
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass
        on_saved()

    def _start_recovery_worker(self, handle: _OfficeHandle) -> None:
        """Start periodic snapshots once the document is safe to serialize."""
        with handle.recovery_thread_lock:
            if (
                handle.recovery_thread is not None
                or handle.recovery_stop.is_set()
                or handle.closed.is_set()
            ):
                return
            worker = Thread(
                target=self._recovery_loop,
                args=(handle,),
                name=f"emwat-recovery-{handle.recovery_session_id[:8]}",
                daemon=True,
            )
            handle.recovery_thread = worker
            try:
                worker.start()
            except Exception:
                handle.recovery_thread = None
                raise

    def _recovery_loop(self, handle: _OfficeHandle) -> None:
        """Persist an owner-only snapshot every interval while the document is open."""
        temporary_path = handle.work_dir / "recovery-snapshot.doc"
        while not handle.recovery_stop.wait(self._recovery_interval):
            try:
                with handle.snapshot_lock:
                    if handle.recovery_stop.is_set():
                        break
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

    def inspect_close_lifecycle_trace(
        self,
        handle: object,
    ) -> tuple[CloseLifecycleEvent, ...]:
        """Return fixed-name close/save callback metadata without document data."""
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        return handle.close_trace.snapshot()

    def inspect_document(self, handle: object) -> WriterDocumentCatalog:
        """Inventory Writer structure without exposing document text or values."""
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        with handle.snapshot_lock:
            return inspect_writer_document(handle.document)

    def _capture_word_writer_evidence(
        self,
        handle: _OfficeHandle,
        config: WordDocumentConfig,
        external_parameter_bindings: tuple[object, ...] = (),
        auxiliary_parameters: Mapping[str, str] | None = None,
    ) -> None:
        """Capture value-free inventories and apply only exact transient signature graphics."""
        handle.word_writer_evidence = None
        handle.word_writer_evidence_error = None
        handle.template_mapping_inventory = None
        handle.template_mapping_inventory_error = None
        handle.word_image_mapping_inventory = None
        handle.word_image_mapping_inventory_error = None
        handle.word_asset_inventory = None
        handle.word_asset_inventory_error = None
        handle.word_config_field_catalog = None
        handle.word_config_field_catalog_error = None
        try:
            handle.word_config_field_catalog = build_word_config_field_catalog(
                tuple(field.field_id for field in config.fields)
            )
        except Exception:
            handle.word_config_field_catalog_error = "word_config_field_catalog_unavailable"

        try:
            handle.word_asset_inventory = inspect_word_assets(config, strict=False)
        except WriterAssetMappingError as exc:
            # These allowlisted codes are fixed by word_assets.py. Never persist
            # exception text outside this closed set: it could contain payload data.
            code = str(exc)
            handle.word_asset_inventory_error = (
                code if code in _SAFE_ASSET_INVENTORY_ERROR_CODES
                else "word_asset_inventory_unavailable"
            )
        except Exception:
            # Keep unexpected parser/runtime failures value-free and non-blocking.
            handle.word_asset_inventory_error = "word_asset_inventory_unavailable"

        catalog = None
        try:
            with handle.snapshot_lock:
                catalog = inspect_writer_document(handle.document)
        except Exception:
            # Do not retain UNO exception text: it can contain document details.
            # Still persist the partial request/asset metadata report below.
            handle.word_writer_evidence_error = "writer_inventory_unavailable"
            handle.template_mapping_inventory_error = "writer_inventory_unavailable"

        if catalog is not None:
            try:
                handle.word_writer_evidence = build_word_writer_evidence_report(
                    config, catalog
                )
            except Exception:
                handle.word_writer_evidence_error = "writer_evidence_unavailable"

            try:
                handle.template_mapping_inventory = inspect_template_mapping(
                    config, catalog
                )
            except Exception:
                # Keep diagnostic status value-free; never retain document content.
                handle.template_mapping_inventory_error = "template_mapping_inventory_unavailable"

            try:
                handle.word_image_mapping_inventory = inspect_word_image_mapping(
                    config, catalog
                )
            except Exception:
                handle.word_image_mapping_inventory_error = "word_image_mapping_inventory_unavailable"

        self._apply_staged_signature_graphics(handle)

        # Local, metadata-only, and best-effort; report even when Writer inspection fails.
        if self._diagnostics is not None:
            try:
                self._diagnostics.write_open_report(
                    session_id=handle.recovery_session_id,
                    evidence=handle.word_writer_evidence,
                    evidence_error=handle.word_writer_evidence_error,
                    template_mapping=handle.template_mapping_inventory,
                    template_mapping_error=handle.template_mapping_inventory_error,
                    image_mapping=handle.word_image_mapping_inventory,
                    image_mapping_error=handle.word_image_mapping_inventory_error,
                    asset_inventory=handle.word_asset_inventory,
                    asset_inventory_error=handle.word_asset_inventory_error,
                    field_catalog=handle.word_config_field_catalog,
                    field_catalog_error=handle.word_config_field_catalog_error,
                    word_config_apply_report=handle.word_config_apply_report,
                    word_config_apply_error=handle.word_config_apply_error,
                    external_parameter_bindings=external_parameter_bindings,
                    word_config_fields=config.fields,
                    auxiliary_parameters=auxiliary_parameters,
                    signature_image_application_status=handle.signature_graphic_application_status,
                    signature_image_application_error=handle.signature_graphic_application_error,
                    signature_image_targets=handle.signature_graphic_application_targets,
                )
            except Exception:
                handle.word_writer_evidence_error = (
                    handle.word_writer_evidence_error or "local_diagnostic_write_failed"
                )

    def _apply_staged_signature_graphics(self, handle: _OfficeHandle) -> None:
        """Materialize only images with a unique, exact Writer twin-end anchor.

        This is a transient in-memory display update. The incoming Word bytes
        remain the export baseline for read-only sessions; no image is saved
        back unless a later, explicit user save occurs in an editable session.
        """
        handle.signature_graphic_application_targets = ()
        handle.signature_graphic_application_error = None
        if handle.signature_staging_error is not None:
            handle.signature_graphic_application_status = "staging_failed"
            handle.signature_graphic_application_error = "signature_staging_failed"
            return
        if not handle.staged_signature_segments:
            handle.signature_graphic_application_status = "no_staged_segments"
            return
        # The native helper stores actual Word Fields indices beside its path
        # list. Do not equate accepted segment order with Writer twin occurrence
        # order until GetDocFieldIndex has been fully cross-walked.
        handle.signature_graphic_application_status = "skipped_no_exact_mapping"
        handle.signature_graphic_application_error = (
            "signature_segment_occurrence_mapping_unverified"
        )
        return
        if (
            handle.word_asset_inventory is None
            or handle.word_image_mapping_inventory is None
        ):
            handle.signature_graphic_application_status = "inventory_unavailable"
            handle.signature_graphic_application_error = "signature_inventory_unavailable"
            return
        try:
            updates = build_staged_writer_graphic_updates(
                handle.staged_signature_segments,
                handle.word_image_mapping_inventory.candidates,
                handle.word_asset_inventory,
            )
            if not updates:
                handle.signature_graphic_application_status = "skipped_no_exact_mapping"
                return
            with handle.snapshot_lock:
                targets = apply_writer_graphic_updates(
                    handle.document,
                    updates,
                    handle.work_dir / "mapped-assets",
                )
                set_modified = getattr(handle.document, "setModified", None)
                if callable(set_modified):
                    set_modified(False)
            handle.signature_graphic_application_targets = tuple(targets)
            handle.signature_graphic_application_status = "applied_transiently"
        except WriterAssetMappingError as exc:
            code = str(exc)
            handle.signature_graphic_application_status = (
                "skipped_no_exact_mapping"
                if code.startswith("signature_twin_")
                or code in {
                    "signature_segment_occurrence_gap",
                    "signature_twin_candidate_count_mismatch",
                }
                else "failed"
            )
            handle.signature_graphic_application_error = (
                code if code in _SAFE_SIGNATURE_GRAPHIC_ERROR_CODES
                else "signature_graphic_update_failed"
            )
        except KeyError:
            handle.signature_graphic_application_status = "failed"
            handle.signature_graphic_application_error = "signature_graphic_target_not_found"
        except Exception:
            handle.signature_graphic_application_status = "failed"
            handle.signature_graphic_application_error = "signature_graphic_update_failed"

    def audit_word_writer_evidence(
        self,
        handle: object,
        config: WordDocumentConfig,
    ) -> WordWriterEvidenceReport:
        """Compare request metadata with Writer structure without mutation."""
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        if not isinstance(config, WordDocumentConfig):
            raise TypeError("invalid_word_document_config")
        with handle.snapshot_lock:
            catalog = inspect_writer_document(handle.document)
            return build_word_writer_evidence_report(config, catalog)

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
        with handle.snapshot_lock:
            set_custom_document_properties(handle.document, updates)
            if updates:
                refresh_writer_text_fields(handle.document)

    def apply_word_config_text_fields(
        self,
        handle: object,
        config: WordDocumentConfig,
        target_names_by_field_index: object,
    ) -> tuple[str, ...]:
        """Apply explicitly mapped WordConfig text fields to existing Writer properties.

        The field-index-to-property-name map must come from verified fixture
        evidence. This method performs no name matching or positional pairing.
        """
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        updates = build_word_config_text_updates(
            config, target_names_by_field_index
        )
        mapping = as_custom_property_update_mapping(updates)
        if mapping:
            self.apply_custom_property_updates(handle, mapping)
        return tuple(mapping)

    def apply_word_config_text_ranges(
        self,
        handle: object,
        config: WordDocumentConfig,
        target_ranges_by_field_index: object,
    ) -> tuple[int, ...]:
        """Apply decoded WordConfig text to explicitly mapped Writer XTextRanges.

        The caller must provide stable, non-overlapping ranges obtained from
        verified template fixtures. This method performs no field-name,
        bookmark, positional, or enumeration-order inference. It does not
        refresh fields afterward because these are direct range replacements.
        """
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        updates = build_word_config_text_range_updates(
            config, target_ranges_by_field_index
        )
        with handle.snapshot_lock:
            set_writer_text_ranges(tuple(
                (item.target_range, item.value) for item in updates
            ))
        return tuple(item.field_index for item in updates)

    def apply_writer_graphic_updates(
        self,
        handle: object,
        updates: object,
    ) -> tuple[str, ...]:
        """Apply explicit image-field-to-existing-graphic bindings.

        The caller must provide evidence-backed target names. This method
        preserves the existing Writer graphic anchors and frame geometry.
        Staged image files live inside the private office session directory.
        """
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        asset_directory = handle.work_dir / "mapped-assets"
        with handle.snapshot_lock:
            return apply_writer_graphic_updates(
                handle.document, updates, asset_directory
            )

    def apply_word_image_fields(
        self,
        handle: object,
        target_names_by_field_index: object,
    ) -> tuple[str, ...]:
        """Apply image fields through an explicit, evidence-backed target map.

        Duplicate XML IDs are disambiguated by source field index. No target
        is inferred from a field name, signer slot, or image position.
        """
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        inventory = handle.word_asset_inventory
        if inventory is None:
            raise RuntimeError(
                handle.word_asset_inventory_error or "word_asset_inventory_unavailable"
            )
        updates = build_writer_graphic_updates(
            inventory, target_names_by_field_index
        )
        return self.apply_writer_graphic_updates(handle, updates)

    def wait_for_close(self, handle: object) -> OfficeCloseEvent:
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        deadline = (
            time.monotonic() + self._close_timeout
            if self._close_timeout is not None
            else None
        )
        while not handle.closed.wait(self._poll_interval):
            process_alive = (
                self._primary_profile_manager.is_process_alive(handle.process)
                if handle.shared_process and self._primary_profile_manager is not None
                else handle.process.poll() is None
            )
            if not process_alive:
                self._record_lifecycle(handle.recovery_session_id, "process_exited")
                self._cleanup(handle)
                raise RuntimeError("libreoffice_exited_without_document_close")
            if deadline is not None and time.monotonic() >= deadline:
                self._record_lifecycle(handle.recovery_session_id, "close_timeout")
                self._cleanup(handle)
                raise RuntimeError("libreoffice_close_timeout")
        self._record_lifecycle(handle.recovery_session_id, "document_closed")
        handle.recovery_stop.set()
        if handle.recovery_thread is not None:
            handle.recovery_thread.join(timeout=self._connect_timeout)
            if handle.recovery_thread.is_alive():
                self._cleanup(handle)
                raise RuntimeError("libreoffice_recovery_thread_timeout")
        if handle.close_listener is None:
            self._cleanup(handle)
            raise RuntimeError("libreoffice_close_listener_missing")
        if handle.saved_snapshot_error is not None:
            error = handle.saved_snapshot_error
            self._cleanup(handle)
            raise RuntimeError("libreoffice_confirmed_saved_state_failed") from error
        if handle.saved_document_path is None or not handle.saved_document_path.is_file():
            self._cleanup(handle)
            raise RuntimeError("libreoffice_confirmed_saved_state_missing")
        return OfficeCloseEvent(CloseDisposition.CLOSED)

    def export_final_document(self, handle: object) -> bytes:
        if not isinstance(handle, _OfficeHandle):
            raise TypeError("invalid_libreoffice_handle")
        output_path = handle.saved_document_path
        if output_path is None:
            raise RuntimeError("libreoffice_confirmed_saved_state_missing")
        try:
            payload = output_path.read_bytes()
            if not payload.startswith(_CFB_SIGNATURE) and not (
                (handle.read_only or handle.saved_state_is_original)
                and payload.startswith(_ZIP_SIGNATURES)
            ):
                raise RuntimeError("libreoffice_export_not_supported_word_container")
            self._record_lifecycle(handle.recovery_session_id, "export_completed")
            handle.export_succeeded = True
            # Recovery lease release and empty-session removal are centralized
            # in _cleanup, after the document/process lease is safely closed.
            return payload
        finally:
            self._cleanup(handle)

    def _cleanup(self, handle: _OfficeHandle) -> None:
        process = handle.process
        self._record_lifecycle(
            handle.recovery_session_id, "cleanup_started", process=process
        )
        handle.recovery_stop.set()
        if handle.recovery_thread is not None:
            handle.recovery_thread.join(timeout=2)
        if handle.shared_process:
            if (
                not handle.closed.is_set()
                and self._primary_profile_manager is not None
                and self._primary_profile_manager.is_process_alive(process)
            ):
                # A timeout or missing close callback is not proof that the
                # document has closed. Keep its lease and work directory so
                # service shutdown cannot terminate a live Writer session.
                self._record_lifecycle(
                    handle.recovery_session_id, "cleanup_deferred_document_still_open",
                    process=process,
                )
                raise RuntimeError("libreoffice_shared_document_still_open")
            if handle.process_lease is not None:
                try:
                    assert self._primary_profile_manager is not None
                    self._primary_profile_manager.release(handle.process_lease)
                    handle.process_lease = None
                except Exception:
                    self._record_lifecycle(
                        handle.recovery_session_id, "lease_release_failed", process=process
                    )
                    raise
        else:
            try:
                _stop_process(process, terminate_timeout=5, kill_timeout=2)
            except Exception:
                self._record_lifecycle(
                    handle.recovery_session_id, "cleanup_failed", process=process
                )
                raise
        shutil.rmtree(handle.work_dir, ignore_errors=True)
        # The document is confirmed closed and its office-process lease has
        # been released/stopped above. Drop the recovery lease before attempting
        # ordinary removal; never bypass the store's active-session invariant.
        release_recovery_lease = getattr(
            self._recovery_store, "release_session_lease", None
        )
        if callable(release_recovery_lease):
            try:
                release_recovery_lease(handle.recovery_session_id)
            except Exception as exc:
                handle.recovery_error = exc
        try:
            # A successfully returned final document makes its periodic
            # recovery snapshot obsolete. On every failed/ambiguous close or
            # export path, retain a real snapshot for the Recovery UI.
            if handle.export_succeeded or not self._recovery_store.has_snapshot(
                handle.recovery_session_id
            ):
                self._recovery_store.remove_session(handle.recovery_session_id)
        except Exception as exc:
            handle.recovery_error = exc
        self._record_lifecycle(
            handle.recovery_session_id, "cleanup_completed", process=process
        )


__all__ = ["LibreOfficeAdapter"]
