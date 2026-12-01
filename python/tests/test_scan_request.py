import unittest

from emwat_linux.scan_request import (
    ScanRequestError,
    parse_scan_document_request,
)


class ScanDocumentRequestParserTests(unittest.TestCase):
    def test_parses_config_output_and_constraints_without_coercing_values(self):
        payload = (
            '<scan-document error="request-note" vendorRoot="keep">'
            '<config type="jpg" driverDialog="yes" imageEditor="no" '
            'multiJpegSupport="no" previousImageName="/tmp/previous.tif" '
            'vendorConfig="x"><vendor-child/></config>'
            '<output forceSinglePageFiles="yes" vendorOutput="y">'
            '<constraints colorDepth="024" minResolution="150" '
            'maxResolution="600" maxFileSize="4096" vendorConstraint="z">'
            '<vendor-limit/></constraints>'
            '</output></scan-document>'
        )
        parsed = parse_scan_document_request(payload)
        self.assertEqual(parsed.request_error, "request-note")
        self.assertEqual(parsed.extra_attributes["vendorRoot"], "keep")
        self.assertEqual(parsed.config.type, "jpg")
        self.assertEqual(parsed.config.driver_dialog, "yes")
        self.assertEqual(parsed.config.image_editor, "no")
        self.assertEqual(parsed.config.multi_jpeg_support, "no")
        self.assertEqual(parsed.config.previous_image_name, "/tmp/previous.tif")
        self.assertEqual(parsed.config.extra_attributes["vendorConfig"], "x")
        self.assertEqual(parsed.config.extra_children, ("vendor-child",))
        self.assertEqual(parsed.output.force_single_page_files, "yes")
        self.assertEqual(parsed.output.extra_attributes["vendorOutput"], "y")
        self.assertEqual(parsed.output.constraints.color_depth, "024")
        self.assertEqual(parsed.output.constraints.min_resolution, "150")
        self.assertEqual(parsed.output.constraints.max_resolution, "600")
        self.assertEqual(parsed.output.constraints.max_file_size, "4096")
        self.assertEqual(
            parsed.output.constraints.extra_attributes["vendorConstraint"], "z"
        )
        self.assertEqual(
            parsed.output.constraints.extra_children, ("vendor-limit",)
        )

    def test_force_single_page_files_absent_default_is_literal_no(self):
        parsed = parse_scan_document_request("<scan-document><output/></scan-document>")
        self.assertEqual(parsed.output.force_single_page_files, "no")
        self.assertIsNone(parsed.output.constraints)

    def test_missing_config_and_output_remain_absent(self):
        parsed = parse_scan_document_request("<scan-document/>")
        self.assertIsNone(parsed.config)
        self.assertIsNone(parsed.output)
        self.assertIsNone(parsed.request_error)

    def test_rejects_wrong_root_duplicate_nodes_and_malformed_xml(self):
        for payload in (
            "<wrong-root/>",
            "<scan-document><config/><config/></scan-document>",
            "<scan-document><output><constraints/><constraints/></output></scan-document>",
            "<scan-document>",
        ):
            with self.subTest(payload=payload), self.assertRaises(ScanRequestError):
                parse_scan_document_request(payload)

    def test_rejects_dtd_entities_invalid_utf8_and_oversize(self):
        with self.assertRaises(ScanRequestError):
            parse_scan_document_request(
                '<!DOCTYPE scan-document [<!ENTITY x "x">]>'
                '<scan-document>&x;</scan-document>'
            )
        with self.assertRaises(ScanRequestError):
            parse_scan_document_request(b"\xff")
        with self.assertRaises(ScanRequestError):
            parse_scan_document_request("<scan-document/>", max_bytes=4)

    def test_rejects_invalid_input_types_and_limits(self):
        with self.assertRaises(TypeError):
            parse_scan_document_request(7)
        for limit in (True, 0, -1, 1.5):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                parse_scan_document_request("<scan-document/>", max_bytes=limit)


if __name__ == "__main__":
    unittest.main()
