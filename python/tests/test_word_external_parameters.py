import base64
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from emwat_linux.word_config import parse_word_config
from emwat_linux.word_external_parameters import (
    ExternalParameterResolutionError,
    decode_external_parameter_segments,
    resolve_external_parameter_bindings,
    stage_external_parameter_segments,
)


def config(xml: str):
    return parse_word_config(base64.b64encode(xml.encode("utf-8")).decode("ascii"))


class ExternalParameterBindingTests(unittest.TestCase):
    def test_resolves_sign_data_exactly_and_keeps_delimiter_attributes_distinct(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' paramId='signData' "
            "mimetype='image/png' encryption='base64' separator='&amp;' "
            "concater='\\\\n' concator='\\\\r'/>"
            "<field id='LetterSignerPer0' encryption='unsupported'>Signer</field>"
            "</fields></word-document>"
        )
        opaque = "one%26two&three+four\\nEND"
        result = resolve_external_parameter_bindings(parsed, {"signData": opaque})
        self.assertEqual(len(result), 1)
        item = result[0]
        self.assertEqual(item.field_index, 0)
        self.assertEqual(item.field_id, "SignsStart†SignsEnd")
        self.assertEqual(item.parameter_id, "signData")
        self.assertTrue(item.present)
        self.assertEqual(item.raw_value, opaque)
        self.assertEqual(item.mimetype, "image/png")
        self.assertEqual(item.encryption, "base64")
        self.assertEqual(item.separator, "&")
        self.assertEqual(item.concater, "\\\\n")
        self.assertEqual(item.concator, "\\\\r")
        self.assertNotIn(opaque, repr(item))

    def test_distinguishes_missing_parameter_from_present_empty_parameter(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='ExternalA' paramId='signData' mimetype='image/png'/>"
            "<field id='ExternalB' paramId='letterImages' mimetype='image/png'/>"
            "</fields></word-document>"
        )
        present_empty, missing = resolve_external_parameter_bindings(parsed, {"signData": ""})
        self.assertTrue(present_empty.present)
        self.assertEqual(present_empty.raw_value, "")
        self.assertFalse(missing.present)
        self.assertEqual(missing.raw_value, "")

    def test_repeated_references_preserve_order_and_count_payload_once(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='A' paramId='signData'/><field id='B' paramId='signData'/>"
            "</fields></word-document>"
        )
        result = resolve_external_parameter_bindings(
            parsed, {"signData": "opaque"}, max_total_parameter_chars=6
        )
        self.assertEqual([item.field_id for item in result], ["A", "B"])
        self.assertEqual([item.field_index for item in result], [0, 1])

    def test_enforces_per_value_and_total_bounds(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='A' paramId='a'/><field id='B' paramId='b'/>"
            "</fields></word-document>"
        )
        with self.assertRaisesRegex(ExternalParameterResolutionError, "external_parameter_size_exceeded"):
            resolve_external_parameter_bindings(parsed, {"a": "123"}, max_parameter_chars=2)
        with self.assertRaisesRegex(ExternalParameterResolutionError, "total_external_parameter_size_exceeded"):
            resolve_external_parameter_bindings(
                parsed, {"a": "12", "b": "34"},
                max_parameter_chars=4, max_total_parameter_chars=3,
            )

    def test_rejects_non_text_outer_parameters(self):
        parsed = config("<word-document><fields><field id='A' paramId='signData'/></fields></word-document>")
        with self.assertRaisesRegex(ExternalParameterResolutionError, "outer_parameters_must_be_text"):
            resolve_external_parameter_bindings(parsed, {"signData": b"binary"})


    def test_decodes_base64_segments_and_applies_native_1024_byte_threshold(self):
        first = b"A" * 1024
        second = b"B" * 1023
        parsed = config(
            "<word-document><fields><field id='SignsStart&#8224;SignsEnd' "
            "paramId='signData' mimetype='image/jpeg' encryption='base64' "
            "separator='|'/></fields></word-document>"
        )
        raw = base64.b64encode(first).decode() + "|" + base64.b64encode(second).decode()
        binding = resolve_external_parameter_bindings(parsed, {"signData": raw})[0]
        segments = decode_external_parameter_segments(binding)
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0].payload, first)
        self.assertEqual(segments[1].payload, second)
        self.assertTrue(segments[0].meets_native_minimum_size)
        self.assertFalse(segments[1].meets_native_minimum_size)
        self.assertEqual(segments[0].payload_length_bytes, 1024)
        self.assertNotIn(first, repr(segments[0]).encode())

    def test_urlencoded_native_decoder_converts_plus_and_percent_bytes(self):
        parsed = config(
            "<word-document><fields><field id='SignsStart&#8224;SignsEnd' "
            "paramId='signData' mimetype='image/jpeg' encryption='urlencoded' "
            "separator='|'/></fields></word-document>"
        )
        binding = resolve_external_parameter_bindings(
            parsed, {"signData": "A%2BB+C%20D"}
        )[0]
        segments = decode_external_parameter_segments(binding)
        self.assertEqual(segments[0].payload, b"A+B C D")

    def test_missing_empty_and_unsupported_external_parameter_values(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='A' paramId='missing' encryption='base64'/>"
            "<field id='B' paramId='empty' encryption='base64'/>"
            "<field id='C' paramId='signData' encryption='rot13'/>"
            "</fields></word-document>"
        )
        missing, empty, unknown = resolve_external_parameter_bindings(
            parsed, {"empty": "", "signData": "opaque"}
        )
        self.assertEqual(decode_external_parameter_segments(missing), ())
        self.assertEqual(decode_external_parameter_segments(empty), ())
        with self.assertRaisesRegex(
            ExternalParameterResolutionError, "unsupported_external_parameter_encryption"
        ):
            decode_external_parameter_segments(unknown)



    def test_letter_images_binding_is_preserved_but_not_decoded_as_sign_data(self):
        parsed = config(
            "<word-document><fields><field id='LetterImage0' "
            "paramId='letterImages' mimetype='image/tif' encryption='base64' "
            "separator='&amp;'/></fields></word-document>"
        )
        binding = resolve_external_parameter_bindings(
            parsed, {"letterImages": base64.b64encode(b"opaque").decode("ascii")}
        )[0]
        self.assertEqual(binding.parameter_id, "letterImages")
        self.assertTrue(binding.present)
        with self.assertRaisesRegex(
            ExternalParameterResolutionError, "unsupported_external_parameter_kind"
        ):
            decode_external_parameter_segments(binding)

    def test_stager_rejects_letter_images_segments(self):
        from emwat_linux.word_external_parameters import DecodedExternalParameterSegment

        segment = DecodedExternalParameterSegment(
            field_index=0,
            field_id="LetterImage0",
            parameter_id="letterImages",
            segment_index=0,
            payload=b"L" * 1024,
        )
        with TemporaryDirectory() as temp:
            with self.assertRaisesRegex(
                ExternalParameterResolutionError, "unsupported_external_parameter_kind"
            ):
                stage_external_parameter_segments((segment,), Path(temp) / "assets")
            self.assertFalse((Path(temp) / "assets").exists())

    def test_stages_native_qualified_segments_as_private_jpg_suffixed_files(self):
        payload = b"\\xff\\xd8\\xff" + (b"signature-image" * 100)
        parsed = config(
            "<word-document><fields><field id='SignsStart&#8224;SignsEnd' "
            "paramId='signData' mimetype='image/jpeg' encryption='base64' "
            "separator='|'/></fields></word-document>"
        )
        binding = resolve_external_parameter_bindings(
            parsed, {"signData": base64.b64encode(payload).decode("ascii")}
        )[0]
        segments = decode_external_parameter_segments(binding)
        with TemporaryDirectory() as temp:
            root = Path(temp) / "signature-assets"
            staged = stage_external_parameter_segments(segments, root)
            self.assertEqual(len(staged), 1)
            item = staged[0]
            self.assertEqual(item.field_index, 0)
            self.assertEqual(item.segment_index, 0)
            self.assertEqual(item.path.suffix, ".jpg")
            self.assertEqual(item.path.read_bytes(), payload)
            self.assertEqual(item.payload_length_bytes, len(payload))
            self.assertEqual(os.stat(item.path).st_mode & 0o777, 0o600)
            self.assertEqual(os.stat(root).st_mode & 0o777, 0o700)



    def test_staged_segment_indices_follow_native_accepted_path_list(self):
        parsed = config(
            "<word-document><fields><field id='A' paramId='signData' "
            "encryption='base64' separator='|'/></fields></word-document>"
        )
        short_payload = b"short"
        valid_payload = b"V" * 1024
        value = "|".join((
            base64.b64encode(short_payload).decode("ascii"),
            base64.b64encode(valid_payload).decode("ascii"),
        ))
        binding = resolve_external_parameter_bindings(parsed, {"signData": value})[0]
        decoded = decode_external_parameter_segments(binding)
        self.assertEqual([item.segment_index for item in decoded], [0, 1])
        with TemporaryDirectory() as temp:
            staged = stage_external_parameter_segments(decoded, Path(temp) / "assets")
            self.assertEqual(len(staged), 1)
            self.assertEqual(staged[0].segment_index, 0)
            self.assertEqual(staged[0].source_segment_index, 1)
            self.assertEqual(staged[0].path.read_bytes(), valid_payload)

    def test_staging_skips_segments_below_native_minimum(self):
        parsed = config(
            "<word-document><fields><field id='A' paramId='signData' "
            "encryption='base64'/></fields></word-document>"
        )
        binding = resolve_external_parameter_bindings(
            parsed, {"signData": base64.b64encode(b"short").decode("ascii")}
        )[0]
        with TemporaryDirectory() as temp:
            self.assertEqual(
                stage_external_parameter_segments(
                    decode_external_parameter_segments(binding), Path(temp) / "assets"
                ),
                (),
            )

    def test_staging_rejects_non_private_existing_directory(self):
        parsed = config(
            "<word-document><fields><field id='A' paramId='signData' "
            "encryption='base64'/></fields></word-document>"
        )
        binding = resolve_external_parameter_bindings(
            parsed, {"signData": base64.b64encode(b"X" * 1024).decode("ascii")}
        )[0]
        with TemporaryDirectory() as temp:
            root = Path(temp) / "assets"
            root.mkdir(mode=0o755)
            root.chmod(0o755)
            with self.assertRaisesRegex(
                ExternalParameterResolutionError,
                "external_parameter_stage_directory_not_private",
            ):
                stage_external_parameter_segments(
                    decode_external_parameter_segments(binding), root
                )

    def test_rejects_invalid_base64_and_decoded_size_overflow(self):
        parsed = config(
            "<word-document><fields><field id='A' paramId='signData' encryption='base64' "
            "separator='|'/></fields></word-document>"
        )
        invalid = resolve_external_parameter_bindings(parsed, {"signData": "%%%"} )[0]
        with self.assertRaisesRegex(
            ExternalParameterResolutionError, "external_parameter_decode_failed"
        ):
            decode_external_parameter_segments(invalid)
        # Native Base64 decoding uses a strict lookup path; whitespace is not
        # stripped before decoding.
        whitespace = resolve_external_parameter_bindings(
            parsed, {"signData": " " + base64.b64encode(b"X" * 1024).decode()}
        )[0]
        with self.assertRaisesRegex(
            ExternalParameterResolutionError, "external_parameter_decode_failed"
        ):
            decode_external_parameter_segments(whitespace)
        valid = resolve_external_parameter_bindings(
            parsed, {"signData": base64.b64encode(b"X" * 2048).decode()}
        )[0]
        with self.assertRaisesRegex(
            ExternalParameterResolutionError, "total_external_parameter_decoded_size_exceeded"
        ):
            decode_external_parameter_segments(valid, max_total_decoded_bytes=1024)

if __name__ == "__main__":
    unittest.main()
