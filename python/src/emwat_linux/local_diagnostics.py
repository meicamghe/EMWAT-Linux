"""Opt-in, value-free local diagnostics for EMWAT Word/Writer opens.

Only structural metadata objects produced by the existing inspectors are accepted.
No document text, property values, payload bytes, passwords, or request envelopes
are serialized. Files are owner-only and written atomically.
"""
from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any
from uuid import uuid4


def _metadata(value: Any) -> Any:
    if is_dataclass(value) and not isinstance(value, type):
        return _metadata(asdict(value))
    if isinstance(value, dict):
        return {str(key): _metadata(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_metadata(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    raise TypeError("unsupported_diagnostic_metadata_type")


class LocalDiagnosticCollector:
    """Persist bounded metadata-only reports under an owner-private directory."""

    def __init__(self, root: str | Path | None = None, *, retain: int = 20) -> None:
        if type(retain) is not int or not 1 <= retain <= 100:
            raise ValueError("diagnostic_retention_out_of_range")
        self.root = Path(root) if root is not None else (
            Path.home() / ".local" / "share" / "emwat-linux" / "diagnostics"
        )
        self.retain = retain

    def write_open_report(
        self,
        *,
        session_id: str,
        evidence: object | None,
        evidence_error: str | None,
        template_mapping: object | None,
        template_mapping_error: str | None,
        image_mapping: object | None,
        image_mapping_error: str | None,
        asset_inventory: object | None,
        asset_inventory_error: str | None,
        field_catalog: object | None,
        field_catalog_error: str | None,
    ) -> Path:
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            self.root.chmod(0o700)
        except OSError:
            pass
        created = datetime.now(timezone.utc).isoformat()
        report = {
            "schema": "emwat-linux-open-diagnostic-v1",
            "created_utc": created,
            "session_id": session_id,
            "privacy": {
                "document_text_included": False,
                "property_values_included": False,
                "request_payloads_included": False,
                "image_bytes_included": False,
            },
            "capture": {
                "word_writer_evidence": _metadata(evidence) if evidence is not None else None,
                "word_writer_evidence_error": evidence_error,
                "template_mapping": _metadata(template_mapping) if template_mapping is not None else None,
                "template_mapping_error": template_mapping_error,
                "image_mapping": _metadata(image_mapping) if image_mapping is not None else None,
                "image_mapping_error": image_mapping_error,
                "asset_inventory": _metadata(asset_inventory) if asset_inventory is not None else None,
                "asset_inventory_error": asset_inventory_error,
                "field_catalog": _metadata(field_catalog) if field_catalog is not None else None,
                "field_catalog_error": field_catalog_error,
            },
        }
        encoded = (json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
        if len(encoded) > 4 * 1024 * 1024:
            raise ValueError("diagnostic_report_too_large")
        name = f"open-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S')}-{uuid4().hex[:12]}.json"
        fd, temporary = tempfile.mkstemp(prefix=".emwat-diagnostic-", dir=self.root)
        try:
            os.fchmod(fd, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write(encoded)
                stream.flush()
                os.fsync(stream.fileno())
            destination = self.root / name
            os.replace(temporary, destination)
            try:
                destination.chmod(0o600)
            except OSError:
                pass
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise
        reports = sorted(self.root.glob("open-*.json"), key=lambda item: item.stat().st_mtime, reverse=True)
        for old in reports[self.retain:]:
            try:
                old.unlink()
            except OSError:
                pass
        return destination


__all__ = ["LocalDiagnosticCollector"]
