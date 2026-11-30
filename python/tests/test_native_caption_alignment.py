import unittest

from emwat_linux.native_caption_alignment import (
    CaptionAlignment,
    parse_native_caption_alignment,
)


class NativeCaptionAlignmentTests(unittest.TestCase):
    def test_maps_all_recovered_native_tokens(self):
        expected = {
            "right": CaptionAlignment.RIGHT,
            "center": CaptionAlignment.CENTER,
            "left": CaptionAlignment.LEFT,
            "top": CaptionAlignment.TOP,
            "middle": CaptionAlignment.MIDDLE,
            "bottom": CaptionAlignment.BOTTOM,
        }
        for token, value in expected.items():
            with self.subTest(token=token):
                self.assertIs(parse_native_caption_alignment(token), value)

    def test_unknown_values_use_native_zero_fallback(self):
        for token in ("", "Right", " right", "image/*", None, 1):
            with self.subTest(token=token):
                self.assertIs(
                    parse_native_caption_alignment(token),
                    CaptionAlignment.UNKNOWN,
                )

    def test_caption_enum_is_not_a_paragraph_direction_policy(self):
        self.assertEqual(int(CaptionAlignment.RIGHT), 1)
        self.assertEqual(int(CaptionAlignment.TOP), 4)
        self.assertEqual(int(CaptionAlignment.UNKNOWN), 0)


if __name__ == "__main__":
    unittest.main()
