from __future__ import annotations

import base64
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from types import MappingProxyType
from unittest.mock import patch

from emwat_linux.editword_request import parse_editword_request
from emwat_linux.local_payload_capture import (
    LocalPayloadCapture,
    create_default_local_payload_capture,
)
from emwat_linux.protocol import MethodCall


def make_request():
    config_xml = (
        '<word-document><fields>'
        '<field id="SignsStart†SignsEnd" paramId="signData" '
        'mimetype="image/jpeg" encryption="base64" separator=";"/>'
        '<field id="LetterImage" paramId="letterImages" '
        'mimetype="image/tiff" encryption="base64"/>'
        '</fields></word-document>'
    ).encode("utf-8")
    encoded_config = base64.b64encode(config_xml).decode("ascii")
    document = bytes.fromhex("d0cf11e0a1b11ae1") + b"synthetic-word-document"
    encoded_document = base64.b64encode(document).decode("ascii")
    large_segment = b"\xff\xd8" + (b"signature-image" * 140)
    small_segment = b"small"
    sign_data = ";".join(
        base64.b64encode(value).decode("ascii")
        for value in (large_segment, small_segment)
    )
    call = MethodCall(
        "EditWordDocument",
        MappingProxyType({
            "wordConfig": encoded_config,
            "wordBody": encoded_document,
            "signData": sign_data,
            "letterImages": "opaque-letter-images-marker",
        }),
        "1.0",
    )
    return parse_editword_request(call), encoded_config, document, sign_data, large_segment, small_segment


class LocalPayloadCaptureTests(unittest.TestCase):
    def test_capture_preserves_word_config_document_and_signature_segments_owner_only(self):
        request, encoded_config, document, sign_data, large_segment, small_segment = make_request()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "captures"
            capture_dir = LocalPayloadCapture(root).capture(request, session_id="local-session-1")

            self.assertEqual((capture_dir / "wordConfig.b64").read_text(encoding="ascii"), encoded_config)
            self.assertEqual((capture_dir / "wordBody.bin").read_bytes(), document)
            self.assertEqual((capture_dir / "signData.txt").read_text(encoding="utf-8"), sign_data)
            extras = json.loads((capture_dir / "extraParameters.json").read_text(encoding="utf-8"))
            self.assertEqual(extras["letterImages"], "opaque-letter-images-marker")
            self.assertEqual((capture_dir / "signData-field-0-segment-0.bin").read_bytes(), large_segment)
            self.assertEqual((capture_dir / "signData-field-0-segment-1.bin").read_bytes(), small_segment)

            manifest = json.loads((capture_dir / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["local_session_id"], "local-session-1")
            self.assertEqual(manifest["decoded_sign_data_segments"][0]["payload_length_bytes"], len(large_segment))
            self.assertTrue(manifest["decoded_sign_data_segments"][0]["meets_native_minimum_size"])
            self.assertFalse(manifest["decoded_sign_data_segments"][1]["meets_native_minimum_size"])
            self.assertNotIn("automation.bsi.ir", json.dumps(manifest))
            self.assertNotIn("opaque-letter-images-marker", json.dumps(manifest))

            self.assertEqual(stat.S_IMODE(root.stat().st_mode), 0o700)
            self.assertEqual(stat.S_IMODE(capture_dir.stat().st_mode), 0o700)
            for path in capture_dir.iterdir():
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600, path.name)

            final_document = bytes.fromhex("d0cf11e0a1b11ae1") + b"returned-to-almas"
            LocalPayloadCapture(root).complete_capture(capture_dir, final_document)
            self.assertEqual((capture_dir / "finalWordBody.bin").read_bytes(), final_document)
            completed_manifest = json.loads(
                (capture_dir / "manifest.json").read_text(encoding="utf-8")
            )
            self.assertTrue(completed_manifest["final_document_returned"])
            self.assertEqual(
                completed_manifest["files"]["finalWordBody.bin"]["size_bytes"],
                len(final_document),
            )

    def test_capture_retention_keeps_only_the_newest_configured_count(self):
        request, *_ = make_request()
        with tempfile.TemporaryDirectory() as temporary:
            capture = LocalPayloadCapture(Path(temporary) / "captures", max_captures=2)
            paths = []
            for index in range(3):
                paths.append(capture.capture(request, session_id=f"session-{index}"))
            existing = tuple(path for path in paths if path.exists())
            self.assertEqual(len(existing), 2)
            self.assertTrue(paths[-1].exists())

    def test_default_capture_is_disabled_unless_explicitly_enabled(self):
        with patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(create_default_local_payload_capture())
        with tempfile.TemporaryDirectory() as temporary:
            with patch.dict(
                os.environ,
                {
                    "EMWAT_CAPTURE_PAYLOADS": "1",
                    "EMWAT_CAPTURE_DIRECTORY": temporary,
                },
                clear=True,
            ):
                capture = create_default_local_payload_capture()
            self.assertIsInstance(capture, LocalPayloadCapture)
            self.assertEqual(capture.root, Path(temporary))

    def test_capture_requires_original_word_config(self):
        request, *_ = make_request()
        from dataclasses import replace
        invalid = replace(request, word_config_encoded="")
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(RuntimeError, "payload_capture_word_config_missing"):
                LocalPayloadCapture(Path(temporary) / "captures").capture(
                    invalid, session_id="session"
                )


if __name__ == "__main__":
    unittest.main()
