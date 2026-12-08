import json
import os
from dataclasses import dataclass

from emwat_linux.local_diagnostics import LocalDiagnosticCollector


@dataclass
class SafeEvidence:
    field_ids: tuple[str, ...]
    status: str


def test_writes_private_metadata_only_report(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_open_report(
        session_id="session-123",
        evidence=SafeEvidence(("LetterSubject", "letterId"), "captured"),
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["schema"] == "emwat-linux-open-diagnostic-v1"
    assert report["capture"]["word_writer_evidence"]["field_ids"] == [
        "LetterSubject", "letterId"
    ]
    assert report["privacy"]["document_text_included"] is False
    assert path.stat().st_mode & 0o777 == 0o600
    assert tmp_path.stat().st_mode & 0o777 == 0o700


def test_retention_is_bounded(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path, retain=2)
    for index in range(3):
        collector.write_open_report(
            session_id=f"s-{index}",
            evidence=SafeEvidence((f"field-{index}",), "ok"),
            evidence_error=None,
            template_mapping=None,
            template_mapping_error=None,
            image_mapping=None,
            image_mapping_error=None,
            asset_inventory=None,
            asset_inventory_error=None,
            field_catalog=None,
            field_catalog_error=None,
        )
    assert len(list(tmp_path.glob("open-*.json"))) == 2


def test_rejects_non_metadata_objects(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    try:
        collector.write_open_report(
            session_id="s",
            evidence=object(),
            evidence_error=None,
            template_mapping=None,
            template_mapping_error=None,
            image_mapping=None,
            image_mapping_error=None,
            asset_inventory=None,
            asset_inventory_error=None,
            field_catalog=None,
            field_catalog_error=None,
        )
    except TypeError as exc:
        assert "unsupported_diagnostic_metadata_type" in str(exc)
    else:
        raise AssertionError("unsupported object was serialized")
