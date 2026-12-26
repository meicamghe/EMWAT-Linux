import base64
import unittest

from emwat_linux.word_config import WordConfigError, parse_word_config


def encoded(xml: str) -> str:
    return base64.b64encode(xml.encode("utf-8")).decode("ascii")


class WordConfigTests(unittest.TestCase):
    def test_parses_captured_configuration_layers_without_decoding_field_values(self):
        xml = (
            '<word-document status="edit">'
            '<permission allowCopy="true" allowPrint="false" allowSave="true"/>'
            '<settings><setting name="gam-print-dialog">false</setting></settings>'
            '<fields>'
            '<field id="LetterSubject" encryption="urlencoded">A%20B</field>'
            '<field id="SignOfSignerStart0†SignOfSignerEnd0" '
            'encryption="base64" mimetype="image/*">AQID</field>'
            '</fields>'
            '<optional-attributes><attribute id="tokenizedReceivers" type="compInfo">'
            '<content encryption="urlencoded">receiver%3D1</content>'
            '</attribute></optional-attributes>'
            '<requested-types><type mimetype="application/msword"/></requested-types>'
            '</word-document>'
        )
        config = parse_word_config(encoded(xml))
        self.assertEqual(config.root_attributes["status"], "edit")
        self.assertEqual(config.permissions["allowPrint"], "false")
        self.assertEqual(config.settings[0].name, "gam-print-dialog")
        self.assertEqual(config.settings[0].value, "false")
        self.assertEqual(config.fields[0].field_id, "LetterSubject")
        self.assertEqual(config.fields[0].text, "A%20B")
        self.assertEqual(config.fields[1].text, "AQID")
        self.assertEqual(config.fields[1].attributes["mimetype"], "image/*")
        self.assertEqual(config.optional_attributes[0].attributes["type"], "compInfo")
        self.assertEqual(config.optional_attributes[0].content, "receiver%3D1")
        self.assertEqual(config.requested_types[0]["mimetype"], "application/msword")

    def test_preserves_nested_caption_metadata_without_interpreting_it(self):
        xml = (
            '<word-document>'
            '<optional-attributes><attribute id="caption-config">'
            '<content><captions><caption fieldId="SignOfSender">'
            '<signText>sender caption</signText></caption>'
            '<caption fieldId="SignOfSigner0">'
            '<signText>signer caption</signText></caption>'
            '</captions></content></attribute></optional-attributes>'
            '<extension><signText fieldId="SignOfSigner0">opaque</signText></extension>'
            '</word-document>'
        )
        config = parse_word_config(encoded(xml))
        optional = config.optional_attributes[0]
        self.assertIn("<captions>", optional.content_xml)
        self.assertIn('fieldId="SignOfSender"', optional.content_xml)
        self.assertIn('fieldId="SignOfSigner0"', optional.content_xml)
        self.assertIn("<signText>signer caption</signText>", optional.content_xml)
        self.assertEqual(len(config.extension_sections_xml), 1)
        self.assertIn('fieldId="SignOfSigner0"', config.extension_sections_xml[0])
        self.assertNotIn("signer caption", repr(optional))
        # Raw caption metadata remains opaque: this parser does not infer a
        # segment-to-signer relationship from XML presence or ordering.

    def test_only_explicit_edit_status_is_editable(self):
        editable = parse_word_config(encoded('<word-document status="edit"/>'))
        self.assertTrue(editable.is_editable)
        self.assertFalse(editable.open_read_only)

        for xml in (
            '<word-document/>',
            '<word-document status="view"/>',
            '<word-document status="readonly"/>',
            '<word-document status="protected"/>',
            '<word-document status="unknown"/>',
        ):
            with self.subTest(xml=xml):
                config = parse_word_config(encoded(xml))
                self.assertFalse(config.is_editable)
                self.assertTrue(config.open_read_only)

    def test_save_permission_does_not_make_view_state_editable(self):
        config = parse_word_config(encoded(
            '<word-document status="view">'
            '<permission allowSave="true" allowCopy="true" allowPrint="true"/>'
            '</word-document>'
        ))
        self.assertTrue(config.permissions["allowSave"] == "true")
        self.assertFalse(config.is_editable)
        self.assertTrue(config.open_read_only)

    def test_accepts_xml_whitespace_in_base64(self):
        value = encoded('<word-document status="edit"/>')
        spaced = value[:8] + "\n  " + value[8:]
        self.assertEqual(parse_word_config(spaced).root_attributes["status"], "edit")

    def test_preserves_duplicate_field_ids_and_order(self):
        xml = (
            '<word-document><fields>'
            '<field id="x">first</field><field id="x">second</field>'
            '</fields></word-document>'
        )
        config = parse_word_config(encoded(xml))
        self.assertEqual([item.text for item in config.fields], ["first", "second"])

    def test_rejects_invalid_base64_and_non_utf8(self):
        for value in ("not-base64!", "%%%"):
            with self.subTest(value=value), self.assertRaises(WordConfigError):
                parse_word_config(value)
        bad_utf8 = base64.b64encode(b"\xff").decode("ascii")
        with self.assertRaises(WordConfigError):
            parse_word_config(bad_utf8)

    def test_rejects_dtd_entities_and_wrong_root(self):
        cases = (
            '<!DOCTYPE word-document [<!ENTITY x "bad">]><word-document/>',
            '<other/>',
        )
        for xml in cases:
            with self.subTest(xml=xml), self.assertRaises(WordConfigError):
                parse_word_config(encoded(xml))

    def test_rejects_missing_field_id_and_invalid_nested_content(self):
        cases = (
            '<word-document><fields><field>value</field></fields></word-document>',
            '<word-document><fields><field id="x"><nested/></field></fields></word-document>',
            '<word-document><settings><setting>value</setting></settings></word-document>',
        )
        for xml in cases:
            with self.subTest(xml=xml), self.assertRaises(WordConfigError):
                parse_word_config(encoded(xml))

    def test_enforces_encoded_and_decoded_size_limits(self):
        value = encoded('<word-document/>')
        with self.assertRaises(WordConfigError):
            parse_word_config(value, max_encoded_chars=4)
        with self.assertRaises(WordConfigError):
            parse_word_config(value, max_decoded_bytes=4)

    def test_all_size_limits_require_positive_builtin_integers(self):
        value = encoded('<word-document/>')
        invalid_values = (True, False, 1.5, 16.0, "16", 0, -1, None)
        for parameter in ("max_encoded_chars", "max_decoded_bytes"):
            for limit in invalid_values:
                with self.subTest(parameter=parameter, limit=limit):
                    with self.assertRaisesRegex(ValueError, "size limits must be positive integers"):
                        parse_word_config(value, **{parameter: limit})

    def test_rejects_non_text_input(self):
        with self.assertRaises(TypeError):
            parse_word_config(b"<word-document/>")  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
