"""Owned LibreOffice process manager for the user's primary profile.

The manager is deliberately conservative: it starts only when the read-only
profile probe reports the primary profile as available. It never removes lock
files, attaches to an unverified desktop process, or terminates a process it
did not start. Document sessions share the returned UNO context/desktop; each
lease is released independently while the process remains alive.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import fcntl
import hashlib
import os
import stat
import signal
import socket
import subprocess
import time
import uuid
from threading import RLock
from typing import Callable

from emwat_linux.primary_profile_probe import (
    PrimaryProfileProbe,
    default_primary_profile_root,
    probe_primary_profile,
)




def _process_group_has_live_members(process_group_id: int) -> bool:
    """Check for non-zombie members of a manager-owned process group."""
    try:
        entries = tuple(Path("/proc").iterdir())
    except OSError:
        try:
            os.killpg(process_group_id, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    for entry in entries:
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
        if len(fields) < 3 or fields[0] in ("Z", "X"):
            continue
        try:
            group_id = int(fields[2])
        except ValueError:
            continue
        if group_id == process_group_id:
            return True
    return False


def _validate_primary_profile_path(profile_root: Path) -> None:
    """Require the initialized profile and its registry to belong to this UID."""
    expected = (
        (profile_root, stat.S_ISDIR),
        (profile_root / "user", stat.S_ISDIR),
        (profile_root / "user" / "registrymodifications.xcu", stat.S_ISREG),
    )
    for path, expected_type in expected:
        try:
            metadata = path.lstat()
        except OSError as exc:
            raise PrimaryProfileConflict("profile_path_unavailable") from exc
        if (
            stat.S_ISLNK(metadata.st_mode)
            or not expected_type(metadata.st_mode)
            or metadata.st_uid != os.getuid()
            or metadata.st_mode & stat.S_IWOTH
        ):
            raise PrimaryProfileConflict("unsafe_profile_path")


class PrimaryProfileConflict(RuntimeError):
    """The user's primary profile cannot safely be claimed by this manager."""

    def __init__(self, status: str) -> None:
        self.status = status
        super().__init__(f"primary_profile_unavailable:{status}")


@dataclass(frozen=True)
class OfficeProcessLease:
    """A document's reference to the manager-owned office process."""

    token: str
    process: subprocess.Popen[bytes]
    port: int
    context: object
    desktop: object


class PrimaryProfileOfficeManager:
    """Own one persistent visible LibreOffice process on the primary profile.

    The connector callback must resolve the manager's loopback UNO socket and
    return its component context. It is injected so this module can be tested
    without importing PyUNO. The manager owns process lifetime; callers own
    document lifetime and must release every lease after closing a document.
    """

    def __init__(
        self,
        *,
        soffice_path: str = "soffice",
        profile_root: str | Path | None = None,
        process_factory: Callable[..., subprocess.Popen[bytes]] = subprocess.Popen,
        connector: Callable[[int, subprocess.Popen[bytes]], object],
        probe: Callable[..., PrimaryProfileProbe] = probe_primary_profile,
        profile_initializer: Callable[[Path], object] | None = None,
        headless: bool = False,
    ) -> None:
        if not isinstance(headless, bool):
            raise TypeError("headless_must_be_boolean")
        self._soffice_path = soffice_path
        self._profile_root = (
            Path(profile_root).expanduser()
            if profile_root is not None
            else default_primary_profile_root()
        )
        self._process_factory = process_factory
        self._connector = connector
        self._probe = probe
        self._profile_initializer = profile_initializer
        self._headless = headless
        self._lock = RLock()
        self._process: subprocess.Popen[bytes] | None = None
        self._port: int | None = None
        self._context: object | None = None
        self._desktop: object | None = None
        self._leases: dict[str, OfficeProcessLease] = {}
        self._owns_process = False
        self._ownership_lock_fd: int | None = None
        profile_key = hashlib.sha256(
            str(self._profile_root.resolve(strict=False)).encode("utf-8")
        ).hexdigest()[:20]
        state_home = Path(
            os.environ.get("XDG_STATE_HOME", str(Path.home() / ".local" / "state"))
        ).expanduser()
        self._ownership_lock_path = (
            state_home / "emwat-linux" / f"primary-profile-{profile_key}.lock"
        )

    @property
    def profile_root(self) -> Path:
        return self._profile_root

    @property
    def active_session_count(self) -> int:
        with self._lock:
            return len(self._leases)

    @property
    def process_owned(self) -> bool:
        with self._lock:
            return self._owns_process

    def acquire(self) -> OfficeProcessLease:
        """Return a lease on the shared process, starting it once if needed."""
        with self._lock:
            if self._process is not None and self.is_process_alive(self._process):
                # A previous startup may have failed while its owned process
                # resisted cleanup. Keep ownership for explicit shutdown/retry,
                # but never issue a lease without a fully initialized UNO
                # context and desktop.
                if self._context is None or self._desktop is None or self._port is None:
                    raise RuntimeError("primary_office_startup_cleanup_pending")
                return self._new_lease()
            if self._leases:
                raise RuntimeError("primary_office_process_lost_with_active_sessions")
            self._reset_dead_process()
            self._acquire_ownership_lock()
            try:
                report = self._probe(self._profile_root)
                if report.status == "not_found":
                    self._initialize_missing_profile()
                    report = self._probe(self._profile_root)
                if not report.available:
                    raise PrimaryProfileConflict(report.status)
                if self._probe is probe_primary_profile:
                    _validate_primary_profile_path(self._profile_root)
                self._start()
                return self._new_lease()
            except Exception:
                # A timed-out startup cleanup keeps both process ownership and
                # the inter-process lock. All other failures release the lock.
                if not self.is_process_alive():
                    self._release_ownership_lock()
                raise

    def _initialize_missing_profile(self) -> None:
        """Create a genuinely absent profile without resetting an existing one.

        A partial/not-initialized profile is deliberately not repaired here:
        it may contain user preferences that cannot safely be reconstructed.
        The headless terminate-after-init pass lets LibreOffice create its
        standard profile structure before the persistent shared process starts.
        """
        if self._profile_initializer is not None:
            self._profile_initializer(self._profile_root)
            return
        command = [
            self._soffice_path,
            "--headless",
            "--terminate_after_init",
            "--norestore",
            "--nodefault",
            "--nofirststartwizard",
            f"-env:UserInstallation={self._profile_root.resolve(strict=False).as_uri()}",
        ]
        try:
            result = subprocess.run(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise PrimaryProfileConflict("profile_initialization_timeout") from exc
        if result.returncode != 0:
            raise PrimaryProfileConflict("profile_initialization_failed")

    def _acquire_ownership_lock(self) -> None:
        """Serialize primary-profile startup across service processes."""
        if self._ownership_lock_fd is not None:
            return
        lock_dir = self._ownership_lock_path.parent
        lock_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
        if lock_dir.is_symlink():
            raise PrimaryProfileConflict("unsafe_manager_state")
        directory_stat = lock_dir.stat()
        if directory_stat.st_uid != os.getuid() or not stat.S_ISDIR(directory_stat.st_mode):
            raise PrimaryProfileConflict("unsafe_manager_state")
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(self._ownership_lock_path, flags, 0o600)
        except OSError as exc:
            raise PrimaryProfileConflict("manager_lock_unavailable") from exc
        try:
            lock_stat = os.fstat(descriptor)
            if (
                not stat.S_ISREG(lock_stat.st_mode)
                or lock_stat.st_uid != os.getuid()
                or lock_stat.st_mode & 0o077
            ):
                raise PrimaryProfileConflict("unsafe_manager_lock")
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise PrimaryProfileConflict("manager_owned_by_another_service") from exc
            self._ownership_lock_fd = descriptor
        except Exception:
            os.close(descriptor)
            raise

    def _release_ownership_lock(self) -> None:
        descriptor = self._ownership_lock_fd
        if descriptor is None:
            return
        self._ownership_lock_fd = None
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)

    def is_process_alive(self, process: subprocess.Popen[bytes] | None = None) -> bool:
        """Check the complete owned process group, not only the soffice launcher."""
        with self._lock:
            candidate = process if process is not None else self._process
            if candidate is None:
                return False
            process_group_id = getattr(candidate, "pid", None)
            if type(process_group_id) is int and process_group_id > 0:
                return _process_group_has_live_members(process_group_id)
            return candidate.poll() is None

    def release(self, lease: OfficeProcessLease) -> None:
        """Release one document reference without stopping the shared office."""
        if not isinstance(lease, OfficeProcessLease):
            raise TypeError("invalid_primary_office_lease")
        with self._lock:
            current = self._leases.get(lease.token)
            if current != lease:
                raise RuntimeError("primary_office_lease_not_active")
            del self._leases[lease.token]

    def shutdown(self, *, terminate_timeout: float = 5.0) -> None:
        """Stop only this manager's process, and only after all documents release."""
        with self._lock:
            if self._leases:
                raise RuntimeError("primary_office_has_active_sessions")
            process = self._process
            if process is None:
                self._release_ownership_lock()
                return
            if not self._owns_process:
                raise RuntimeError("refusing_to_stop_unowned_office_process")
            process_group_id = getattr(process, "pid", None)
            if type(process_group_id) is int and process_group_id > 0:
                # The manager created this dedicated session. Stop the complete
                # owned group, not just the soffice launcher; never escalate to
                # SIGKILL because a timeout must preserve ownership for retry.
                try:
                    os.killpg(process_group_id, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                except PermissionError as exc:
                    raise RuntimeError("primary_office_shutdown_not_owned") from exc
                try:
                    process.wait(timeout=terminate_timeout)
                except subprocess.TimeoutExpired as exc:
                    raise RuntimeError("primary_office_shutdown_timeout") from exc
                deadline = time.monotonic() + terminate_timeout
                while True:
                    if not _process_group_has_live_members(process_group_id):
                        break
                    if time.monotonic() >= deadline:
                        raise RuntimeError("primary_office_shutdown_timeout")
                    time.sleep(min(0.02, max(0.0, deadline - time.monotonic())))
            elif process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=terminate_timeout)
                except subprocess.TimeoutExpired as exc:
                    # Do not escalate to SIGKILL: preserve ownership for retry.
                    raise RuntimeError("primary_office_shutdown_timeout") from exc
            self._clear_process_state()
            self._release_ownership_lock()

    def _new_lease(self) -> OfficeProcessLease:
        assert self._process is not None
        assert self._port is not None
        assert self._context is not None
        assert self._desktop is not None
        # A monotonic in-process token avoids collisions without exposing paths
        # or process command lines in diagnostics.
        token = uuid.uuid4().hex
        while token in self._leases:
            token = uuid.uuid4().hex
        lease = OfficeProcessLease(
            token=token,
            process=self._process,
            port=self._port,
            context=self._context,
            desktop=self._desktop,
        )
        self._leases[token] = lease
        return lease

    def _start(self) -> None:
        self._profile_root.mkdir(parents=True, exist_ok=True)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = int(sock.getsockname()[1])
        accept = (
            f"--accept=socket,host=127.0.0.1,port={port};urp;StarOffice.ServiceManager"
        )
        profile_url = self._profile_root.resolve().as_uri()
        command = [
            self._soffice_path,
            accept,
            "--norestore",
            "--nodefault",
            *(["--headless"] if self._headless else []),
            "--nofirststartwizard",
            f"-env:UserInstallation={profile_url}",
        ]
        process = self._process_factory(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        self._process = process
        self._port = port
        self._owns_process = True
        try:
            context = self._connector(port, process)
            if not self.is_process_alive(process):
                raise RuntimeError("primary_office_exited_during_startup")
            manager = context.ServiceManager
            desktop = manager.createInstanceWithContext(
                "com.sun.star.frame.Desktop", context
            )
            if desktop is None:
                raise RuntimeError("primary_office_desktop_unavailable")
            self._context = context
            self._desktop = desktop
        except Exception as startup_error:
            # Only this manager's newly spawned process is eligible for cleanup.
            # If it cannot be reaped, retain ownership metadata so a later
            # shutdown/recovery path can still account for the live process.
            process_group_id = getattr(process, "pid", None)
            if type(process_group_id) is int and process_group_id > 0:
                try:
                    os.killpg(process_group_id, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                except PermissionError as cleanup_error:
                    raise RuntimeError(
                        "primary_office_startup_cleanup_not_owned"
                    ) from cleanup_error
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired as cleanup_error:
                    raise RuntimeError(
                        "primary_office_startup_cleanup_timeout"
                    ) from cleanup_error
                deadline = time.monotonic() + 2
                while _process_group_has_live_members(process_group_id):
                    if time.monotonic() >= deadline:
                        raise RuntimeError("primary_office_startup_cleanup_timeout")
                    time.sleep(min(0.02, max(0.0, deadline - time.monotonic())))
            elif process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired as cleanup_error:
                    raise RuntimeError(
                        "primary_office_startup_cleanup_timeout"
                    ) from cleanup_error
            self._clear_process_state()
            raise startup_error

    def _reset_dead_process(self) -> None:
        if self._process is not None and self.is_process_alive(self._process):
            return
        self._clear_process_state()

    def _clear_process_state(self) -> None:
        self._process = None
        self._port = None
        self._context = None
        self._desktop = None
        self._owns_process = False


__all__ = [
    "OfficeProcessLease",
    "PrimaryProfileConflict",
    "PrimaryProfileOfficeManager",
]
