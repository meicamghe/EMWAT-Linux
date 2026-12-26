"""Opt-in, value-free local diagnostics for EMWAT Word/Writer opens.

Only structural metadata objects produced by the existing inspectors are accepted.
No document text, property values, payload bytes, passwords, or request envelopes
are serialized. Files are owner-only and written atomically.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import tempfile
from threading import Lock
from typing import Any
from uuid import uuid4

from emwat_linux.word_external_parameters import (
    ExternalParameterBinding,
    ExternalParameterResolutionError,
    decode_external_parameter_segments,
)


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


def _external_parameter_decode_metadata(binding: object | None) -> dict[str, object]:
    if binding is None:
        return {
            "decode_status": "binding_missing",
            "decoded_segment_count": 0,
            "decoded_segment_lengths_bytes": [],
            "native_minimum_size_passed": [],
        }
    if not isinstance(binding, ExternalParameterBinding):
        try:
            binding = ExternalParameterBinding(
                field_index=getattr(binding, "field_index"),
                field_id=getattr(binding, "field_id"),
                parameter_id=getattr(binding, "parameter_id"),
                present=getattr(binding, "present"),
                raw_value=getattr(binding, "raw_value"),
                mimetype=getattr(binding, "mimetype", None),
                encryption=getattr(binding, "encryption", None),
                separator=getattr(binding, "separator", None),
                concater=getattr(binding, "concater", None),
                concator=getattr(binding, "concator", None),
            )
        except (AttributeError, TypeError):
            return {
                "decode_status": "binding_metadata_unavailable",
                "decoded_segment_count": 0,
                "decoded_segment_lengths_bytes": [],
                "native_minimum_size_passed": [],
            }
    if not binding.present:
        return {
            "decode_status": "payload_missing",
            "decoded_segment_count": 0,
            "decoded_segment_lengths_bytes": [],
            "native_minimum_size_passed": [],
        }
    if not binding.raw_value:
        return {
            "decode_status": "payload_empty",
            "decoded_segment_count": 0,
            "decoded_segment_lengths_bytes": [],
            "native_minimum_size_passed": [],
        }
    # Only signData has a verified separator/Base64-or-URL-decode contract.
    # letterImages is a distinct native JSON/file-list/TIFF pipeline and must
    # remain opaque until that grammar is independently established.
    if binding.parameter_id != "signData":
        status = (
            "letter_images_native_grammar_unresolved"
            if binding.parameter_id == "letterImages"
            else "non_sign_data_parameter_not_decoded"
        )
        return {
            "decode_status": status,
            "decoded_segment_count": 0,
            "decoded_segment_lengths_bytes": [],
            "native_minimum_size_passed": [],
        }
    try:
        segments = decode_external_parameter_segments(binding)
    except ExternalParameterResolutionError as exc:
        return {
            "decode_status": str(exc),
            "decoded_segment_count": 0,
            "decoded_segment_lengths_bytes": [],
            "native_minimum_size_passed": [],
        }
    return {
        "decode_status": "decoded",
        "decoded_segment_count": len(segments),
        "decoded_segment_lengths_bytes": [item.payload_length_bytes for item in segments],
        "native_minimum_size_passed": [item.meets_native_minimum_size for item in segments],
    }



_SAFE_IMAGE_ERROR_CODES = frozenset({
    "unsupported_image_payload_format",
    "unsupported_image_mimetype",
    "image_field_requires_base64",
    "image_field_payload_not_binary",
    "image_field_size_exceeded",
    "total_image_payload_size_exceeded",
})
_SAFE_IMAGE_PAYLOAD_KINDS = frozenset({
    "empty", "png", "jpeg", "gif", "tiff", "bmp", "webp", "emf",
    "wmf_placeable", "wmf", "text_path_candidate",
    "text_with_control_characters", "unknown_binary", "text_payload",
})


def _image_asset_metadata(
    asset_inventory: object | None,
    external_parameter_bindings: object | None,
) -> dict[str, object] | None:
    """Return image payload lengths/presence only; never serialize image or signData bytes."""
    if asset_inventory is None:
        return None

    bindings_by_index: dict[int, object] = {}
    for binding in external_parameter_bindings or ():
        field_index = getattr(binding, "field_index", None)
        if type(field_index) is int:
            bindings_by_index[field_index] = binding

    image_error_indices = {
        getattr(item, "field_index", None)
        for item in getattr(asset_inventory, "image_errors", ())
    }
    image_path_counts: dict[int, tuple[int | None, str]] = {}
    images: list[dict[str, object]] = []
    for asset in getattr(asset_inventory, "images", ()):
        field_index = getattr(asset, "field_index", None)
        field_id = getattr(asset, "field_id", None)
        mimetype = getattr(asset, "mimetype", None)
        data = getattr(asset, "data", None)
        external_parameter = getattr(asset, "external_parameter", None)
        if type(field_index) is not int or not isinstance(field_id, str):
            raise TypeError("invalid_image_asset_metadata")
        if not isinstance(mimetype, str) or not isinstance(data, (bytes, bytearray, memoryview)):
            raise TypeError("invalid_image_asset_metadata")
        binding = bindings_by_index.get(field_index)
        binding_present = getattr(binding, "present", None) if binding is not None else None
        if field_index in image_error_indices:
            image_path_counts[field_index] = (None, "image_payload_error")
        elif external_parameter is not None:
            decode_metadata = _external_parameter_decode_metadata(binding)
            if decode_metadata.get("decode_status") == "decoded":
                image_path_counts[field_index] = (
                    int(decode_metadata["decoded_segment_count"]),
                    "decoded_external_segments",
                )
            else:
                image_path_counts[field_index] = (None, "external_parameter_unavailable")
        else:
            image_path_counts[field_index] = (
                1 if data else 0,
                "direct_image_payload",
            )
        raw_value = getattr(binding, "raw_value", None) if binding is not None else None
        if binding is not None and (not isinstance(binding_present, bool) or not isinstance(raw_value, str)):
            raise TypeError("invalid_external_parameter_metadata")
        images.append({
            "field_index": field_index,
            "field_id": field_id,
            "start_field_id": getattr(asset, "start_field_id", None),
            "end_field_id": getattr(asset, "end_field_id", None),
            "mimetype": mimetype,
            "payload_present": bool(data),
            "payload_length_bytes": len(data),
            "external_parameter_id": external_parameter,
            "external_parameter_present": binding_present,
            "external_parameter_length_chars": len(raw_value) if raw_value is not None else None,
            "external_parameter_mimetype": getattr(binding, "mimetype", None) if binding is not None else None,
            "external_parameter_encryption": getattr(binding, "encryption", None) if binding is not None else None,
            "external_parameter_separator": getattr(binding, "separator", None) if binding is not None else None,
            "external_parameter_concater": getattr(binding, "concater", None) if binding is not None else None,
            "external_parameter_concator": getattr(binding, "concator", None) if binding is not None else None,
            **_external_parameter_decode_metadata(binding),
        })

    empty_indices = tuple(getattr(asset_inventory, "empty_image_field_indices", ()))
    unresolved = tuple(getattr(asset_inventory, "unresolved_external_parameter_fields", ()))
    unresolved_metadata: list[dict[str, object]] = []
    for item in unresolved:
        if not isinstance(item, tuple) or len(item) != 2 or type(item[0]) is not int or not isinstance(item[1], str):
            raise TypeError("invalid_unresolved_external_parameter_metadata")
        binding = bindings_by_index.get(item[0])
        raw_value = getattr(binding, "raw_value", None) if binding is not None else None
        present = getattr(binding, "present", None) if binding is not None else None
        unresolved_metadata.append({
            "field_index": item[0],
            "parameter_id": item[1],
            "present": present,
            "value_length_chars": len(raw_value) if isinstance(raw_value, str) else None,
            "mimetype": getattr(binding, "mimetype", None) if binding is not None else None,
            "encryption": getattr(binding, "encryption", None) if binding is not None else None,
            "separator": getattr(binding, "separator", None) if binding is not None else None,
            "concater": getattr(binding, "concater", None) if binding is not None else None,
            "concator": getattr(binding, "concator", None) if binding is not None else None,
            **_external_parameter_decode_metadata(binding),
        })

    sign_text_fields: list[dict[str, object]] = []
    for item in getattr(asset_inventory, "sign_text_fields", ()):
        field_id = getattr(item, "field_id", None)
        source_id = getattr(item, "source_id", None)
        occurrence_count = getattr(item, "occurrence_count", None)
        text_lengths = getattr(item, "occurrence_text_lengths", None)
        matching_indices = getattr(item, "matching_image_field_indices", None)
        if (
            not isinstance(field_id, str)
            or not field_id
            or not isinstance(source_id, str)
            or not source_id
            or type(occurrence_count) is not int
            or occurrence_count < 0
            or not isinstance(text_lengths, tuple)
            or any(type(length) is not int or length < 0 for length in text_lengths)
            or len(text_lengths) != occurrence_count
            or not isinstance(matching_indices, tuple)
            or any(type(index) is not int or index < 0 for index in matching_indices)
        ):
            raise TypeError("invalid_sign_text_metadata")
        sign_text_fields.append({
            "field_id": field_id,
            "source_id": source_id,
            "occurrence_count": occurrence_count,
            "occurrence_text_lengths": list(text_lengths),
            "matching_image_field_indices": list(matching_indices),
        })

    sign_text_reconciliation: list[dict[str, object]] = []
    for item in getattr(asset_inventory, "sign_text_fields", ()):
        matching_indices = getattr(item, "matching_image_field_indices", ())
        field_id = getattr(item, "field_id", None)
        source_id = getattr(item, "source_id", None)
        occurrence_count = getattr(item, "occurrence_count", None)
        if not matching_indices:
            sign_text_reconciliation.append({
                "field_id": field_id,
                "source_id": source_id,
                "image_field_index": None,
                "occurrence_count": occurrence_count,
                "image_path_count": None,
                "count_basis": "none",
                "count_status": "unmatched",
            })
            continue
        for image_field_index in matching_indices:
            path_count, count_basis = image_path_counts.get(
                image_field_index, (None, "image_field_unavailable")
            )
            if path_count is None:
                count_status = "unavailable"
            elif path_count == occurrence_count:
                count_status = "count_match_candidate"
            else:
                count_status = "count_mismatch"
            sign_text_reconciliation.append({
                "field_id": field_id,
                "source_id": source_id,
                "image_field_index": image_field_index,
                "occurrence_count": occurrence_count,
                "image_path_count": path_count,
                "count_basis": count_basis,
                "count_status": count_status,
            })

    image_errors: list[dict[str, object]] = []
    for item in getattr(asset_inventory, "image_errors", ()):
        field_index = getattr(item, "field_index", None)
        field_id = getattr(item, "field_id", None)
        error_code = getattr(item, "error_code", None)
        payload_length = getattr(item, "payload_length_bytes", None)
        payload_kind = getattr(item, "payload_kind", None)
        if (
            type(field_index) is not int
            or not isinstance(field_id, str)
            or error_code not in _SAFE_IMAGE_ERROR_CODES
            or type(payload_length) is not int
            or payload_length < 0
            or payload_kind not in _SAFE_IMAGE_PAYLOAD_KINDS
        ):
            raise TypeError("invalid_image_payload_error_metadata")
        image_errors.append({
            "field_index": field_index,
            "field_id": field_id,
            "error_code": error_code,
            "payload_length_bytes": payload_length,
            "payload_kind": payload_kind,
        })

    return {
        "image_field_count": len(images) + len(image_errors),
        "images": images,
        "image_error_count": len(image_errors),
        "image_errors": image_errors,
        "empty_image_field_indices": list(empty_indices),
        "unresolved_external_parameters": unresolved_metadata,
        "sign_text_field_count": len(sign_text_fields),
        "sign_text_fields": sign_text_fields,
        "sign_text_reconciliation_count": len(sign_text_reconciliation),
        "sign_text_reconciliation": sign_text_reconciliation,
    }


def _letter_images_parameter_metadata(
    auxiliary_parameters: Mapping[str, str] | None,
) -> dict[str, object] | None:
    """Expose only whether the separate letterImages parameter was supplied."""
    if auxiliary_parameters is None:
        return None
    if not isinstance(auxiliary_parameters, Mapping):
        raise TypeError("invalid_auxiliary_parameter_metadata")
    if "letterImages" not in auxiliary_parameters:
        return {
            "parameter_present": False,
            "value_present": False,
            "length_chars": None,
        }
    value = auxiliary_parameters["letterImages"]
    if not isinstance(value, str):
        raise TypeError("invalid_letter_images_parameter")
    return {
        "parameter_present": True,
        "value_present": bool(value),
        "length_chars": len(value),
        "ampersand_delimiter_count": value.count("&"),
        "ampersand_segment_count": value.count("&") + 1 if value else 0,
    }


def _native_special_field_metadata(word_config_fields: object | None) -> list[dict[str, object]] | None:
    """Expose presence/length for affected fields and a value-free RtlDate marker candidate."""
    if word_config_fields is None:
        return None
    target_ids = frozenset({
        "LetterRegistrationDate",
        "LetterRegistrationNo",
        "ProduceDate",
        "RtlDate",
        "letterId",
    })
    result: list[dict[str, object]] = []
    for field_index, field in enumerate(word_config_fields):
        field_id = getattr(field, "field_id", None)
        if field_id not in target_ids:
            continue
        text = getattr(field, "text", None)
        attributes = getattr(field, "attributes", {})
        if not isinstance(text, str) or not isinstance(attributes, Mapping):
            raise TypeError("invalid_native_special_field_metadata")
        result.append({
            "field_index": field_index,
            "field_id": field_id,
            "role": (
                "gate_marker_candidate" if field_id == "RtlDate"
                else "letter_number_target" if field_id == "letterId"
                else "transform_target"
            ),
            "content_present": bool(text),
            "content_length_chars": len(text),
            "mimetype": attributes.get("mimetype"),
            "encoding": attributes.get("encryption"),
        })
    return result


def _signature_field_pair_metadata(word_config_fields: object | None) -> list[dict[str, object]] | None:
    """Expose configured signature start/end pair presence without recording field values."""
    if word_config_fields is None:
        return None
    configured: dict[str, tuple[int, bool]] = {}
    for field_index, field in enumerate(word_config_fields):
        field_id = getattr(field, "field_id", None)
        text = getattr(field, "text", None)
        if not isinstance(field_id, str) or not isinstance(text, str):
            raise TypeError("invalid_signature_field_pair_metadata")
        configured[field_id] = (field_index, bool(text))

    # Keep the sender pair distinct, then discover every explicitly numbered
    # signer pair present in WordConfig. Do not infer signer count from image
    # count or assume that signer index 0 is the only configured signer.
    pairs = [
        ("SignOfSender", "SignOfSenderStart", "SignOfSenderEnd"),
    ]
    signer_indices = sorted({
        int(match.group(1))
        for field_id in configured
        if (match := re.fullmatch(r"SignOfSigner(?:Start|End)([0-9]{1,2})", field_id))
    })
    # Preserve the legacy index-0 diagnostic even when both fields are absent;
    # this keeps absence explicit for older templates and existing consumers.
    for signer_index in sorted({0, *signer_indices}):
        pairs.append((
            f"SignOfSigner{signer_index}",
            f"SignOfSignerStart{signer_index}",
            f"SignOfSignerEnd{signer_index}",
        ))
    result: list[dict[str, object]] = []
    for pair_id, start_id, end_id in pairs:
        start = configured.get(start_id)
        end = configured.get(end_id)
        result.append({
            "pair_id": pair_id,
            "start_field_id": start_id,
            "start_field_present": start is not None,
            "start_field_index": start[0] if start is not None else None,
            "start_content_present": start[1] if start is not None else False,
            "end_field_id": end_id,
            "end_field_present": end is not None,
            "end_field_index": end[0] if end is not None else None,
            "end_content_present": end[1] if end is not None else False,
            "field_pair_complete": start is not None and end is not None,
            "content_pair_complete": bool(start and end and start[1] and end[1]),
        })
    return result


class LocalDiagnosticCollector:
    """Persist bounded metadata-only reports under an owner-private directory."""

    def __init__(self, root: str | Path | None = None, *, retain: int = 20) -> None:
        if type(retain) is not int or not 1 <= retain <= 100:
            raise ValueError("diagnostic_retention_out_of_range")
        self.root = Path(root) if root is not None else (
            Path.home() / ".local" / "share" / "emwat-linux" / "diagnostics"
        )
        self.retain = retain
        self._lifecycle_lock = Lock()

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
        external_parameter_bindings: object | None = None,
        word_config_fields: object | None = None,
        word_config_apply_report: object | None = None,
        word_config_apply_error: str | None = None,
        auxiliary_parameters: Mapping[str, str] | None = None,
        signature_image_application_status: str | None = None,
        signature_image_application_error: str | None = None,
        signature_image_targets: tuple[str, ...] = (),
    ) -> Path:
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            self.root.chmod(0o700)
        except OSError:
            pass
        created = datetime.now(timezone.utc).isoformat()
        allowed_signature_statuses = frozenset({
            "not_attempted",
            "no_staged_segments",
            "staging_failed",
            "inventory_unavailable",
            "skipped_no_exact_mapping",
            "applied_transiently",
            "failed",
        })
        allowed_signature_errors = frozenset({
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
            "signature_segment_occurrence_mapping_unverified",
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
            "signature_staging_failed",
            "signature_inventory_unavailable",
        })
        if signature_image_application_status is not None and signature_image_application_status not in allowed_signature_statuses:
            raise ValueError("invalid_signature_image_application_status")
        if signature_image_application_error is not None and signature_image_application_error not in allowed_signature_errors:
            raise ValueError("invalid_signature_image_application_error")
        if not isinstance(signature_image_targets, tuple) or any(
            not isinstance(name, str) or not name for name in signature_image_targets
        ):
            raise TypeError("invalid_signature_image_targets")
        report = {
            "schema": "emwat-linux-open-diagnostic-v1",
            "created_utc": created,
            "session_id": session_id,
            "privacy": {
                "document_text_included": False,
                "property_values_included": False,
                "request_payloads_included": False,
                "image_bytes_included": False,
                "decoded_external_image_bytes_included": False,
                "graphic_urls_included": False,
                "writer_anchor_text_included": False,
                "image_payload_metadata_included": asset_inventory is not None,
                "image_payload_format_diagnostics_included": asset_inventory is not None,
                "sign_text_field_metadata_included": asset_inventory is not None,
                "sign_text_caption_values_included": False,
                "sign_text_segment_pairing_inferred": False,
                "native_special_field_values_included": False,
                "native_special_field_metadata_included": word_config_fields is not None,
                "signature_field_pair_metadata_included": word_config_fields is not None,
                "signature_field_pair_values_included": False,
                "word_config_values_included": False,
                "auxiliary_parameter_values_included": False,
                "letter_images_parameter_metadata_included": auxiliary_parameters is not None,
                "signature_graphic_targets_included": bool(signature_image_targets),
                "signature_graphic_payloads_included": False,
            },
            "capture": {
                "word_writer_evidence": _metadata(evidence) if evidence is not None else None,
                "word_writer_evidence_error": evidence_error,
                "template_mapping": _metadata(template_mapping) if template_mapping is not None else None,
                "template_mapping_error": template_mapping_error,
                "image_mapping": _metadata(image_mapping) if image_mapping is not None else None,
                "image_mapping_error": image_mapping_error,
                "asset_inventory_available": asset_inventory is not None,
                "image_asset_metadata": _image_asset_metadata(asset_inventory, external_parameter_bindings),
                "native_special_field_metadata": _native_special_field_metadata(word_config_fields),
                "signature_field_pair_metadata": _signature_field_pair_metadata(word_config_fields),
                "word_config_apply_report": _metadata(word_config_apply_report) if word_config_apply_report is not None else None,
                "word_config_apply_error": word_config_apply_error,
                "letter_images_parameter_metadata": _letter_images_parameter_metadata(
                    auxiliary_parameters
                ),
                "signature_image_application": {
                    "status": signature_image_application_status or "not_attempted",
                    "error": signature_image_application_error,
                    "targets": list(signature_image_targets),
                    "payload_bytes_included": False,
                    "graphic_urls_included": False,
                },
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


    def write_office_lifecycle_event(
        self,
        *,
        session_id: str,
        event: str,
        process_pid: int | None = None,
        process_group_id: int | None = None,
    ) -> Path:
        """Append a value-free LibreOffice lifecycle event to an owner-only trace.

        The event vocabulary is intentionally fixed. Optional PID/PGID values
        correlate a request with its owned OS process group; no process arguments,
        document paths, UNO exception text, document content, or profile values
        are accepted by this API.
        """
        allowed_events = frozenset({
            "request_accepted",
            "process_started",
            "uno_connected",
            "document_loaded",
            "initial_snapshot_saved",
            "open_failed",
            "document_closed",
            "process_exited",
            "close_timeout",
            "export_completed",
            "cleanup_started",
            "cleanup_completed",
            "cleanup_failed",
        })
        if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", session_id):
            raise ValueError("invalid_lifecycle_session_id")
        if not isinstance(event, str) or event not in allowed_events:
            raise ValueError("invalid_office_lifecycle_event")
        for value in (process_pid, process_group_id):
            if value is not None and (type(value) is not int or value <= 0):
                raise ValueError("invalid_office_lifecycle_process_id")

        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        try:
            self.root.chmod(0o700)
        except OSError:
            pass
        destination = self.root / f"office-lifecycle-{session_id}.jsonl"
        record = {
            "schema": "emwat-linux-office-lifecycle-v1",
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "session_id": session_id,
            "event": event,
        }
        if process_pid is not None:
            record["process_pid"] = process_pid
        if process_group_id is not None:
            record["process_group_id"] = process_group_id
        encoded = (json.dumps(record, sort_keys=True) + "\n").encode("utf-8")
        with self._lifecycle_lock:
            flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
            fd = os.open(destination, flags, 0o600)
            try:
                os.fchmod(fd, 0o600)
                if os.fstat(fd).st_size + len(encoded) > 256 * 1024:
                    raise ValueError("office_lifecycle_trace_too_large")
                os.write(fd, encoded)
                os.fsync(fd)
            finally:
                os.close(fd)
        traces = sorted(
            self.root.glob("office-lifecycle-*.jsonl"),
            key=lambda item: item.stat().st_mtime,
            reverse=True,
        )
        for old in traces[self.retain:]:
            try:
                old.unlink()
            except OSError:
                pass
        return destination


__all__ = ["LocalDiagnosticCollector"]
