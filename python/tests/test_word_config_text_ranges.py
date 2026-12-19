import base64
import unittest
from pathlib import Path

from emwat_linux.word_config import parse_word_config
from emwat_linux.word_config_updates import (
    WordConfigTextUpdateError,
    build_word_config_text_range_updates,
)
from emwat_linux.writer_fields import (
    WriterTextRangeUpdateError,
    set_writer_text_ranges,
)
from emwat_linux.libreoffice_adapter import (
    LibreOfficeAdapter,
    _OfficeHandle,
)


def config(xml):
    return parse_word_config(base64.b64encode(xml.encode()).decode())


class FakeTextRange:
    def __init__(self, value, *, fail_on=None):
        self.value = value
        self.fail_on = fail_on
        self.calls = []

    def getString(self):
        return self.value

    def setString(self, value):
        self.calls.append(value)
        if value == self.fail_on:
            raise RuntimeError("synthetic range write failure")
        self.value = value


class BrokenTextRange:
    def getString(self):
        return "old"


class FakeProcess:
    pass


class WordConfigTextRangeUpdateTests(unittest.TestCase):
    def test_builds_explicit_range_updates_and_preserves_empty_values(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Subject' mimetype='text/plain' encryption='urlencoded'>"
            "%D9%85%D9%88%D8%B6%D9%88%D8%B9</field>"
            "<field id='Empty' mimetype='text/plain'/>"
            "</fields></word-document>"
        )
        subject = FakeTextRange("old subject")
        empty = FakeTextRange("old empty")
        updates = build_word_config_text_range_updates(
            parsed, {0: subject, 1: empty}
        )
        self.assertEqual(
            [(item.field_index, item.field_id, item.value) for item in updates],
            [(0, "Subject", "موضوع"), (1, "Empty", "")],
        )
        self.assertNotIn("موضوع", repr(updates))
        self.assertNotIn("old subject", repr(updates))

    def test_rejects_image_external_nontext_and_bad_indices(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Logo' mimetype='image/png' encryption='base64'>AQID</field>"
            "<field id='Signature' mimetype='text/plain' paramId='signData'>x</field>"
            "<field id='Binary' mimetype='application/octet-stream'>x</field>"
            "</fields></word-document>"
        )
        for index, expected in (
            (0, "image_field_not_text_range"),
            (1, "external_parameter_not_text_range"),
            (2, "unsupported_text_field_mimetype"),
            (True, "source_field_index_invalid"),
            (-1, "source_field_index_invalid"),
            (3, "source_field_index_invalid"),
        ):
            with self.subTest(index=index), self.assertRaisesRegex(
                WordConfigTextUpdateError, expected
            ):
                build_word_config_text_range_updates(parsed, {index: FakeTextRange("old")})

    def test_rejects_duplicate_target_range_identity(self):
        parsed = config(
            "<word-document><fields><field id='A'>a</field><field id='B'>b</field></fields></word-document>"
        )
        shared = FakeTextRange("old")
        with self.assertRaisesRegex(WordConfigTextUpdateError, "duplicate_target_text_range"):
            build_word_config_text_range_updates(parsed, {0: shared, 1: shared})

    def test_preflights_all_ranges_before_first_mutation(self):
        good = FakeTextRange("old good")
        with self.assertRaisesRegex(TypeError, "writer_text_range_interface_invalid"):
            set_writer_text_ranges(((good, "new good"), (BrokenTextRange(), "new bad")))
        self.assertEqual(good.value, "old good")
        self.assertEqual(good.calls, [])

    def test_rolls_back_partial_range_update(self):
        first = FakeTextRange("first old")
        second = FakeTextRange("second old", fail_on="second new")
        with self.assertRaisesRegex(
            WriterTextRangeUpdateError, "writer_text_range_update_failed_and_rolled_back"
        ):
            set_writer_text_ranges(((first, "first new"), (second, "second new")))
        self.assertEqual(first.value, "first old")
        self.assertEqual(second.value, "second old")

    def test_adapter_applies_only_caller_supplied_ranges(self):
        parsed = config(
            "<word-document><fields><field id='Subject' mimetype='text/plain'>hello</field></fields></word-document>"
        )
        target = FakeTextRange("old")
        handle = _OfficeHandle(
            process=FakeProcess(),
            document=object(),
            close_listener=None,
            work_dir=Path("."),
            recovery_session_id="text-range-test",
        )
        applied = LibreOfficeAdapter().apply_word_config_text_ranges(
            handle, parsed, {0: target}
        )
        self.assertEqual(applied, (0,))
        self.assertEqual(target.value, "hello")


if __name__ == "__main__":
    unittest.main()
