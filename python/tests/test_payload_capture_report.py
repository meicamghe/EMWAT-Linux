from __future__ import annotations

import base64
import json
from io import StringIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import MappingProxyType

from emwat_linux.local_payload_capture import LocalPayloadCapture
from emwat_linux.payload_capture_report import (
    CaptureReportError,
    compare_capture_summaries,
    summarize_capture,
    main,
)
from emwat_linux.protocol import MethodCall
from emwat_linux.editword_request import parse_editword_request


def _request(
    *,
    letter_id: str,
    registration_no: str,
    signature: bytes | None,
    letter_images: str | None,
    status: str | None = None,
    include_permission: bool = False,
    include_setting: bool = False,
    setting_name: str = "Direction",
    custom_parameter_name: str | None = None,
):
    fields = [
        f'<field id="letterId" mimetype="text/plain">{letter_id}</field>',
        f'<field id="LetterRegistrationNo" mimetype="text/plain">{registration_no}</field>',
        '<field id="LetterRegistrationDate" mimetype="text/plain">1405/09/30</field>',
    ]
    sign_data = ""
    if signature is not None:
        fields.append(
            '<field id="SignOfSignerStart0†SignOfSignerEnd0" paramId="signData" '
            'mimetype="image/jpeg" encryption="base64" separator=";"/>'
        )
        sign_data = base64.b64encode(signature).decode("ascii")
    root_status = f' status="{status}"' if status is not None else ""
    permission_xml = '<permission allowSave="true"/>' if include_permission else ""
    settings_xml = (
        f'<settings><setting name="{setting_name}">PRIVATE-SETTING-VALUE</setting></settings>'
        if include_setting
        else ""
    )
    config_xml = (
        f'<word-document{root_status}>'
        + permission_xml
        + settings_xml
        + '<fields>'
        + "".join(fields)
        + '</fields></word-document>'
    ).encode("utf-8")
    document = bytes.fromhex("d0cf11e0a1b11ae1") + b"synthetic-cfb-document"
    parameters = {
        "wordConfig": base64.b64encode(config_xml).decode("ascii"),
        "wordBody": base64.b64encode(document).decode("ascii"),
        "signData": sign_data,
    }
    if letter_images is not None:
        parameters["letterImages"] = letter_images
    if custom_parameter_name is not None:
        parameters[custom_parameter_name] = "PRIVATE-EXTRA-PARAMETER-VALUE"
    call = MethodCall(
        "EditWordDocument",
        MappingProxyType(parameters),
        "1.0",
    )
    return parse_editword_request(call)


class PayloadCaptureReportTests(unittest.TestCase):
    def test_two_distinct_letters_compare_structure_without_emitting_payload_values(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "captures"
            capture = LocalPayloadCapture(root)
            signature_bytes = b"\xff\xd8\xff" + (b"private-signature-image" * 100)
            first = capture.capture(
                _request(
                    letter_id="PRIVATE-LETTER-ID-001",
                    registration_no="PRIVATE-REGISTRATION-001",
                    signature=signature_bytes,
                    letter_images="PRIVATE-LETTER-IMAGES-001",
                    status="edit",
                    include_permission=True,
                    include_setting=True,
                ),
                session_id="signed-letter-session",
            )
            second = capture.capture(
                _request(
                    letter_id="",
                    registration_no="PRIVATE-REGISTRATION-002",
                    signature=None,
                    letter_images=None,
                ),
                session_id="unsigned-letter-session",
            )

            first_summary = summarize_capture(first)
            second_summary = summarize_capture(second)
            comparison = compare_capture_summaries([first_summary, second_summary])
            output = json.dumps(
                {
                    "captures": [first_summary, second_summary],
                    "comparison": comparison,
                },
                ensure_ascii=False,
            )

            self.assertTrue(first_summary["important_fields"]["letterId"]["present"])
            self.assertFalse(second_summary["important_fields"]["letterId"]["present"])
            self.assertTrue(first_summary["important_fields"]["LetterRegistrationNo"]["present"])
            self.assertTrue(second_summary["important_fields"]["LetterRegistrationNo"]["present"])
            self.assertEqual(len(first_summary["image_fields"]), 1)
            self.assertEqual(len(second_summary["image_fields"]), 0)
            self.assertEqual(len(first_summary["decoded_sign_data_segments"]), 1)
            self.assertEqual(len(second_summary["decoded_sign_data_segments"]), 0)
            self.assertEqual(
                first_summary["external_parameter_bindings"][0]["parameter_id"],
                "signData",
            )
            self.assertTrue(
                first_summary["external_parameter_bindings"][0]["present"]
            )
            self.assertEqual(
                first_summary["important_fields"]["LetterRegistrationNo"]["occurrence_count"],
                1,
            )
            self.assertTrue(first_summary["signer_slots"][0]["signature_image_field_present"])
            self.assertEqual(second_summary["signer_slots"], [])
            self.assertTrue(
                any(item["name"] == "letterImages" for item in first_summary["external_parameters"])
            )
            self.assertFalse(
                any(item["name"] == "letterImages" for item in second_summary["external_parameters"])
            )
            self.assertIn("important_fields", comparison["differences"])
            self.assertIn("decoded_sign_data_segments", comparison["differences"])
            self.assertIn("word_document_metadata", comparison["differences"])
            self.assertEqual(
                first_summary["word_document_metadata"],
                {
                    "root_attribute_names": ["status"],
                    "status_present": True,
                    "status": "edit",
                    "permission_attribute_names": ["allowSave"],
                    "setting_names": ["Direction"],
                    "unrecognized_setting_count": 0,
                },
            )
            self.assertFalse(second_summary["word_document_metadata"]["status_present"])

            for secret in (
                "PRIVATE-LETTER-ID-001",
                "PRIVATE-REGISTRATION-001",
                "PRIVATE-REGISTRATION-002",
                "PRIVATE-LETTER-IMAGES-001",
                "PRIVATE-SETTING-VALUE",
                signature_bytes.decode("latin1"),
                "private-signature-image",
            ):
                self.assertNotIn(secret, output)
            self.assertTrue(all(
                "sha256" not in item
                for item in first_summary["capture_files"].values()
            ))
            self.assertFalse(first_summary["privacy"]["contains_signature_bytes"])
            self.assertFalse(first_summary["privacy"]["contains_document_bytes"])
            self.assertTrue(first_summary["privacy"]["contains_word_config_protocol_state"])

            output_stream = StringIO()
            with patch("sys.stdout", output_stream):
                self.assertEqual(main([str(first), str(second)]), 0)
            cli_output = output_stream.getvalue()
            self.assertNotIn("PRIVATE-LETTER-ID-001", cli_output)
            self.assertNotIn("PRIVATE-LETTER-IMAGES-001", cli_output)
            self.assertEqual(len(json.loads(cli_output)["captures"]), 2)

    def test_capture_report_never_emits_unknown_status_attribute_value(self):
        with tempfile.TemporaryDirectory() as temporary:
            capture = LocalPayloadCapture(Path(temporary) / "captures").capture(
                _request(
                    letter_id="",
                    registration_no="REG",
                    signature=None,
                    letter_images=None,
                    status="PRIVATE-STATUS-SENTINEL",
                ),
                session_id="unknown-status-session",
            )
            summary = summarize_capture(capture)
            output = json.dumps(summary, ensure_ascii=False)
            self.assertTrue(summary["word_document_metadata"]["status_present"])
            self.assertEqual(summary["word_document_metadata"]["status"], "unrecognized")
            self.assertNotIn("PRIVATE-STATUS-SENTINEL", output)
            self.assertTrue(summary["privacy"]["contains_word_config_protocol_state"])

    def test_capture_report_redacts_unrecognized_setting_names(self):
        with tempfile.TemporaryDirectory() as temporary:
            capture = LocalPayloadCapture(Path(temporary) / "captures").capture(
                _request(
                    letter_id="",
                    registration_no="REG",
                    signature=None,
                    letter_images=None,
                    include_setting=True,
                    setting_name="PRIVATE-SETTING-NAME-SENTINEL",
                ),
                session_id="unknown-setting-session",
            )
            summary = summarize_capture(capture)
            output = json.dumps(summary, ensure_ascii=False)
            self.assertEqual(summary["word_document_metadata"]["setting_names"], [])
            self.assertEqual(
                summary["word_document_metadata"]["unrecognized_setting_count"], 1
            )
            self.assertNotIn("PRIVATE-SETTING-NAME-SENTINEL", output)
            self.assertNotIn("PRIVATE-SETTING-VALUE", output)

    def test_capture_report_redacts_unrecognized_external_parameter_names_and_hashes(self):
        with tempfile.TemporaryDirectory() as temporary:
            capture = LocalPayloadCapture(Path(temporary) / "captures").capture(
                _request(
                    letter_id="",
                    registration_no="REG",
                    signature=None,
                    letter_images=None,
                    custom_parameter_name="PRIVATE-EXTRA-PARAMETER-NAME",
                ),
                session_id="unknown-extra-parameter-session",
            )
            summary = summarize_capture(capture)
            output = json.dumps(summary, ensure_ascii=False)
            unknown = [
                item for item in summary["external_parameters"]
                if item["name_recognized"] is False
            ]
            self.assertEqual(len(unknown), 1)
            self.assertEqual(unknown[0]["name"], "unrecognized")
            self.assertNotIn("PRIVATE-EXTRA-PARAMETER-NAME", output)
            self.assertNotIn("PRIVATE-EXTRA-PARAMETER-VALUE", output)
            self.assertTrue(all("sha256" not in item for item in summary["external_parameters"]))

    def test_capture_report_rejects_invalid_directory_and_capture_id_mismatch(self):
        with tempfile.TemporaryDirectory() as temporary:
            invalid = Path(temporary) / "not-a-capture"
            invalid.mkdir()
            with self.assertRaisesRegex(CaptureReportError, "capture_directory_name_invalid"):
                summarize_capture(invalid)

            capture = LocalPayloadCapture(Path(temporary) / "captures").capture(
                _request(
                    letter_id="",
                    registration_no="REG",
                    signature=None,
                    letter_images=None,
                ),
                session_id="safe-session",
            )
            manifest_path = capture / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["capture_id"] = "different-id"
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(CaptureReportError, "capture_id_mismatch"):
                summarize_capture(capture)


if __name__ == "__main__":
    unittest.main()
