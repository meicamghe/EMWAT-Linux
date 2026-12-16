"""Opt-in owner-only capture of one EditWordDocument request.

This is deliberately separate from value-free metadata diagnostics. It stores
the raw local Word/config/signature payloads only when explicitly enabled in
the per-user bridge environment.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile
from uuid import uuid4

from emwat_linux.editword_request import EditWordDocumentRequest
from emwat_linux.word_external_parameters import (
    ExternalParameterResolutionError,
    decode_external_parameter_segments,
)


_CAPTURE_NAME = re.compile(r"^[0-9]{8}T[0-9]{6}Z_[0-9a-f]{32}$")


class LocalPayloadCaptureError(RuntimeError):
    """Raised when an explicitly enabled payload capture cannot be secured."""


class LocalPayloadCapture:
    def __init__(self, root: str | Path, *, max_captures: int = 10) -> None:
        if type(max_captures) is not int or max_captures <= 0:
            raise ValueError("max_captures_must_be_positive")
        self.root = Path(root).expanduser()
        self.max_captures = max_captures

    @staticmethod
    def _write_private(path: Path, payload: bytes) -> None:
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.chmod(path, 0o600)

    def capture(self, request: EditWordDocumentRequest, *, session_id: str) -> Path:
        if not isinstance(request, EditWordDocumentRequest):
            raise TypeError("payload_capture_request_invalid")
        if not isinstance(session_id, str) or not session_id:
            raise ValueError("payload_capture_session_id_invalid")
        if not request.word_config_encoded:
            raise LocalPayloadCaptureError("payload_capture_word_config_missing")

        timestamp = datetime.now(timezone.utc)
        capture_id = timestamp.strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex
        final_dir = self.root / capture_id
        temporary_dir: Path | None = None

        try:
            self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
            if self.root.is_symlink():
                raise LocalPayloadCaptureError("payload_capture_root_is_symlink")
            os.chmod(self.root, 0o700)
            temporary_dir = Path(tempfile.mkdtemp(prefix=".capture-", dir=self.root))
            os.chmod(temporary_dir, 0o700)

            payload_files: dict[str, bytes] = {
                "wordBody.bin": bytes(request.document_bytes),
                "wordConfig.b64": request.word_config_encoded.encode("utf-8"),
                "signData.txt": request.sign_data_text.encode("utf-8"),
                "extraParameters.json": json.dumps(
                    dict(request.extra_parameters),
                    ensure_ascii=False,
                    sort_keys=True,
                    separators=(",", ":"),
                ).encode("utf-8"),
            }

            segment_metadata: list[dict[str, object]] = []
            for binding in request.external_parameter_bindings:
                if binding.parameter_id != "signData" or not binding.present:
                    continue
                try:
                    segments = decode_external_parameter_segments(binding)
                except ExternalParameterResolutionError as exc:
                    segment_metadata.append({
                        "field_index": binding.field_index,
                        "field_id": binding.field_id,
                        "parameter_id": binding.parameter_id,
                        "decode_error": str(exc),
                    })
                    continue
                for segment in segments:
                    filename = (
                        f"signData-field-{segment.field_index}-"
                        f"segment-{segment.segment_index}.bin"
                    )
                    payload_files[filename] = segment.payload
                    segment_metadata.append({
                        "field_index": segment.field_index,
                        "field_id": segment.field_id,
                        "parameter_id": segment.parameter_id,
                        "segment_index": segment.segment_index,
                        "filename": filename,
                        "mimetype": binding.mimetype,
                        "payload_length_bytes": segment.payload_length_bytes,
                        "meets_native_minimum_size": segment.meets_native_minimum_size,
                    })

            file_metadata: dict[str, dict[str, object]] = {}
            total_bytes = 0
            for filename, payload in payload_files.items():
                total_bytes += len(payload)
                if total_bytes > 192 * 1024 * 1024:
                    raise LocalPayloadCaptureError("payload_capture_total_size_exceeded")
                self._write_private(temporary_dir / filename, payload)
                file_metadata[filename] = {
                    "size_bytes": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                }

            manifest = {
                "schema_version": 1,
                "capture_id": capture_id,
                "created_at_utc": timestamp.isoformat(),
                "local_session_id": session_id,
                "files": file_metadata,
                "word_config_fields": [
                    {
                        "field_index": index,
                        "field_id": field.field_id,
                        "attributes": dict(field.attributes),
                        "value_length_chars": len(field.text),
                    }
                    for index, field in enumerate(request.config.fields)
                ],
                "external_parameter_bindings": [
                    {
                        "field_index": binding.field_index,
                        "field_id": binding.field_id,
                        "parameter_id": binding.parameter_id,
                        "present": binding.present,
                        "value_length_chars": binding.value_length,
                        "mimetype": binding.mimetype,
                        "encryption": binding.encryption,
                        "separator": binding.separator,
                        "concater": binding.concater,
                        "concator": binding.concator,
                    }
                    for binding in request.external_parameter_bindings
                ],
                "decoded_sign_data_segments": segment_metadata,
                "notes": [
                    "The capture receives only parsed EditWordDocument params; HTTP request headers, cookies and the HTTP Origin header are not available to it.",
                    "letterImages remains opaque and is preserved only in extraParameters.json.",
                    "Decoded signData segments use the verified signData separator/encryption rules.",
                ],
            }
            manifest_bytes = json.dumps(
                manifest, ensure_ascii=False, sort_keys=True, indent=2
            ).encode("utf-8")
            self._write_private(temporary_dir / "manifest.json", manifest_bytes)
            os.replace(temporary_dir, final_dir)
            temporary_dir = None
            self._apply_retention()
            return final_dir
        except LocalPayloadCaptureError:
            if temporary_dir is not None:
                shutil.rmtree(temporary_dir, ignore_errors=True)
            raise
        except Exception as exc:
            if temporary_dir is not None:
                shutil.rmtree(temporary_dir, ignore_errors=True)
            raise LocalPayloadCaptureError("payload_capture_write_failed") from exc

    def complete_capture(self, capture_dir: str | Path, payload: bytes | None) -> None:
        """Attach the final Word document returned to Almas, or mark discard."""
        directory = Path(capture_dir)
        if directory.is_symlink() or not directory.is_dir():
            raise LocalPayloadCaptureError("payload_capture_directory_invalid")
        try:
            if directory.resolve().parent != self.root.resolve():
                raise LocalPayloadCaptureError("payload_capture_directory_outside_root")
            if not _CAPTURE_NAME.fullmatch(directory.name):
                raise LocalPayloadCaptureError("payload_capture_directory_invalid")
            if payload is not None and not isinstance(payload, bytes):
                raise TypeError("final_document_payload_invalid")

            manifest_path = directory / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if payload is not None:
                existing_total = sum(
                    int(item.get("size_bytes", 0))
                    for item in manifest.get("files", {}).values()
                )
                if existing_total + len(payload) > 288 * 1024 * 1024:
                    raise LocalPayloadCaptureError("payload_capture_total_size_exceeded")
                self._write_private(directory / "finalWordBody.bin", payload)
                manifest.setdefault("files", {})["finalWordBody.bin"] = {
                    "size_bytes": len(payload),
                    "sha256": hashlib.sha256(payload).hexdigest(),
                }
            manifest["final_document_returned"] = payload is not None
            manifest["completed_at_utc"] = datetime.now(timezone.utc).isoformat()
            manifest_bytes = json.dumps(
                manifest, ensure_ascii=False, sort_keys=True, indent=2
            ).encode("utf-8")
            temporary_manifest = directory / f".manifest-{uuid4().hex}.tmp"
            self._write_private(temporary_manifest, manifest_bytes)
            os.replace(temporary_manifest, manifest_path)
            os.chmod(manifest_path, 0o600)
        except LocalPayloadCaptureError:
            raise
        except Exception as exc:
            raise LocalPayloadCaptureError("payload_capture_completion_failed") from exc

    def _apply_retention(self) -> None:
        captures = sorted(
            (
                path for path in self.root.iterdir()
                if path.is_dir() and _CAPTURE_NAME.fullmatch(path.name)
            ),
            key=lambda path: path.stat().st_mtime_ns,
        )
        for old_capture in captures[:-self.max_captures]:
            shutil.rmtree(old_capture, ignore_errors=True)


def create_default_local_payload_capture() -> LocalPayloadCapture | None:
    enabled = os.environ.get("EMWAT_CAPTURE_PAYLOADS", "0").strip().casefold()
    if enabled not in {"1", "true", "yes", "on"}:
        return None
    configured_root = os.environ.get("EMWAT_CAPTURE_DIRECTORY", "").strip()
    root = (
        Path(configured_root).expanduser()
        if configured_root
        else Path.home() / ".local" / "share" / "emwat-linux" / "captures"
    )
    return LocalPayloadCapture(root)


__all__ = [
    "LocalPayloadCapture",
    "LocalPayloadCaptureError",
    "create_default_local_payload_capture",
]
