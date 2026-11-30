import unittest

from emwat_linux.native_image_mime_gate import native_add_images_gate_matches


class NativeImageMimeGateTests(unittest.TestCase):
    def test_exact_native_sentinel_matches_case_insensitively(self):
        for value in ("image/*", "IMAGE/*", "Image/*"):
            with self.subTest(value=value):
                self.assertTrue(native_add_images_gate_matches(value))

    def test_concrete_image_mime_types_do_not_match_the_native_sentinel(self):
        for value in ("image/png", "image/jpeg", "image/svg+xml", "image/"):
            with self.subTest(value=value):
                self.assertFalse(native_add_images_gate_matches(value))

    def test_non_image_and_non_string_values_do_not_match(self):
        for value in ("text/plain", "application/octet-stream", "", None, b"image/*"):
            with self.subTest(value=value):
                self.assertFalse(native_add_images_gate_matches(value))


if __name__ == "__main__":
    unittest.main()
