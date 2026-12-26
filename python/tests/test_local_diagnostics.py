import base64
from concurrent.futures import ThreadPoolExecutor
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
    assert report["privacy"]["word_config_values_included"] is False
    assert path.stat().st_mode & 0o777 == 0o600
    assert tmp_path.stat().st_mode & 0o777 == 0o700




def test_reports_transient_signature_graphic_application_without_payload_or_url(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_open_report(
        session_id="signature-display-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        signature_image_application_status="applied_transiently",
        signature_image_application_error=None,
        signature_image_targets=("Image1", "Image2"),
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    application = report["capture"]["signature_image_application"]
    assert application == {
        "status": "applied_transiently",
        "error": None,
        "targets": ["Image1", "Image2"],
        "payload_bytes_included": False,
        "graphic_urls_included": False,
    }
    assert report["privacy"]["signature_graphic_targets_included"] is True
    assert report["privacy"]["signature_graphic_payloads_included"] is False
    assert "file:///" not in encoded
    assert "signature.png" not in encoded



def test_reports_unverified_native_occurrence_crosswalk(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_open_report(
        session_id="signature-crosswalk-unverified",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        signature_image_application_status="skipped_no_exact_mapping",
        signature_image_application_error="signature_segment_occurrence_mapping_unverified",
    )
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["capture"]["signature_image_application"]["error"] == (
        "signature_segment_occurrence_mapping_unverified"
    )


def test_rejects_unallowlisted_signature_application_error(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    try:
        collector.write_open_report(
            session_id="signature-invalid-error",
            evidence=None,
            evidence_error=None,
            template_mapping=None,
            template_mapping_error=None,
            image_mapping=None,
            image_mapping_error=None,
            asset_inventory=None,
            asset_inventory_error=None,
            field_catalog=None,
            field_catalog_error=None,
            signature_image_application_status="failed",
            signature_image_application_error="private-document-path",
        )
    except ValueError as exc:
        assert "invalid_signature_image_application_error" in str(exc)
    else:
        raise AssertionError("unallowlisted signature error was accepted")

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



@dataclass
class FakeImageAsset:
    field_index: int
    field_id: str
    mimetype: str
    data: bytes
    external_parameter: str | None = None


@dataclass
class FakeImageAssetError:
    field_index: int
    field_id: str
    error_code: str
    payload_length_bytes: int
    payload_kind: str


@dataclass
class FakeSignTextFieldMetadata:
    field_id: str
    source_id: str
    occurrence_count: int
    occurrence_text_lengths: tuple[int, ...]
    matching_image_field_indices: tuple[int, ...]


@dataclass
class FakeAssetInventory:
    images: tuple[FakeImageAsset, ...]
    empty_image_field_indices: tuple[int, ...] = ()
    unresolved_external_parameter_fields: tuple[tuple[int, str], ...] = ()
    image_errors: tuple[FakeImageAssetError, ...] = ()
    sign_text_fields: tuple[FakeSignTextFieldMetadata, ...] = ()


@dataclass
class FakeExternalParameterBinding:
    field_index: int
    field_id: str
    parameter_id: str
    present: bool
    raw_value: str
    mimetype: str | None = None
    encryption: str | None = None
    separator: str | None = None
    concater: str | None = None
    concator: str | None = None


def test_reports_image_payload_presence_and_lengths_without_serializing_payloads(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    inventory = FakeAssetInventory(
        images=(
            FakeImageAsset(0, "InlineSignature", "image/png", b"private-image-payload"),
            FakeImageAsset(1, "SignsStart†SignsEnd", "image/png", b"", "signData"),
        ),
        unresolved_external_parameter_fields=((1, "signData"),),
        sign_text_fields=(
            FakeSignTextFieldMetadata(
                "SignOfSender", "optional-attribute:caption-config", 1, (14,), (0,)
            ),
            FakeSignTextFieldMetadata(
                "SignOfSigner0", "optional-attribute:caption-config", 1, (13,), (1,)
            ),
        ),
    )
    encoded_sign_data = base64.b64encode(b"X" * 1024).decode("ascii")
    bindings = (
        FakeExternalParameterBinding(
            1, "SignsStart†SignsEnd", "signData", True, encoded_sign_data,
            mimetype="image/jpeg", encryption="base64", separator="|",
            concater="left-join", concator="right-join",
        ),
    )
    path = collector.write_open_report(
        session_id="image-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=inventory,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        external_parameter_bindings=bindings,
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    metadata = report["capture"]["image_asset_metadata"]
    assert metadata["image_field_count"] == 2
    assert metadata["images"][0]["payload_present"] is True
    assert metadata["images"][0]["payload_length_bytes"] == len(b"private-image-payload")
    assert metadata["images"][1]["payload_present"] is False
    assert metadata["images"][1]["external_parameter_present"] is True
    assert metadata["images"][1]["external_parameter_length_chars"] == len(encoded_sign_data)
    assert metadata["images"][1]["decode_status"] == "decoded"
    assert metadata["images"][1]["decoded_segment_count"] == 1
    assert metadata["images"][1]["decoded_segment_lengths_bytes"] == [1024]
    assert metadata["images"][1]["native_minimum_size_passed"] == [True]
    assert metadata["images"][1]["external_parameter_mimetype"] == "image/jpeg"
    assert metadata["images"][1]["external_parameter_encryption"] == "base64"
    assert metadata["images"][1]["external_parameter_separator"] == "|"
    assert metadata["images"][1]["external_parameter_concater"] == "left-join"
    assert metadata["images"][1]["external_parameter_concator"] == "right-join"
    assert metadata["sign_text_field_count"] == 2
    assert metadata["sign_text_fields"] == [
        {
            "field_id": "SignOfSender",
            "source_id": "optional-attribute:caption-config",
            "occurrence_count": 1,
            "occurrence_text_lengths": [14],
            "matching_image_field_indices": [0],
        },
        {
            "field_id": "SignOfSigner0",
            "source_id": "optional-attribute:caption-config",
            "occurrence_count": 1,
            "occurrence_text_lengths": [13],
            "matching_image_field_indices": [1],
        },
    ]
    assert metadata["sign_text_reconciliation_count"] == 2
    assert metadata["sign_text_reconciliation"] == [
        {
            "field_id": "SignOfSender",
            "source_id": "optional-attribute:caption-config",
            "image_field_index": 0,
            "occurrence_count": 1,
            "image_path_count": 1,
            "count_basis": "direct_image_payload",
            "count_status": "count_match_candidate",
        },
        {
            "field_id": "SignOfSigner0",
            "source_id": "optional-attribute:caption-config",
            "image_field_index": 1,
            "occurrence_count": 1,
            "image_path_count": 1,
            "count_basis": "decoded_external_segments",
            "count_status": "count_match_candidate",
        },
    ]
    assert metadata["unresolved_external_parameters"] == [{
        "field_index": 1,
        "parameter_id": "signData",
        "present": True,
        "value_length_chars": len(encoded_sign_data),
        "mimetype": "image/jpeg",
        "encryption": "base64",
        "separator": "|",
        "concater": "left-join",
        "concator": "right-join",
        "decode_status": "decoded",
        "decoded_segment_count": 1,
        "decoded_segment_lengths_bytes": [1024],
        "native_minimum_size_passed": [True],
    }]
    assert report["privacy"]["image_bytes_included"] is False
    assert report["privacy"]["decoded_external_image_bytes_included"] is False
    assert report["privacy"]["image_payload_metadata_included"] is True
    assert report["privacy"]["sign_text_field_metadata_included"] is True
    assert report["privacy"]["sign_text_caption_values_included"] is False
    assert report["privacy"]["sign_text_segment_pairing_inferred"] is False
    assert "private-image-payload" not in encoded
    assert encoded_sign_data not in encoded


def test_reports_sign_text_count_mismatch_and_unmatched_field(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    inventory = FakeAssetInventory(
        images=(FakeImageAsset(0, "SignOfSignerStart0†SignOfSignerEnd0", "image/png", b"one-image"),),
        sign_text_fields=(
            FakeSignTextFieldMetadata(
                "SignOfSigner0", "optional-attribute:caption-config", 2, (5, 6), (0,)
            ),
            FakeSignTextFieldMetadata(
                "UnknownSignatureField", "extension:2", 1, (4,), ()
            ),
        ),
    )
    path = collector.write_open_report(
        session_id="sign-text-count-mismatch",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=inventory,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
    )
    metadata = json.loads(path.read_text(encoding="utf-8"))["capture"]["image_asset_metadata"]
    assert metadata["sign_text_reconciliation"] == [
        {
            "field_id": "SignOfSigner0",
            "source_id": "optional-attribute:caption-config",
            "image_field_index": 0,
            "occurrence_count": 2,
            "image_path_count": 1,
            "count_basis": "direct_image_payload",
            "count_status": "count_mismatch",
        },
        {
            "field_id": "UnknownSignatureField",
            "source_id": "extension:2",
            "image_field_index": None,
            "occurrence_count": 1,
            "image_path_count": None,
            "count_basis": "none",
            "count_status": "unmatched",
        },
    ]


def test_letter_images_binding_is_never_decoded_with_sign_data_rules(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    secret_payload = '[{"imageName":"private.png","encoding":"base64","base64":"PRIVATE"}]'
    inventory = FakeAssetInventory(
        images=(FakeImageAsset(0, "LetterImages", "image/tiff", b"", "letterImages"),),
        unresolved_external_parameter_fields=((0, "letterImages"),),
    )
    binding = FakeExternalParameterBinding(
        0, "LetterImages", "letterImages", True, secret_payload,
        mimetype="image/tiff", encryption="base64", separator="&",
    )
    path = collector.write_open_report(
        session_id="letter-images-binding-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=inventory,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        external_parameter_bindings=(binding,),
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    image = report["capture"]["image_asset_metadata"]["images"][0]
    unresolved = report["capture"]["image_asset_metadata"]["unresolved_external_parameters"][0]
    for metadata in (image, unresolved):
        assert metadata["decode_status"] == "letter_images_native_grammar_unresolved"
        assert metadata["decoded_segment_count"] == 0
        assert metadata["decoded_segment_lengths_bytes"] == []
        assert metadata["native_minimum_size_passed"] == []
    assert secret_payload not in encoded
    assert "private.png" not in encoded
    assert "PRIVATE" not in encoded


def test_letter_images_missing_and_empty_values_keep_presence_status(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    inventory = FakeAssetInventory(
        images=(FakeImageAsset(0, "LetterImages", "image/tiff", b"", "letterImages"),),
        unresolved_external_parameter_fields=((0, "letterImages"),),
    )
    for present, raw_value, expected in (
        (False, "", "payload_missing"),
        (True, "", "payload_empty"),
    ):
        path = collector.write_open_report(
            session_id=f"letter-images-{expected}",
            evidence=None,
            evidence_error=None,
            template_mapping=None,
            template_mapping_error=None,
            image_mapping=None,
            image_mapping_error=None,
            asset_inventory=inventory,
            asset_inventory_error=None,
            field_catalog=None,
            field_catalog_error=None,
            external_parameter_bindings=(
                FakeExternalParameterBinding(
                    0, "LetterImages", "letterImages", present, raw_value,
                    mimetype="image/tiff", encryption="base64",
                ),
            ),
        )
        report = json.loads(path.read_text(encoding="utf-8"))
        image = report["capture"]["image_asset_metadata"]["images"][0]
        assert image["decode_status"] == expected
        assert image["decoded_segment_count"] == 0


def test_reports_per_field_image_format_errors_without_payload_bytes(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    inventory = FakeAssetInventory(
        images=(FakeImageAsset(1, "ValidImage", "image/png", b"private-image"),),
        image_errors=(
            FakeImageAssetError(
                0, "UnsupportedImage", "unsupported_image_payload_format",
                3, "unknown_binary",
            ),
            FakeImageAssetError(
                2, "PathLikeImage", "unsupported_image_payload_format",
                27, "text_path_candidate",
            ),
        ),
    )
    path = collector.write_open_report(
        session_id="image-error-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=inventory,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    metadata = report["capture"]["image_asset_metadata"]
    assert metadata["image_field_count"] == 3
    assert metadata["image_error_count"] == 2
    assert metadata["image_errors"] == [
        {
            "field_index": 0,
            "field_id": "UnsupportedImage",
            "error_code": "unsupported_image_payload_format",
            "payload_length_bytes": 3,
            "payload_kind": "unknown_binary",
        },
        {
            "field_index": 2,
            "field_id": "PathLikeImage",
            "error_code": "unsupported_image_payload_format",
            "payload_length_bytes": 27,
            "payload_kind": "text_path_candidate",
        },
    ]
    assert "private-image" not in encoded
    assert "C:\\Private\\signature.png" not in encoded
    assert report["privacy"]["image_bytes_included"] is False
    assert report["privacy"]["image_payload_format_diagnostics_included"] is True



@dataclass
class FakeWordConfigField:
    field_id: str
    text: str
    attributes: dict[str, str]


def test_reports_letter_images_parameter_presence_and_length_only(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    secret_payload = '[{"imageName":"private.png","encoding":"base64","base64":"PRIVATE"}]'
    path = collector.write_open_report(
        session_id="letter-images-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        auxiliary_parameters={"letterImages": secret_payload},
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    assert report["capture"]["letter_images_parameter_metadata"] == {
        "parameter_present": True,
        "value_present": True,
        "length_chars": len(secret_payload),
        "ampersand_delimiter_count": secret_payload.count("&"),
        "ampersand_segment_count": secret_payload.count("&") + 1,
    }
    assert report["privacy"]["auxiliary_parameter_values_included"] is False
    assert report["privacy"]["letter_images_parameter_metadata_included"] is True
    assert secret_payload not in encoded
    assert "private.png" not in encoded
    assert "PRIVATE" not in encoded


def test_reports_presence_and_length_for_native_date_fields_without_values(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_open_report(
        session_id="native-date-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        word_config_fields=(
            FakeWordConfigField(
                "LetterRegistrationDate", "private-date-value",
                {"mimetype": "text/plain", "encryption": "urlencoded"},
            ),
            FakeWordConfigField(
                "LetterRegistrationNo", "private-letter-number",
                {"mimetype": "text/plain", "encryption": ""},
            ),
            FakeWordConfigField("letterId", "do-not-conflate", {}),
            FakeWordConfigField(
                "RtlDate", "private-gate-marker",
                {"mimetype": "text/plain", "encryption": ""},
            ),
        ),
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    metadata = report["capture"]["native_special_field_metadata"]
    assert [(item["field_id"], item["role"], item["content_present"], item["content_length_chars"])
            for item in metadata] == [
        ("LetterRegistrationDate", "transform_target", True, len("private-date-value")),
        ("LetterRegistrationNo", "transform_target", True, len("private-letter-number")),
        ("letterId", "letter_number_target", True, len("do-not-conflate")),
        ("RtlDate", "gate_marker_candidate", True, len("private-gate-marker")),
    ]
    assert report["privacy"]["native_special_field_values_included"] is False
    assert report["privacy"]["native_special_field_metadata_included"] is True
    assert report["privacy"]["image_payload_metadata_included"] is False
    assert "private-date-value" not in encoded
    assert "private-letter-number" not in encoded
    assert "private-gate-marker" not in encoded
    assert "do-not-conflate" not in encoded


def test_reports_signature_field_pair_presence_without_values(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_open_report(
        session_id="signature-pairs-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        word_config_fields=(
            FakeWordConfigField("SignOfSenderStart", "private-sender-start", {}),
            FakeWordConfigField("SignOfSenderEnd", "private-sender-end", {}),
            FakeWordConfigField("SignOfSignerStart0", "private-signer-start", {}),
            FakeWordConfigField("SignOfSignerEnd0", "", {}),
        ),
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    metadata = report["capture"]["signature_field_pair_metadata"]
    assert metadata == [
        {
            "pair_id": "SignOfSender",
            "start_field_id": "SignOfSenderStart",
            "start_field_present": True,
            "start_field_index": 0,
            "start_content_present": True,
            "end_field_id": "SignOfSenderEnd",
            "end_field_present": True,
            "end_field_index": 1,
            "end_content_present": True,
            "field_pair_complete": True,
            "content_pair_complete": True,
        },
        {
            "pair_id": "SignOfSigner0",
            "start_field_id": "SignOfSignerStart0",
            "start_field_present": True,
            "start_field_index": 2,
            "start_content_present": True,
            "end_field_id": "SignOfSignerEnd0",
            "end_field_present": True,
            "end_field_index": 3,
            "end_content_present": False,
            "field_pair_complete": True,
            "content_pair_complete": False,
        },
    ]
    assert report["privacy"]["signature_field_pair_metadata_included"] is True
    assert report["privacy"]["signature_field_pair_values_included"] is False
    for secret in (
        "private-sender-start", "private-sender-end",
        "private-signer-start", "private-signer-end",
    ):
        assert secret not in encoded



def test_reports_all_explicitly_numbered_signer_pairs_without_values(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_open_report(
        session_id="two-signer-pairs-session",
        evidence=None,
        evidence_error=None,
        template_mapping=None,
        template_mapping_error=None,
        image_mapping=None,
        image_mapping_error=None,
        asset_inventory=None,
        asset_inventory_error=None,
        field_catalog=None,
        field_catalog_error=None,
        word_config_fields=(
            FakeWordConfigField("SignOfSignerStart0", "secret-start-0", {}),
            FakeWordConfigField("SignOfSignerEnd0", "secret-end-0", {}),
            FakeWordConfigField("SignOfSignerStart1", "secret-start-1", {}),
            FakeWordConfigField("SignOfSignerEnd1", "", {}),
            FakeWordConfigField("SignOfSignerStart3", "secret-start-3", {}),
        ),
    )
    encoded = path.read_text(encoding="utf-8")
    report = json.loads(encoded)
    metadata = report["capture"]["signature_field_pair_metadata"]
    signers = [item for item in metadata if item["pair_id"].startswith("SignOfSigner")]
    assert [item["pair_id"] for item in signers] == [
        "SignOfSigner0", "SignOfSigner1", "SignOfSigner3"
    ]
    assert [item["field_pair_complete"] for item in signers] == [True, True, False]
    assert [item["content_pair_complete"] for item in signers] == [True, False, False]
    assert signers[1]["start_field_index"] == 2
    assert signers[1]["end_field_index"] == 3
    assert report["privacy"]["signature_field_pair_values_included"] is False
    for secret in (
        "secret-start-0", "secret-end-0",
        "secret-start-1", "secret-end-1", "secret-start-3",
    ):
        assert secret not in encoded

def test_office_lifecycle_trace_is_private_bounded_and_value_free(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    path = collector.write_office_lifecycle_event(
        session_id="office-session-123",
        event="process_started",
        process_pid=4314,
        process_group_id=4293,
    )
    collector.write_office_lifecycle_event(
        session_id="office-session-123", event="uno_connected"
    )
    collector.write_office_lifecycle_event(
        session_id="office-session-123", event="document_loaded"
    )
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert [item["event"] for item in records] == [
        "process_started", "uno_connected", "document_loaded"
    ]
    assert all(item["schema"] == "emwat-linux-office-lifecycle-v1" for item in records)
    assert all(item["session_id"] == "office-session-123" for item in records)
    assert records[0]["process_pid"] == 4314
    assert records[0]["process_group_id"] == 4293
    assert set(records[0]) == {
        "schema", "created_utc", "session_id", "event",
        "process_pid", "process_group_id",
    }
    assert all(
        set(item) == {"schema", "created_utc", "session_id", "event"}
        for item in records[1:]
    )
    assert path.stat().st_mode & 0o777 == 0o600
    assert tmp_path.stat().st_mode & 0o777 == 0o700


def test_office_lifecycle_trace_rejects_untrusted_event_and_session_values(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    for session_id in ("../outside", "bad/session", "", "x" * 129):
        try:
            collector.write_office_lifecycle_event(
                session_id=session_id, event="process_started"
            )
        except ValueError as exc:
            assert "invalid_lifecycle_session_id" in str(exc)
        else:
            raise AssertionError("unsafe lifecycle session id was accepted")
    for event in ("arbitrary-sensitive-document-path", [], None):
        try:
            collector.write_office_lifecycle_event(
                session_id="safe-session", event=event
            )
        except ValueError as exc:
            assert "invalid_office_lifecycle_event" in str(exc)
        else:
            raise AssertionError("unapproved lifecycle event was accepted")
    for fields in (
        {"process_pid": 0},
        {"process_pid": -1},
        {"process_pid": True},
        {"process_group_id": "4293"},
    ):
        try:
            collector.write_office_lifecycle_event(
                session_id="safe-session", event="process_started", **fields
            )
        except ValueError as exc:
            assert "invalid_office_lifecycle_process_id" in str(exc)
        else:
            raise AssertionError("invalid process identity was accepted")
    assert not list(tmp_path.glob("office-lifecycle-*.jsonl"))



def test_office_lifecycle_trace_concurrent_appends_remain_valid_jsonl(tmp_path):
    collector = LocalDiagnosticCollector(tmp_path)
    events = [
        "request_accepted",
        "process_started",
        "uno_connected",
        "document_loaded",
        "initial_snapshot_saved",
        "document_closed",
        "export_completed",
        "cleanup_started",
        "cleanup_completed",
        "cleanup_failed",
        "open_failed",
    ] * 4
    with ThreadPoolExecutor(max_workers=8) as executor:
        list(
            executor.map(
                lambda event: collector.write_office_lifecycle_event(
                    session_id="parallel-session", event=event
                ),
                events,
            )
        )
    trace = tmp_path / "office-lifecycle-parallel-session.jsonl"
    records = [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]
    assert len(records) == len(events)
    assert sorted(item["event"] for item in records) == sorted(events)
