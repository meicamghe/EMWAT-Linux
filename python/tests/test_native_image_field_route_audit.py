import unittest

from emwat_linux.native_image_field_route_audit import (
    audit_native_add_images_routes,
)
from emwat_linux.word_fields import DecodedWordField, parse_word_field_identifier


def field(field_id, value, mimetype, external_parameter=None):
    return DecodedWordField(
        field_id=field_id,
        identifier=parse_word_field_identifier(field_id),
        value=value,
        mimetype=mimetype,
        encoding="base64" if isinstance(value, bytes) else None,
        external_parameter=external_parameter,
        attributes={},
    )


class NativeImageFieldRouteAuditTests(unittest.TestCase):
    def test_exact_case_insensitive_sentinel_is_the_only_gate(self):
        rows = audit_native_add_images_routes((
            field("a", b"png-marker", "image/*"),
            field("b", b"png-marker", "IMAGE/*"),
            field("c", b"png-marker", "image/png"),
            field("d", b"png-marker", "image/jpeg"),
            field("e", b"png-marker", " image/* "),
            field("f", b"png-marker", None),
        ))
        self.assertEqual(
            [row.native_add_images_gate_matches for row in rows],
            [True, True, False, False, False, False],
        )
        self.assertEqual(
            [row.route for row in rows],
            [
                "inline_binary_candidate",
                "inline_binary_candidate",
                "outside_native_add_images_gate",
                "outside_native_add_images_gate",
                "outside_native_add_images_gate",
                "outside_native_add_images_gate",
            ],
        )

    def test_external_parameter_is_not_mistaken_for_empty_inline_payload(self):
        row = audit_native_add_images_routes((
            field("SignsStart†SignsEnd", b"", "image/*", "signData"),
        ))[0]
        self.assertEqual(row.route, "external_parameter_unresolved")
        self.assertTrue(row.external_parameter_present)
        self.assertIsNone(row.decoded_byte_count)

    def test_present_but_empty_external_parameter_is_not_inline_data(self):
        row = audit_native_add_images_routes((
            field("SignsStart†SignsEnd", b"inline-looking", "image/*", ""),
        ))[0]
        self.assertEqual(row.route, "external_parameter_unresolved")
        self.assertTrue(row.external_parameter_present)
        self.assertIsNone(row.decoded_byte_count)

    def test_absent_external_parameter_allows_inline_candidate(self):
        row = audit_native_add_images_routes((
            field("SignsStart†SignsEnd", b"inline", "image/*", None),
        ))[0]
        self.assertEqual(row.route, "inline_binary_candidate")
        self.assertFalse(row.external_parameter_present)
        self.assertEqual(row.decoded_byte_count, 6)

    def test_inline_text_and_binary_are_distinguished(self):
        rows = audit_native_add_images_routes((
            field("text", "opaque", "image/*"),
            field("binary", b"binary", "image/*"),
        ))
        self.assertEqual(
            [row.route for row in rows],
            ["inline_text_unresolved", "inline_binary_candidate"],
        )
        self.assertEqual(rows[1].decoded_byte_count, 6)

    def test_preserves_order_without_exposing_payload_bytes(self):
        rows = audit_native_add_images_routes((
            field("first", b"secret-one", "image/*"),
            field("second", b"secret-two", "image/*"),
        ))
        self.assertEqual([row.field_order for row in rows], [0, 1])
        self.assertNotIn("secret-one", repr(rows))
        self.assertNotIn("secret-two", repr(rows))

    def test_rejects_invalid_input(self):
        with self.assertRaises(TypeError):
            audit_native_add_images_routes("not-a-field-list")
        with self.assertRaises(TypeError):
            audit_native_add_images_routes((object(),))


if __name__ == "__main__":
    unittest.main()
