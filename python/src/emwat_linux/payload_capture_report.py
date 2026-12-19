"""Metadata-only summaries and comparisons for local Almas payload captures.

The report deliberately never emits WordConfig text values, document bytes,
signature bytes, or letterImages/signData contents. It is intended to let a
user share structural evidence without sharing customer documents.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from typing import Any

from emwat_linux.emwat_field_catalog import classify_base_word_field
from emwat_linux.word_assets import inspect_word_assets
from emwat_linux.word_config import parse_word_config


_CAPTURE_NAME = re.compile(r"^[0-9]{8}T[0-9]{6}Z_[0-9a-f]{32}$")
_IMPORTANT_FIELDS = (
    "letterId",
    "LetterRegistrationNo",
    "LetterRegistrationDate",
    "ProduceDate",
)
_SAFE_WORD_SETTING_NAMES = frozenset({"Direction"})
_SAFE_EXTERNAL_PARAMETER_NAMES = frozenset({
    "wordConfig",
    "wordBody",
    "signData",
    "letterImages",
})


class CaptureReportError(ValueError):
    """Raised when a local capture cannot be safely summarized."""


def _file_metadata(manifest: dict[str, Any], filename: str) -> dict[str, Any]:
    files = manifest.get("files", {})
    item = files.get(filename, {}) if isinstance(files, dict) else {}
    # Do not expose payload digests in a shareable report. Stable hashes of
    # documents or signature files can be used to correlate private material
    # across letters even when the bytes themselves are omitted.
    return {
        "present": filename in files,
        "size_bytes": item.get("size_bytes") if isinstance(item, dict) else None,
    }


def summarize_capture(capture_dir: str | Path) -> dict[str, Any]:
    """Return a value-free structural report for one local capture directory."""
    directory = Path(capture_dir).expanduser()
    if directory.is_symlink() or not directory.is_dir():
        raise CaptureReportError("capture_directory_invalid")
    if not _CAPTURE_NAME.fullmatch(directory.name):
        raise CaptureReportError("capture_directory_name_invalid")

    manifest_path = directory / "manifest.json"
    config_path = directory / "wordConfig.b64"
    extras_path = directory / "extraParameters.json"
    for path in (manifest_path, config_path, extras_path):
        if path.is_symlink() or not path.is_file():
            raise CaptureReportError("capture_required_file_missing")

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        encoded_config = config_path.read_text(encoding="utf-8")
        extra_parameters = json.loads(extras_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise CaptureReportError("capture_metadata_unreadable") from exc
    if not isinstance(manifest, dict) or not isinstance(extra_parameters, dict):
        raise CaptureReportError("capture_metadata_invalid")
    if manifest.get("capture_id") != directory.name:
        raise CaptureReportError("capture_id_mismatch")
    if not isinstance(manifest.get("files"), dict):
        raise CaptureReportError("capture_file_metadata_invalid")

    try:
        config = parse_word_config(encoded_config)
    except Exception as exc:
        raise CaptureReportError("capture_word_config_invalid") from exc

    fields: list[dict[str, Any]] = []
    important_fields: dict[str, dict[str, Any]] = {}
    important_field_occurrences: list[dict[str, Any]] = []
    image_fields: list[dict[str, Any]] = []
    external_field_refs: list[dict[str, Any]] = []

    for index, field in enumerate(config.fields):
        field_id = field.field_id
        attrs = dict(field.attributes)
        value_length = len(field.text)
        field_info = {
            "field_index": index,
            "field_id": field_id,
            "category": classify_base_word_field(field_id),
            "value_present": value_length > 0,
            "value_length_chars": value_length,
            "mimetype": attrs.get("mimetype"),
            "param_id": attrs.get("paramId"),
            "encryption": attrs.get("encryption"),
            "separator": attrs.get("separator"),
            "concater": attrs.get("concater"),
            "concator": attrs.get("concator"),
        }
        fields.append(field_info)

        if field_id in _IMPORTANT_FIELDS:
            occurrence = {
                "field_index": index,
                "field_id": field_id,
                "present": value_length > 0,
                "value_length_chars": value_length,
            }
            important_field_occurrences.append(occurrence)
            important_fields[field_id] = {
                "present": value_length > 0,
                "value_length_chars": value_length,
                "occurrence_count": sum(
                    item["field_id"] == field_id
                    for item in important_field_occurrences
                ),
            }

        if (attrs.get("mimetype") or "").casefold().startswith("image/"):
            image_fields.append(field_info)
            if attrs.get("paramId"):
                external_field_refs.append({
                    "field_index": index,
                    "field_id": field_id,
                    "parameter_id": attrs.get("paramId"),
                    "mimetype": attrs.get("mimetype"),
                    "encryption": attrs.get("encryption"),
                    "separator": attrs.get("separator"),
                    "concater": attrs.get("concater"),
                    "concator": attrs.get("concator"),
                    "value_present_inline": value_length > 0,
                })


    try:
        asset_inventory = inspect_word_assets(config, strict=False)
        signer_slots = [
            {
                "index": slot.index,
                "present_families": list(slot.present_families),
                "missing_families": list(slot.missing_families),
                "signature_image_field_present": (
                    slot.signature_image_field_index is not None
                ),
                "signature_image_field_index": slot.signature_image_field_index,
            }
            for slot in asset_inventory.signer_slots
            if slot.present_families
        ]
        image_inventory = {
            "image_field_count": sum(
                1 for field in config.fields
                if (field.attributes.get("mimetype") or "").casefold().startswith("image/")
            ),
            "empty_image_field_indices": list(asset_inventory.empty_image_field_indices),
            "unresolved_external_parameter_fields": [
                {"field_index": index, "parameter_id": parameter_id}
                for index, parameter_id in asset_inventory.unresolved_external_parameter_fields
            ],
            "image_errors": [
                {
                    "field_index": item.field_index,
                    "field_id": item.field_id,
                    "error_code": item.error_code,
                    "payload_length_bytes": item.payload_length_bytes,
                    "payload_kind": item.payload_kind,
                }
                for item in asset_inventory.image_errors
            ],
        }
    except Exception as exc:
        signer_slots = []
        image_inventory = {"inventory_error": type(exc).__name__}

    external_parameter_metadata: list[dict[str, Any]] = []
    for name, value in sorted(extra_parameters.items()):
        if isinstance(value, str):
            length = len(value)
        else:
            length = len(json.dumps(
                value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
            ).encode("utf-8"))
        # Parameter keys are request-controlled too. Expose only the four
        # protocol names observed in the supported EditWordDocument envelope;
        # omit deterministic value hashes because low-entropy values can be
        # recovered with an offline dictionary attack.
        known_name = name in _SAFE_EXTERNAL_PARAMETER_NAMES
        external_parameter_metadata.append({
            "name": name if known_name else "unrecognized",
            "name_recognized": known_name,
            "present": True,
            "value_length": length,
        })

    external_bindings: list[dict[str, Any]] = []
    manifest_bindings = manifest.get("external_parameter_bindings", [])
    if isinstance(manifest_bindings, list):
        for item in manifest_bindings:
            if not isinstance(item, dict):
                continue
            external_bindings.append({
                key: item.get(key)
                for key in (
                    "field_index",
                    "field_id",
                    "parameter_id",
                    "present",
                    "value_length_chars",
                    "mimetype",
                    "encryption",
                    "separator",
                    "concater",
                    "concator",
                )
                if key in item
            })

    decoded_segments = manifest.get("decoded_sign_data_segments", [])
    safe_segments: list[dict[str, Any]] = []
    if isinstance(decoded_segments, list):
        for item in decoded_segments:
            if not isinstance(item, dict):
                continue
            safe_segments.append({
                **{
                    key: item.get(key)
                    for key in (
                        "field_index",
                        "field_id",
                        "parameter_id",
                        "segment_index",
                        "payload_length_bytes",
                        "meets_native_minimum_size",
                    )
                    if key in item
                },
                "decode_error_present": bool(item.get("decode_error")),
            })

    return {
        "schema_version": 1,
        "capture_id": manifest.get("capture_id", directory.name),
        "created_at_utc": manifest.get("created_at_utc"),
        "local_session_id": manifest.get("local_session_id"),
        "final_document_returned": manifest.get("final_document_returned"),
        "word_document_metadata": {
            "root_attribute_names": sorted(config.root_attributes),
            "status_present": "status" in config.root_attributes,
            # Do not echo arbitrary XML attribute text into a shareable report.
            # The only observed positive state is "edit"; all other present
            # values are intentionally collapsed to the fail-closed category.
            "status": (
                "edit"
                if config.is_editable
                else "unrecognized"
                if "status" in config.root_attributes
                else None
            ),
            "permission_attribute_names": sorted(config.permissions),
            # setting.name is an XML attribute value and may be arbitrary user data.
            # Report only protocol names already verified by fixtures.
            "setting_names": sorted(
                {setting.name for setting in config.settings}
                & _SAFE_WORD_SETTING_NAMES
            ),
            "unrecognized_setting_count": sum(
                setting.name not in _SAFE_WORD_SETTING_NAMES
                for setting in config.settings
            ),
        },
        "important_fields": {
            name: important_fields.get(name, {"present": False, "value_length_chars": 0, "occurrence_count": 0})
            for name in _IMPORTANT_FIELDS
        },
        "important_field_occurrences": important_field_occurrences,
        "word_config_field_count": len(fields),
        "word_config_fields": fields,
        "image_fields": image_fields,
        "external_image_field_references": external_field_refs,
        "signer_slots": signer_slots,
        "image_inventory": image_inventory,
        "external_parameters": external_parameter_metadata,
        "external_parameter_bindings": external_bindings,
        "decoded_sign_data_segments": safe_segments,
        "capture_files": {
            filename: _file_metadata(manifest, filename)
            for filename in (
                "wordBody.bin",
                "wordConfig.b64",
                "signData.txt",
                "extraParameters.json",
                "finalWordBody.bin",
            )
        },
        "privacy": {
            "contains_raw_values": False,
            "contains_word_config_values": False,
            "contains_word_config_protocol_state": True,
            "contains_external_parameter_values": False,
            "contains_sign_data_value": False,
            "contains_document_bytes": False,
            "contains_signature_bytes": False,
            "contains_letterImages_value": False,
        },
    }


def compare_capture_summaries(summaries: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare important per-letter structure without revealing field values."""
    if len(summaries) < 2:
        return {"capture_count": len(summaries), "differences": {}}

    keys = (
        "important_fields",
        "word_config_field_count",
        "image_fields",
        "external_image_field_references",
        "signer_slots",
        "external_parameters",
        "decoded_sign_data_segments",
        "word_document_metadata",
    )
    differences: dict[str, Any] = {}
    for key in keys:
        values = [summary.get(key) for summary in summaries]
        if any(value != values[0] for value in values[1:]):
            differences[key] = values
    return {
        "capture_count": len(summaries),
        "differences": differences,
        "note": "Differences are structural only; field text and binary payloads are never emitted.",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Summarize local EMWAT payload captures without printing document or signature contents."
    )
    parser.add_argument("capture_dirs", nargs="+", help="One or more local capture directories")
    args = parser.parse_args(argv)
    try:
        summaries = [summarize_capture(path) for path in args.capture_dirs]
        report: dict[str, Any] = {"captures": summaries}
        if len(summaries) > 1:
            report["comparison"] = compare_capture_summaries(summaries)
        json.dump(report, sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
        sys.stdout.write("\n")
        return 0
    except CaptureReportError as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
