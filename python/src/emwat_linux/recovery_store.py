"""Private, crash-survivable recovery snapshots for active EMWAT documents.

This is a Linux-native recovery format. It deliberately does not claim
compatibility with the Windows password-protected .easz archive. AES-256-GCM
is available when a trusted caller injects an externally managed key.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import wraps
import base64
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile
import threading
import time
import uuid


_SESSION_ID = re.compile(r"^[0-9a-f]{32}$")
_CFB_SIGNATURE = bytes.fromhex("D0CF11E0A1B11AE1")
_ZIP_SIGNATURES = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
_ENCRYPTED_MAGIC = b"EMWATREC\x01"
_GCM_NONCE_BYTES = 12
_GCM_TAG_BYTES = 16
_MAX_MANIFEST_BYTES = 64 * 1024

# A session may be accessed through more than one store instance in the same
# process (for example, the bridge and recovery UI). Serialize mutations and
# reads by canonical recovery root so manifest publication and old-file
# cleanup cannot interleave and leave a manifest pointing at a deleted file.
_ROOT_LOCKS_GUARD = threading.Lock()
_ROOT_LOCKS: dict[str, threading.RLock] = {}


def _root_lock(root: Path) -> threading.RLock:
    # Resolve existing parent symlinks so two lexical paths to the same
    # recovery directory cannot acquire independent in-process locks.
    key = os.path.realpath(os.fspath(root))
    with _ROOT_LOCKS_GUARD:
        lock = _ROOT_LOCKS.get(key)
        if lock is None:
            lock = threading.RLock()
            _ROOT_LOCKS[key] = lock
        return lock


def _store_locked(method):
    @wraps(method)
    def synchronized(self, *args, **kwargs):
        with self._lock:
            return method(self, *args, **kwargs)
    return synchronized


class RecoveryStoreError(RuntimeError):
    """Raised when a recovery snapshot cannot be safely stored or verified."""


@dataclass(frozen=True)
class RecoverySnapshotInfo:
    session_id: str
    document_name: str
    size_bytes: int
    sha256: str
    updated_at: float
    document_path: Path
    active: bool = False


def _read_snapshot_file(path: Path, max_bytes: int) -> bytes:
    """Read a bounded regular snapshot without following a replaced symlink."""
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise RecoveryStoreError("recovery_snapshot_unavailable") from exc

    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise RecoveryStoreError("recovery_snapshot_unavailable")
        if metadata.st_size > max_bytes:
            raise RecoveryStoreError("recovery_snapshot_too_large")

        stream = os.fdopen(descriptor, "rb")
        descriptor = -1
        with stream:
            payload = stream.read(max_bytes + 1)
        if len(payload) > max_bytes:
            raise RecoveryStoreError("recovery_snapshot_too_large")
        return payload
    finally:
        if descriptor >= 0:
            os.close(descriptor)

def _read_manifest(path: Path) -> dict[str, object]:
    """Read a small regular manifest without following symlinks or unbounded reads."""
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise RecoveryStoreError("recovery_manifest_unavailable") from exc

    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode):
            raise RecoveryStoreError("recovery_manifest_invalid")
        if metadata.st_size > _MAX_MANIFEST_BYTES:
            raise RecoveryStoreError("recovery_manifest_too_large")

        stream = os.fdopen(descriptor, "rb")
        descriptor = -1
        with stream:
            raw = stream.read(_MAX_MANIFEST_BYTES + 1)
        if len(raw) > _MAX_MANIFEST_BYTES:
            raise RecoveryStoreError("recovery_manifest_too_large")
        try:
            manifest = json.loads(raw.decode("utf-8", errors="strict"))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
            raise RecoveryStoreError("recovery_manifest_invalid") from exc
        if not isinstance(manifest, dict):
            raise RecoveryStoreError("recovery_manifest_invalid")
        return manifest
    finally:
        if descriptor >= 0:
            os.close(descriptor)


class RecoverySnapshotStore:
    """Owner-only atomic snapshots under XDG_STATE_HOME or ~/.local/state."""

    def __init__(
        self,
        root: str | Path | None = None,
        *,
        max_snapshot_bytes: int = 128 * 1024 * 1024,
        encryption_key: bytes | None = None,
    ) -> None:
        if type(max_snapshot_bytes) is not int or max_snapshot_bytes <= 0:
            raise ValueError("max_snapshot_bytes must be a positive integer")
        if encryption_key is not None and (
            not isinstance(encryption_key, bytes) or len(encryption_key) != 32
        ):
            raise ValueError("encryption_key must be exactly 32 bytes (AES-256)")
        self.max_snapshot_bytes = max_snapshot_bytes
        self._aesgcm = None
        if encryption_key is not None:
            try:
                from cryptography.hazmat.primitives.ciphers.aead import AESGCM
            except ImportError as exc:
                raise RuntimeError("recovery_encryption_dependency_missing") from exc
            self._aesgcm = AESGCM(encryption_key)
        if root is None:
            state_home = os.environ.get("XDG_STATE_HOME")
            base = Path(state_home).expanduser() if state_home else Path.home() / ".local" / "state"
            root = base / "emwat-linux" / "recovery"
        self.root = Path(root).expanduser()
        self._lock = _root_lock(self.root)
        # Keep one flock descriptor per document session while its Writer
        # document is live. The kernel releases it automatically on crash.
        self._active_session_fds: dict[str, int] = {}

    @_store_locked
    def create_session(self) -> str:
        self._ensure_root()
        session_id = uuid.uuid4().hex
        folder = self._session_dir(session_id)
        folder.mkdir(mode=0o700)
        folder.chmod(0o700)
        try:
            self._create_session_lock_file(folder)
            self._fsync_directory(self.root)
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        return session_id

    @_store_locked
    def acquire_session_lease(self, session_id: str) -> None:
        """Hold a cross-process lease while the corresponding Writer document is live."""
        if session_id in self._active_session_fds:
            raise RecoveryStoreError("recovery_session_lease_already_held")
        folder = self._session_dir(session_id)
        if folder.is_symlink() or not folder.is_dir():
            raise RecoveryStoreError("recovery_session_missing")
        descriptor = self._open_session_lock(folder)
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            os.close(descriptor)
            raise RecoveryStoreError("recovery_session_already_active") from exc
        except OSError as exc:
            os.close(descriptor)
            raise RecoveryStoreError("recovery_session_lock_unavailable") from exc
        self._active_session_fds[session_id] = descriptor

    @_store_locked
    def release_session_lease(self, session_id: str) -> None:
        """Release this process's active-document lease but preserve its snapshot."""
        descriptor = self._active_session_fds.pop(session_id, None)
        if descriptor is None:
            return
        try:
            fcntl.flock(descriptor, fcntl.LOCK_UN)
        finally:
            os.close(descriptor)

    @staticmethod
    def _create_session_lock_file(folder: Path) -> None:
        flags = os.O_CREAT | os.O_EXCL | os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(folder / ".active.lock", flags, 0o600)
        except OSError as exc:
            raise RecoveryStoreError("recovery_session_lock_unavailable") from exc
        try:
            os.fchmod(descriptor, 0o600)
            metadata = os.fstat(descriptor)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid():
                raise RecoveryStoreError("recovery_session_lock_unavailable")
        finally:
            os.close(descriptor)

    @staticmethod
    def _open_session_lock(folder: Path) -> int:
        flags = os.O_CREAT | os.O_RDWR | getattr(os, "O_CLOEXEC", 0)
        flags |= getattr(os, "O_NOFOLLOW", 0)
        try:
            descriptor = os.open(folder / ".active.lock", flags, 0o600)
        except OSError as exc:
            raise RecoveryStoreError("recovery_session_lock_unavailable") from exc
        metadata = os.fstat(descriptor)
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_uid != os.getuid()
            or metadata.st_mode & 0o077
        ):
            os.close(descriptor)
            raise RecoveryStoreError("recovery_session_lock_unavailable")
        return descriptor

    def _session_is_active(self, folder: Path) -> bool:
        lock_path = folder / ".active.lock"
        if not lock_path.exists() and not lock_path.is_symlink():
            return False
        try:
            descriptor = self._open_session_lock(folder)
        except RecoveryStoreError:
            # Unknown lock state is treated as active so the UI cannot offer
            # destructive cleanup when ownership cannot be established.
            return True
        try:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
            except OSError:
                return True
            else:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                return False
        finally:
            os.close(descriptor)

    @_store_locked
    def save_snapshot(self, session_id: str, payload: bytes) -> RecoverySnapshotInfo:
        if not isinstance(payload, bytes) or not payload:
            raise RecoveryStoreError("recovery_snapshot_empty_or_invalid")
        if len(payload) > self.max_snapshot_bytes:
            raise RecoveryStoreError("recovery_snapshot_too_large")
        folder = self._session_dir(session_id)
        if folder.is_symlink() or not folder.is_dir():
            raise RecoveryStoreError("recovery_session_missing")
        folder.chmod(0o700)

        if payload.startswith(_CFB_SIGNATURE):
            document_name = "document.doc"
        elif payload.startswith(_ZIP_SIGNATURES):
            document_name = "document.docx"
        else:
            raise RecoveryStoreError("recovery_document_format_unsupported")

        digest = hashlib.sha256(payload).hexdigest()
        updated_at = time.time()
        suffix = ".doc" if document_name == "document.doc" else ".docx"
        document_name = (
            f"document-{uuid.uuid4().hex}{suffix}"
            if self._aesgcm is not None
            else f"document-{digest}-{uuid.uuid4().hex}{suffix}"
        )
        document_path = folder / document_name
        manifest_path = folder / "manifest.json"

        # Encryption is opt-in and the key is injected by a trusted caller.
        # It is never written to this store or its manifest.
        stored_payload = payload
        manifest = {
            "schema_version": 1,
            "session_id": session_id,
            "document_name": document_name,
            "size_bytes": len(payload),
            "sha256": digest,
            "updated_at": updated_at,
        }
        if self._aesgcm is not None:
            nonce = os.urandom(_GCM_NONCE_BYTES)
            aad = self._manifest_aad(session_id, document_name, len(payload), digest)
            stored_payload = _ENCRYPTED_MAGIC + nonce + self._aesgcm.encrypt(nonce, payload, aad)
            manifest["schema_version"] = 2
            manifest["encryption"] = "AES-256-GCM"
            manifest["nonce"] = base64.b64encode(nonce).decode("ascii")

        # Publish immutable snapshot bytes before atomically switching the manifest.
        self._atomic_write(document_path, stored_payload)
        self._atomic_write(
            manifest_path,
            (json.dumps(manifest, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"),
        )
        for candidate in folder.iterdir():
            if (
                candidate.is_file()
                and candidate.name != document_name
                and re.fullmatch(r"document-(?:[0-9a-f]{64}(?:-[0-9a-f]{32})?|[0-9a-f]{32})\.(?:doc|docx)", candidate.name)
            ):
                try:
                    candidate.unlink()
                except FileNotFoundError:
                    pass
        self._fsync_directory(folder)
        return RecoverySnapshotInfo(
            session_id=session_id,
            document_name=document_name,
            size_bytes=len(payload),
            sha256=digest,
            updated_at=updated_at,
            document_path=document_path,
            active=self._session_is_active(folder),
        )

    @_store_locked
    def load_snapshot(self, session_id: str) -> bytes:
        folder = self._session_dir(session_id)
        try:
            if folder.is_symlink() or not folder.is_dir():
                raise RecoveryStoreError("recovery_session_missing")
            manifest_path = folder / "manifest.json"
            if manifest_path.is_symlink() or not manifest_path.is_file():
                raise RecoveryStoreError("recovery_snapshot_unavailable")
            manifest = _read_manifest(manifest_path)
            schema_version = manifest.get("schema_version")
            if type(schema_version) is not int or schema_version not in (1, 2) or manifest.get("session_id") != session_id:
                raise RecoveryStoreError("recovery_manifest_identity_invalid")
            if schema_version == 2 and self._aesgcm is None:
                raise RecoveryStoreError("recovery_encryption_key_required")
            if schema_version == 1 and self._aesgcm is not None:
                raise RecoveryStoreError("recovery_plaintext_snapshot_rejected")
            document_name = manifest["document_name"]
            if not re.fullmatch(r"document-(?:[0-9a-f]{64}(?:-[0-9a-f]{32})?|[0-9a-f]{32})\.(?:doc|docx)", document_name):
                raise RecoveryStoreError("recovery_manifest_document_name_invalid")
            document_path = folder / document_name
            if document_path.is_symlink() or not document_path.is_file():
                raise RecoveryStoreError("recovery_snapshot_unavailable")
            overhead = len(_ENCRYPTED_MAGIC) + _GCM_NONCE_BYTES + _GCM_TAG_BYTES
            stored_payload = _read_snapshot_file(
                document_path, self.max_snapshot_bytes + overhead
            )
            if type(manifest["size_bytes"]) is not int or manifest["size_bytes"] < 0:
                raise RecoveryStoreError("recovery_snapshot_size_mismatch")
            if schema_version == 2:
                if manifest.get("encryption") != "AES-256-GCM" or not stored_payload.startswith(_ENCRYPTED_MAGIC):
                    raise RecoveryStoreError("recovery_encryption_metadata_invalid")
                try:
                    nonce = base64.b64decode(manifest["nonce"], validate=True)
                    if len(nonce) != _GCM_NONCE_BYTES:
                        raise ValueError("invalid_nonce_length")
                    envelope_nonce = stored_payload[
                        len(_ENCRYPTED_MAGIC):len(_ENCRYPTED_MAGIC) + _GCM_NONCE_BYTES
                    ]
                    if envelope_nonce != nonce:
                        raise ValueError("recovery_nonce_manifest_mismatch")
                    aad = self._manifest_aad(
                        session_id, document_name, manifest["size_bytes"], manifest["sha256"]
                    )
                    payload = self._aesgcm.decrypt(nonce, stored_payload[len(_ENCRYPTED_MAGIC) + _GCM_NONCE_BYTES:], aad)
                except Exception as exc:
                    raise RecoveryStoreError("recovery_snapshot_authentication_failed") from exc
            else:
                payload = stored_payload
            if len(payload) != manifest["size_bytes"] or len(payload) > self.max_snapshot_bytes:
                raise RecoveryStoreError("recovery_snapshot_size_mismatch")
            if not isinstance(manifest["sha256"], str) or not re.fullmatch(r"[0-9a-f]{64}", manifest["sha256"]):
                raise RecoveryStoreError("recovery_manifest_hash_invalid")
            digest = hashlib.sha256(payload).hexdigest()
            if digest != manifest["sha256"]:
                raise RecoveryStoreError("recovery_snapshot_hash_mismatch")
            expected_suffix = ".doc" if payload.startswith(_CFB_SIGNATURE) else ".docx"
            expected_name_pattern = (
                rf"document-[0-9a-f]{{32}}{re.escape(expected_suffix)}"
                if schema_version == 2
                else rf"document-{digest}(?:-[0-9a-f]{{32}})?{re.escape(expected_suffix)}"
            )
            if not re.fullmatch(expected_name_pattern, document_name):
                raise RecoveryStoreError("recovery_snapshot_name_hash_mismatch")
            updated_at = manifest.get("updated_at")
            if (
                isinstance(updated_at, bool)
                or not isinstance(updated_at, (int, float))
                or not math.isfinite(updated_at)
                or updated_at < 0
            ):
                raise RecoveryStoreError("recovery_manifest_timestamp_invalid")
            if payload.startswith(_CFB_SIGNATURE) and not document_name.endswith(".doc"):
                raise RecoveryStoreError("recovery_snapshot_format_mismatch")
            if payload.startswith(_ZIP_SIGNATURES) and not document_name.endswith(".docx"):
                raise RecoveryStoreError("recovery_snapshot_format_mismatch")
            return payload
        except RecoveryStoreError:
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise RecoveryStoreError("recovery_snapshot_unavailable") from exc

    @_store_locked
    def list_snapshots(self) -> tuple[RecoverySnapshotInfo, ...]:
        # Never follow a replaced/symlinked state directory while enumerating
        # snapshots. A symlink here could otherwise expose another directory.
        if self.root.is_symlink() or not self.root.is_dir():
            return ()
        snapshots = []
        for folder in self.root.iterdir():
            if folder.is_symlink() or not folder.is_dir() or not _SESSION_ID.fullmatch(folder.name):
                continue
            try:
                manifest_path = folder / "manifest.json"
                if manifest_path.is_symlink() or not manifest_path.is_file():
                    continue
                manifest = _read_manifest(manifest_path)
                if manifest.get("schema_version") not in (1, 2) or manifest.get("session_id") != folder.name:
                    continue
                name = manifest["document_name"]
                if not isinstance(name, str) or not re.fullmatch(r"document-(?:[0-9a-f]{64}(?:-[0-9a-f]{32})?|[0-9a-f]{32})\.(?:doc|docx)", name):
                    continue
                path = folder / name
                if path.is_symlink() or not path.is_file():
                    continue
                payload = self.load_snapshot(folder.name)
                snapshots.append(
                    RecoverySnapshotInfo(
                        session_id=folder.name,
                        document_name=name,
                        size_bytes=len(payload),
                        sha256=hashlib.sha256(payload).hexdigest(),
                        updated_at=float(manifest["updated_at"]),
                        document_path=path,
                        active=self._session_is_active(folder),
                    )
                )
            except (OSError, ValueError, KeyError, TypeError, RecoveryStoreError):
                continue
        return tuple(sorted(snapshots, key=lambda item: item.updated_at, reverse=True))

    def has_snapshot(self, session_id: str) -> bool:
        try:
            self.load_snapshot(session_id)
            return True
        except RecoveryStoreError:
            return False

    def restore_snapshot(self, session_id: str, destination: str | Path) -> Path:
        """Atomically restore a verified snapshot without overwriting an existing file."""
        payload = self.load_snapshot(session_id)
        destination_path = Path(destination).expanduser()
        expected_suffix = ".doc" if payload.startswith(_CFB_SIGNATURE) else ".docx"
        if destination_path.suffix.lower() != expected_suffix:
            raise RecoveryStoreError("recovery_restore_extension_mismatch")
        parent = destination_path.parent
        if not parent.is_dir():
            raise RecoveryStoreError("recovery_restore_directory_missing")
        descriptor, temporary_name = tempfile.mkstemp(prefix=".emwat-restore-", dir=parent)
        temporary = Path(temporary_name)
        try:
            os.fchmod(descriptor, 0o600)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            # A hard link publishes the complete file and fails rather than
            # replacing an existing destination or following a destination symlink.
            os.link(temporary, destination_path)
            self._fsync_directory(parent)
            return destination_path
        except FileExistsError as exc:
            raise RecoveryStoreError("recovery_restore_destination_exists") from exc
        except OSError as exc:
            raise RecoveryStoreError("recovery_restore_failed") from exc
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass

    @_store_locked
    def remove_session(
        self, session_id: str, *, allow_active: bool = False
    ) -> None:
        folder = self._session_dir(session_id)
        if type(allow_active) is not bool:
            raise TypeError("allow_active_must_be_boolean")
        # An active Writer document must never be discarded, even by an
        # internal caller attempting to bypass the cross-process lease.
        # Keep the keyword for compatibility, but fail closed when requested.
        if allow_active:
            raise RecoveryStoreError("recovery_session_active_override_forbidden")
        if folder.is_symlink():
            raise RecoveryStoreError("recovery_session_symlink_rejected")
        if not folder.exists():
            self.release_session_lease(session_id)
            return
        if not folder.is_dir():
            raise RecoveryStoreError("recovery_session_not_directory")

        descriptor = self._active_session_fds.get(session_id)
        if descriptor is not None:
            raise RecoveryStoreError("recovery_session_active")
        acquired_here = descriptor is None
        if descriptor is None:
            descriptor = self._open_session_lock(folder)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                os.close(descriptor)
                raise RecoveryStoreError("recovery_session_active") from exc
            except OSError as exc:
                os.close(descriptor)
                raise RecoveryStoreError("recovery_session_lock_unavailable") from exc

        try:
            shutil.rmtree(folder)
            if self.root.exists():
                self._fsync_directory(self.root)
        finally:
            if acquired_here:
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                os.close(descriptor)
            else:
                self._active_session_fds.pop(session_id, None)
                fcntl.flock(descriptor, fcntl.LOCK_UN)
                os.close(descriptor)

    def _ensure_root(self) -> None:
        # XDG state is private application data. Refuse a symlink or a
        # non-directory at the trust boundary instead of chmod/mkdir-following it.
        if self.root.is_symlink():
            raise RecoveryStoreError("recovery_root_symlink_rejected")
        if self.root.exists() and not self.root.is_dir():
            raise RecoveryStoreError("recovery_root_not_directory")
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        if self.root.is_symlink():
            raise RecoveryStoreError("recovery_root_symlink_rejected")
        self.root.chmod(0o700)

    def _session_dir(self, session_id: str) -> Path:
        if not isinstance(session_id, str) or not _SESSION_ID.fullmatch(session_id):
            raise RecoveryStoreError("recovery_session_id_invalid")
        if self.root.is_symlink():
            raise RecoveryStoreError("recovery_root_symlink_rejected")
        return self.root / session_id

    @staticmethod
    def _manifest_aad(
        session_id: str, document_name: str, size_bytes: int, sha256: str
    ) -> bytes:
        return (
            f"emwat-recovery-v1:{session_id}:{document_name}:{size_bytes}:{sha256}"
        ).encode("utf-8")

    @staticmethod
    def _atomic_write(destination: Path, payload: bytes) -> None:
        fd, temporary_name = tempfile.mkstemp(prefix=".emwat-recovery-", dir=destination.parent)
        temporary = Path(temporary_name)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, destination)
            RecoverySnapshotStore._fsync_directory(destination.parent)
        finally:
            try:
                temporary.unlink()
            except FileNotFoundError:
                pass

    @staticmethod
    def _fsync_directory(directory: Path) -> None:
        flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
        descriptor = os.open(directory, flags)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


__all__ = ["RecoverySnapshotInfo", "RecoverySnapshotStore", "RecoveryStoreError"]
