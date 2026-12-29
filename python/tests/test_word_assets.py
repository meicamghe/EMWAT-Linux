import base64
import os
from pathlib import Path
import tempfile
import unittest

from emwat_linux.word_assets import (
    SignTextCaptionItem,
    WriterAssetMappingError,
    WriterGraphicUpdate,
    apply_writer_graphic_updates,
    build_writer_graphic_updates,
    build_staged_writer_graphic_updates,
    inspect_word_assets,
    select_sign_text_caption_item_for_source_child,
    resolve_sign_text_alignment_values,
    resolve_sign_text_font_settings,
)
from emwat_linux.word_config import parse_word_config


PNG_PAYLOAD = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8
JPEG_PAYLOAD = b"\xff\xd8\xff" + b"\x00" * 8 + b"\xff\xd9"
PNG_BASE64 = "iVBORw0KGgoAAAAAAAAAAA=="


def config(xml):
    return parse_word_config(base64.b64encode(xml.encode()).decode())


class FakeGraphic:
    def __init__(self, url):
        self.url = url
        self.calls = 0

    def getPropertyValue(self, name):
        if name != "GraphicURL":
            raise KeyError(name)
        return self.url

    def setPropertyValue(self, name, value):
        if name != "GraphicURL":
            raise KeyError(name)
        self.calls += 1
        self.url = value


class WriteOnlyGraphicURL(FakeGraphic):
    def __init__(self, url, graphic, fail_on_set=False):
        super().__init__(url)
        self.graphic = graphic
        self.fail_on_set = fail_on_set

    def getPropertyValue(self, name):
        if name == "Graphic":
            return self.graphic
        if name == "GraphicURL":
            raise RuntimeError("GraphicURL is write-only")
        raise KeyError(name)

    def setPropertyValue(self, name, value):
        if name == "Graphic":
            self.graphic = value
            return
        if name != "GraphicURL":
            raise KeyError(name)
        if self.fail_on_set:
            raise RuntimeError("UNO setter failed")
        self.calls += 1
        self.url = value
        self.graphic = ("updated", value)


class FakeGraphicContainer:
    def __init__(self, values):
        self.values = values

    def getElementNames(self):
        return tuple(self.values)

    def getByName(self, name):
        return self.values[name]


class FakeDocument:
    def __init__(self, values):
        self.graphics = FakeGraphicContainer(values)

    def getGraphicObjects(self):
        return self.graphics


class WordAssetMappingTests(unittest.TestCase):
    def test_inventories_sign_text_field_ids_without_pairing_payloads(self):
        xml = (
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "<field id='SignOfSenderStart&#8224;SignOfSenderEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "<field id='SignOfSignerStart0&#8224;SignOfSignerEnd0' "
            "fieldId='SignOfSigner0' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions>"
            "<signText>SignOfSender<signText>sender caption</signText></signText>"
            "<signText>SignOfSigner0<signText>signer caption</signText></signText>"
            "</captions></content></attribute></optional-attributes></word-document>"
        )
        inventory = inspect_word_assets(config(xml))
        self.assertEqual(
            [
                (item.field_id, item.occurrence_count, item.matching_image_field_indices)
                for item in inventory.sign_text_fields
            ],
            [
                ("SignOfSender", 1, (1,)),
                ("SignOfSigner0", 1, (2,)),
            ],
        )
        self.assertNotIn("sender caption", repr(inventory.sign_text_fields))
        self.assertNotIn("signer caption", repr(inventory.sign_text_fields))
        # No segment index or Writer target is inferred from XML order.
        self.assertFalse(hasattr(inventory.sign_text_fields[0], "segment_index"))
        self.assertFalse(hasattr(inventory.sign_text_fields[0], "target_name"))

    def test_sign_text_does_not_match_xml_id_or_technical_twin_without_explicit_field_id(self):
        xml = (
            "<word-document><fields>"
            "<field id='SignOfSignerStart0&#8224;SignOfSignerEnd0' "
            "mimetype='image/*' encryption='base64'/>"
            "<field id='SignOfSigner0' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSigner0"
            "<caption>signer caption</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        inventory = inspect_word_assets(config(xml))
        self.assertEqual(len(inventory.sign_text_fields), 1)
        self.assertEqual(inventory.sign_text_fields[0].field_id, "SignOfSigner0")
        self.assertEqual(inventory.sign_text_fields[0].matching_image_field_indices, ())

    def test_selects_caption_by_original_child_index_not_segment_ordinal(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption></caption><caption>سلام</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        inventory = inspect_word_assets(config(xml))
        metadata = inventory.sign_text_fields[0]
        self.assertEqual(metadata.occurrence_count, 2)
        self.assertEqual(metadata.occurrence_text_lengths, (0, 4))
        self.assertEqual(len(metadata.caption_items), 1)
        self.assertEqual(metadata.caption_items[0].text, "سلام")
        self.assertEqual(
            tuple(item.source_child_index for item in metadata.caption_item_slots),
            (0, 1),
        )
        self.assertEqual(
            tuple(item.text for item in metadata.caption_item_slots),
            ("", "سلام"),
        )
        self.assertEqual(metadata.caption_items[0].source_child_index, 1)
        self.assertIsNone(select_sign_text_caption_item_for_source_child(metadata, 0))
        self.assertEqual(
            select_sign_text_caption_item_for_source_child(metadata, 1).text,
            "سلام",
        )
        self.assertIsNone(select_sign_text_caption_item_for_source_child(metadata, 2))

    def test_parses_native_sign_text_caption_item_properties_without_repr_leak(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption fontNameRTL='IRNazanin' fontNameLTR='Times New Roman' "
            "fontStyleRTL='bold' fontStyleLTR='regular' fontSizeRTL='12' "
            "fontSizeLTR='10' Align='right' VAlign='middle'>نام امضاکننده</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        inventory = inspect_word_assets(config(xml))
        metadata = inventory.sign_text_fields[0]
        self.assertEqual(metadata.field_id, "SignOfSender")
        self.assertEqual(metadata.occurrence_count, 1)
        self.assertEqual(metadata.occurrence_text_lengths, (13,))
        self.assertEqual(metadata.matching_image_field_indices, (0,))
        item = metadata.caption_items[0]
        self.assertEqual(item.text, "نام امضاکننده")
        self.assertEqual(item.font_name_rtl, "IRNazanin")
        self.assertEqual(item.font_name_ltr, "Times New Roman")
        self.assertEqual(item.font_style_rtl, "bold")
        self.assertEqual(item.font_style_ltr, "regular")
        self.assertEqual(item.font_size_rtl, "12")
        self.assertEqual(item.font_size_ltr, "10")
        self.assertEqual(item.align, "right")
        self.assertEqual(item.valign, "middle")
        self.assertEqual(item.source_child_index, 0)
        self.assertNotIn("نام امضاکننده", repr(inventory.sign_text_fields))

    def test_resolves_native_horizontal_and_vertical_alignment_ordinals(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption Align='right' VAlign='middle'>caption</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        item = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items[0]
        self.assertEqual(resolve_sign_text_alignment_values(item), (1, 5))

    def test_native_alignment_defaults_and_unknown_values(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption>default alignment</caption>"
            "<caption Align='center' VAlign='bottom'>explicit defaults</caption>"
            "<caption Align='diagonal' VAlign='unknown'>unknown</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        items = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items
        self.assertEqual(resolve_sign_text_alignment_values(items[0]), (2, 6))
        self.assertEqual(resolve_sign_text_alignment_values(items[1]), (2, 6))
        self.assertEqual(resolve_sign_text_alignment_values(items[2]), (0, 0))

    def test_native_alignment_tokens_use_case_insensitive_exact_comparison(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption Align='RIGHT' VAlign='MIDDLE'>case-insensitive</caption>"
            "<caption Align='left-right' VAlign='bottom-middle'>not exact</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        items = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items
        self.assertEqual(resolve_sign_text_alignment_values(items[0]), (1, 5))
        self.assertEqual(resolve_sign_text_alignment_values(items[1]), (0, 0))

    def test_native_font_selection_uses_direction_and_scales_with_round(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption fontNameRTL='Nazanin' fontNameLTR='Times New Roman' "
            "fontStyleRTL='BOLD italic' fontStyleLTR='underline strikeout' "
            "fontSizeRTL='12' fontSizeLTR='7'>caption</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        item = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items[0]
        rtl = resolve_sign_text_font_settings(item, direction=1, scale=1.5)
        ltr = resolve_sign_text_font_settings(item, direction=2, scale=1.5)
        self.assertEqual((rtl.font_name, rtl.font_size, rtl.style_flags), ("Nazanin", 18, 3))
        # Delphi System.Round uses nearest/ties-to-even: 7 * 1.5 = 10.5 -> 10.
        self.assertEqual((ltr.font_name, ltr.font_size, ltr.style_flags), ("Times New Roman", 10, 12))

    def test_native_font_scaling_quantizes_scale_to_ieee754_single(self):
        item = SignTextCaptionItem(
            text="caption",
            font_size_ltr="5",
        )
        # Native FMUL reads a 32-bit Single. 0.1f is slightly above 0.1,
        # so 5 * 0.1f is just above 0.5 and Delphi Round returns 1.
        tenth = resolve_sign_text_font_settings(item, direction=2, scale=0.1)
        self.assertEqual(tenth.font_size, 1)
        # 0.7f is slightly below 0.7, so 5 * 0.7f is below 3.5
        # and Delphi Round returns 3 (unlike rounding the Python 0.7 value).
        seven_tenths = resolve_sign_text_font_settings(item, direction=2, scale=0.7)
        self.assertEqual(seven_tenths.font_size, 3)

    def test_native_direction_enum_selects_rtl_and_ltr_triplets(self):
        item = SignTextCaptionItem(
            text="caption",
            font_name_rtl="Nazanin",
            font_name_ltr="Arial",
            font_size_rtl="12",
            font_size_ltr="9",
        )
        rtl = resolve_sign_text_font_settings(item, direction=1, scale=1.0)
        ltr = resolve_sign_text_font_settings(item, direction=2, scale=1.0)
        self.assertEqual((rtl.font_name, rtl.font_size), ("Nazanin", 12))
        self.assertEqual((ltr.font_name, ltr.font_size), ("Arial", 9))

    def test_native_font_defaults_and_unknown_direction_select_ltr(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption fontNameRTL='Nazanin' fontSizeRTL='12' fontNameLTR='' fontSizeLTR='0'>caption</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        item = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items[0]
        settings = resolve_sign_text_font_settings(item, direction=0, scale=1.25)
        self.assertEqual((settings.font_name, settings.font_size, settings.style_flags), ("Tahoma", 10, 0))

    def test_caption_settings_support_named_child_elements_without_text_fallback(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption>Visible caption"
            "<fontNameRTL>Nazanin</fontNameRTL>"
            "<fontStyleRTL>semiBold+Italicized</fontStyleRTL>"
            "<fontSizeRTL>12</fontSizeRTL>"
            "<Align>right</Align><VAlign>middle</VAlign>"
            "</caption></signText></captions></content></attribute>"
            "</optional-attributes></word-document>"
        )
        item = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items[0]
        self.assertEqual(item.text, "Visible caption")
        self.assertEqual(item.font_name_rtl, "Nazanin")
        self.assertEqual(item.font_size_rtl, "12")
        self.assertEqual(resolve_sign_text_alignment_values(item), (1, 5))
        settings = resolve_sign_text_font_settings(item, direction=1, scale=1.0)
        self.assertEqual((settings.font_name, settings.font_size, settings.style_flags), ("Nazanin", 12, 0x03))

    def test_native_font_style_words_are_case_insensitive_substrings(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions><signText>SignOfSender"
            "<caption fontStyleRTL='semiBold+Italicized+underline+strikeout'>caption</caption>"
            "</signText></captions></content></attribute></optional-attributes></word-document>"
        )
        item = inspect_word_assets(config(xml)).sign_text_fields[0].caption_items[0]
        settings = resolve_sign_text_font_settings(item, direction=1, scale=1.0)
        self.assertEqual(settings.style_flags, 0x0F)

    def test_prefers_native_field_id_over_twin_field_name_base(self):
        xml = (
            "<word-document><fields>"
            "<field id='OtherImageStart&#8224;OtherImageEnd' "
            "fieldId='SignOfSender' mimetype='image/*' encryption='base64'/>"
            "</fields><optional-attributes><attribute id='caption-config'>"
            "<content><captions>"
            "<signText>SignOfSender<signText>caption</signText></signText>"
            "</captions></content></attribute></optional-attributes></word-document>"
        )
        inventory = inspect_word_assets(config(xml))
        self.assertEqual(len(inventory.sign_text_fields), 1)
        self.assertEqual(inventory.sign_text_fields[0].field_id, "SignOfSender")
        self.assertEqual(inventory.sign_text_fields[0].matching_image_field_indices, (0,))

    def test_accepts_generic_image_mime_for_unresolved_external_parameter(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        self.assertEqual(inventory.images[0].mimetype, "image/*")
        self.assertEqual(inventory.images[0].data, b"")
        self.assertEqual(inventory.unresolved_external_parameter_fields, ((0, "signData"),))

    def test_resolves_generic_image_mime_from_inline_payload_signature(self):
        payload = base64.b64encode(b"\x89PNG\r\n\x1a\npayload").decode("ascii")
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            f"<field id='InlineImage' mimetype='image/*' encryption='base64'>{payload}</field>"
            "</fields></word-document>"
        ))
        self.assertEqual(inventory.images[0].mimetype, "image/png")
        self.assertEqual(inventory.images[0].data, b"\x89PNG\r\n\x1a\npayload")

    def test_rejects_unrecognized_generic_image_payload_signature(self):
        with self.assertRaisesRegex(WriterAssetMappingError, "unsupported_image_payload_format"):
            inspect_word_assets(config(
                "<word-document><fields>"
                "<field id='InlineImage' mimetype='image/*' encryption='base64'>AQID</field>"
                "</fields></word-document>"
            ))

    def test_extracts_image_bytes_and_all_twenty_signer_slots(self):
        xml = (
            "<word-document><fields>"
            "<field id='LetterSignerPer0' encryption='urlencoded'>A%20B</field>"
            "<field id='LetterSignerDep0'>Dept</field>"
            "<field id='LetterSignerUnit19'>Unit</field>"
            "<field id='LetterSignerIndexUnit0'>Index unit</field>"
            "<field id='SignNumberOfSigner0'>7</field>"
            "<field id='BehalfNameOfSigner0'>For another</field>"
            "<field id='SignOfSignerStart19&#8224;SignOfSignerEnd19' mimetype='image/png' encryption='base64'>AQID</field>"
            "<field id='SenderSignature' mimetype='image/png' encryption='base64'>BAUG</field>"
            "<field id='EmptySignature' mimetype='image/tif' encryption='base64'/>"
            "</fields></word-document>"
        )
        inventory = inspect_word_assets(config(xml))
        self.assertEqual(inventory.signer_slot_count, 2)
        self.assertEqual(len(inventory.signer_slots), 20)
        self.assertEqual(inventory.signer_slots[0].person, "A B")
        self.assertEqual(inventory.signer_slots[0].department, "Dept")
        self.assertEqual(inventory.signer_slots[19].unit, "Unit")
        self.assertEqual(inventory.signer_slots[0].index_unit, "Index unit")
        self.assertEqual(inventory.signer_slots[0].signature_number, "7")
        self.assertEqual(inventory.signer_slots[0].behalf_name, "For another")
        self.assertIsNone(inventory.signer_slots[19].signature_image_field_index)
        # The technical twin marker remains on the image asset itself; its
        # numeric suffix must not bind that image to signer slot 19.
        self.assertEqual(inventory.signer_slots[1].person, "")
        self.assertEqual(inventory.images[0].data, b"\x01\x02\x03")
        self.assertEqual(inventory.images[0].mimetype, "image/png")
        self.assertEqual(
            (inventory.images[0].start_field_id, inventory.images[0].end_field_id),
            ("SignOfSignerStart19", "SignOfSignerEnd19"),
        )
        self.assertEqual(inventory.images[1].mimetype, "image/png")
        self.assertEqual(inventory.images[2].mimetype, "image/tif")
        self.assertEqual(inventory.empty_image_field_indices, (8,))

    def test_rejects_duplicate_signer_slot_members(self):
        with self.assertRaisesRegex(WriterAssetMappingError, "duplicate_signer_metadata_field"):
            inspect_word_assets(config(
                "<word-document><fields>"
                "<field id='LetterSignerPer0'>A</field>"
                "<field id='LetterSignerPer0'>B</field>"
                "</fields></word-document>"
            ))

    def test_preserves_external_signature_parameter_without_guessing_its_encoding(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' "
            "mimetype='image/png' paramId='signData' separator='&amp;' "
            "concater='\\n' concator='\\r' encryption='base64'/>"
            "<field id='SignOfSignerStart0&#8224;SignOfSignerEnd0' "
            "mimetype='image/png' encryption='base64'>AQID</field>"
            "</fields></word-document>"
        ))
        self.assertEqual(inventory.images[0].data, b"")
        self.assertEqual(inventory.images[0].field_id, "SignsStart†SignsEnd")
        self.assertEqual(
            (inventory.images[0].start_field_id, inventory.images[0].end_field_id),
            ("SignsStart", "SignsEnd"),
        )
        self.assertEqual(inventory.images[0].external_parameter, "signData")
        self.assertEqual(inventory.images[1].start_field_id, "SignOfSignerStart0")
        self.assertEqual(inventory.images[1].end_field_id, "SignOfSignerEnd0")
        self.assertEqual(inventory.images[1].data, b"\x01\x02\x03")
        self.assertIsNone(inventory.signer_slots[0].signature_image_field_index)
        # signData and SignOfSignerN markers are separate structures until
        # same-document signText/field-anchor evidence proves their join.
        self.assertEqual(inventory.unresolved_external_parameter_fields, ((0, "signData"),))
        self.assertEqual(inventory.empty_image_field_indices, ())
        reference = inventory.external_image_parameters[0]
        self.assertEqual(reference.parameter_id, "signData")
        self.assertEqual(reference.separator, "&")
        self.assertEqual(reference.concater, "\\n")
        self.assertEqual(reference.concator, "\\r")
        self.assertEqual(reference.encryption, "base64")

    def test_technical_signature_twin_without_image_mime_does_not_assign_signer(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignOfSignerStart0&#8224;SignOfSignerEnd0'>not-image</field>"
            "</fields></word-document>"
        ))
        self.assertEqual(inventory.images, ())
        self.assertEqual(inventory.signer_slot_count, 0)
        self.assertTrue(all(
            slot.signature_image_field_index is None
            for slot in inventory.signer_slots
        ))

    def test_rejects_unsupported_image_mime_and_non_base64_image(self):
        cases = (
            "<field id='x' mimetype='image/webp' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>",
            "<field id='x' mimetype='image/png'>AQID</field>",
        )
        for field in cases:
            with self.subTest(field=field), self.assertRaises(WriterAssetMappingError):
                inspect_word_assets(config(f"<word-document><fields>{field}</fields></word-document>"))

    def test_builds_updates_by_stable_field_index_not_duplicate_field_id(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='Signature' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "<field id='Signature' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "</fields></word-document>"
        ))
        updates = build_writer_graphic_updates(inventory, {0: "SignatureA", 1: "SignatureB"})
        self.assertEqual([item.target_name for item in updates], ["SignatureA", "SignatureB"])
        self.assertEqual([item.data for item in updates], [PNG_PAYLOAD, PNG_PAYLOAD])

    def test_external_sign_data_is_never_treated_as_inline_image_bytes(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64' separator='&amp;'/>"
            "</fields></word-document>"
        ))
        with self.assertRaisesRegex(
            WriterAssetMappingError, "external_image_parameter_unresolved"
        ):
            build_writer_graphic_updates(inventory, {0: "SignatureGraphic"})



    def test_builds_staged_sign_data_updates_only_for_exact_end_anchor_candidates(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=0,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "staged.raw"
            path.write_bytes(b"opaque decoded signData source bytes")
            rasterized_path = Path(temp) / "processed.jpg"
            rasterized_path.write_bytes(JPEG_PAYLOAD)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=0,
                path=path,
                rasterized_path=rasterized_path,
            )
            updates = build_staged_writer_graphic_updates(
                (segment,), (candidate,), inventory
            )
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0].target_name, "Image1")
        self.assertEqual(updates[0].mimetype, "image/jpeg")
        self.assertEqual(updates[0].occurrence_index, 0)
        self.assertEqual(updates[0].data, JPEG_PAYLOAD)

    def test_staged_sign_data_maps_by_accepted_index_not_source_segment_index(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=0,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "staged.raw"
            path.write_bytes(b"raw bytes after a skipped short source segment")
            rasterized_path = Path(temp) / "processed.jpg"
            rasterized_path.write_bytes(JPEG_PAYLOAD)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=1,
                accepted_index=0,
                path=path,
                rasterized_path=rasterized_path,
            )
            updates = build_staged_writer_graphic_updates(
                (segment,), (candidate,), inventory
            )
        self.assertEqual(len(updates), 1)
        self.assertEqual(updates[0].occurrence_index, 0)
        self.assertEqual(updates[0].target_name, "Image1")

    def test_staged_sign_data_never_uses_raw_payload_as_final_picture(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=0,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with tempfile.TemporaryDirectory() as temp:
            raw_path = Path(temp) / "staged.raw"
            raw_path.write_bytes(PNG_PAYLOAD)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=0,
                path=raw_path,
            )
            with self.assertRaisesRegex(
                WriterAssetMappingError, "signature_rasterized_output_required"
            ):
                build_staged_writer_graphic_updates(
                    (segment,), (candidate,), inventory
                )

            segment.rasterized_path = raw_path
            with self.assertRaisesRegex(
                WriterAssetMappingError, "signature_rasterized_output_must_be_separate"
            ):
                build_staged_writer_graphic_updates(
                    (segment,), (candidate,), inventory
                )

    def test_staged_sign_data_rejects_raster_output_aliases_and_symlinks(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=0,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with tempfile.TemporaryDirectory() as temp:
            raw_path = Path(temp) / "staged.raw"
            raw_path.write_bytes(b"opaque decoded signData source bytes")
            rasterized_path = Path(temp) / "processed.jpg"
            os.link(raw_path, rasterized_path)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=0,
                path=raw_path,
                rasterized_path=rasterized_path,
            )
            with self.assertRaisesRegex(
                WriterAssetMappingError, "signature_rasterized_output_must_be_separate"
            ):
                build_staged_writer_graphic_updates(
                    (segment,), (candidate,), inventory
                )

            rasterized_path.unlink()
            symlink_path = Path(temp) / "processed-link.jpg"
            symlink_path.symlink_to(raw_path)
            segment.rasterized_path = symlink_path
            with self.assertRaisesRegex(
                WriterAssetMappingError, "signature_rasterized_output_not_regular_file"
            ):
                build_staged_writer_graphic_updates(
                    (segment,), (candidate,), inventory
                )

    def test_staged_sign_data_requires_native_jpeg_raster_output(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=0,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with tempfile.TemporaryDirectory() as temp:
            raw_path = Path(temp) / "staged.raw"
            raw_path.write_bytes(b"opaque decoded signData source bytes")
            rasterized_path = Path(temp) / "processed.png"
            rasterized_path.write_bytes(PNG_PAYLOAD)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=0,
                path=raw_path,
                rasterized_path=rasterized_path,
            )
            with self.assertRaisesRegex(
                WriterAssetMappingError, "signature_rasterized_output_not_jpeg"
            ):
                build_staged_writer_graphic_updates(
                    (segment,), (candidate,), inventory
                )

    def test_staged_sign_data_rejects_truncated_jpeg_raster_output(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=0,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with tempfile.TemporaryDirectory() as temp:
            raw_path = Path(temp) / "staged.raw"
            raw_path.write_bytes(b"opaque decoded signData source bytes")
            rasterized_path = Path(temp) / "processed.jpg"
            rasterized_path.write_bytes(b"\xff\xd8\xff" + b"\x00" * 12)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=0,
                path=raw_path,
                rasterized_path=rasterized_path,
            )
            with self.assertRaisesRegex(
                WriterAssetMappingError, "signature_rasterized_output_not_jpeg"
            ):
                build_staged_writer_graphic_updates(
                    (segment,), (candidate,), inventory
                )

    def test_staged_sign_data_rejects_multiple_segments_without_writer_order_crosswalk(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        segments = tuple(
            SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=index,
                path=Path(f"not-read-{index}.png"),
            )
            for index in range(2)
        )
        candidates = tuple(
            SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                matched_member="SignsEnd",
                writer_graphic_name=f"Image{index + 1}",
                match_kind="twin_end_anchor_offset",
                occurrence_index=index,
                twin_start_field_index=0,
                twin_end_field_index=1,
            )
            for index in range(2)
        )
        with self.assertRaisesRegex(
            WriterAssetMappingError,
            "signature_multi_segment_writer_crosswalk_unproven",
        ):
            build_staged_writer_graphic_updates(segments, candidates, inventory)

    def test_staged_sign_data_rejects_nonzero_single_segment_ordinal(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        segment = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            parameter_id="signData",
            segment_index=1,
            path=Path("not-read.png"),
        )
        candidate = SimpleNamespace(
            field_index=0,
            field_id="SignsStart†SignsEnd",
            matched_member="SignsEnd",
            writer_graphic_name="Image1",
            match_kind="twin_end_anchor_offset",
            occurrence_index=1,
            twin_start_field_index=0,
            twin_end_field_index=1,
        )
        with self.assertRaisesRegex(
            WriterAssetMappingError,
            "signature_single_segment_occurrence_not_zero",
        ):
            build_staged_writer_graphic_updates((segment,), (candidate,), inventory)

    def test_staged_sign_data_rejects_range_only_or_wrong_occurrence_candidates(self):
        from types import SimpleNamespace
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/*' "
            "paramId='signData' encryption='base64'/>"
            "</fields></word-document>"
        ))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "staged.raw"
            path.write_bytes(b"opaque decoded signData source bytes")
            rasterized_path = Path(temp) / "processed.jpg"
            rasterized_path.write_bytes(JPEG_PAYLOAD)
            segment = SimpleNamespace(
                field_index=0,
                field_id="SignsStart†SignsEnd",
                parameter_id="signData",
                segment_index=0,
                path=path,
                rasterized_path=rasterized_path,
            )
            for match_kind, occurrence in (
                ("twin_range_anchor", 0),
                ("twin_end_anchor_offset", 1),
                ("text_frame_field_end_anchor", 0),
            ):
                candidate = SimpleNamespace(
                    field_index=0,
                    field_id="SignsStart†SignsEnd",
                    matched_member="SignsEnd",
                    writer_graphic_name="Image1",
                    match_kind=match_kind,
                    occurrence_index=occurrence,
                    twin_start_field_index=0,
                    twin_end_field_index=1,
                )
                with self.subTest(match_kind=match_kind, occurrence=occurrence):
                    with self.assertRaises(WriterAssetMappingError):
                        build_staged_writer_graphic_updates(
                            (segment,), (candidate,), inventory
                        )

    def test_applies_multiple_occurrence_updates_with_unique_files(self):
        document = FakeDocument({
            "sig0": FakeGraphic("file:///old0.png"),
            "sig1": FakeGraphic("file:///old1.png"),
        })
        updates = (
            WriterGraphicUpdate(0, "Signature", "sig0", "image/png", PNG_PAYLOAD, 0),
            WriterGraphicUpdate(0, "Signature", "sig1", "image/png", PNG_PAYLOAD, 1),
        )
        with tempfile.TemporaryDirectory() as temp:
            result = apply_writer_graphic_updates(document, updates, Path(temp))
            self.assertEqual(result, ("sig0", "sig1"))
            self.assertTrue(document.graphics.values["sig0"].url.endswith("emwat-image-0-0.png"))
            self.assertTrue(document.graphics.values["sig1"].url.endswith("emwat-image-0-1.png"))

    def test_writer_payload_gate_accepts_supported_format_signatures(self):
        cases = (
            ("image/png", PNG_PAYLOAD),
            ("image/jpeg", b"\xff\xd8\xffpayload"),
            ("image/jpg", b"\xff\xd8\xffpayload"),
            ("image/gif", b"GIF89apayload"),
            ("image/tif", b"II*\x00payload"),
            ("image/tiff", b"MM\x00*payload"),
            ("image/bmp", b"BMpayload"),
        )
        for mimetype, payload in cases:
            with self.subTest(mimetype=mimetype):
                document = FakeDocument({"sig": FakeGraphic("file:///old.img")})
                update = WriterGraphicUpdate(0, "Signature", "sig", mimetype, payload)
                with tempfile.TemporaryDirectory() as tmp:
                    self.assertEqual(
                        apply_writer_graphic_updates(document, (update,), Path(tmp)),
                        ("sig",),
                    )

    def test_writer_update_rejects_mime_payload_mismatch(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='Signature' mimetype='image/png' encryption='base64'>AQID</field>"
            "</fields></word-document>"
        ))
        with self.assertRaisesRegex(
            WriterAssetMappingError, "writer_graphic_payload_mimetype_mismatch"
        ):
            build_writer_graphic_updates(inventory, {0: "SignatureGraphic"})

    def test_apply_rejects_invalid_payload_before_uno_access(self):
        class MustNotBeQueried:
            def getGraphicObjects(self):
                raise AssertionError("UNO must not be accessed for invalid payload")

        update = WriterGraphicUpdate(0, "Signature", "sig", "image/png", b"not-png")
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(
                WriterAssetMappingError, "writer_graphic_payload_mimetype_mismatch"
            ):
                apply_writer_graphic_updates(MustNotBeQueried(), (update,), Path(tmp))

    def test_refuses_implicit_or_ambiguous_targets(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='Sig0' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "<field id='Sig1' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "</fields></word-document>"
        ))
        with self.assertRaisesRegex(WriterAssetMappingError, "duplicate_writer_graphic_target"):
            build_writer_graphic_updates(inventory, {0: "Same", 1: "Same"})
        with self.assertRaisesRegex(WriterAssetMappingError, "unknown_field"):
            build_writer_graphic_updates(inventory, {9: "Unknown"})
        empty = inspect_word_assets(config(
            "<word-document><fields><field id='Sig' mimetype='image/png' encryption='base64'/></fields></word-document>"
        ))
        with self.assertRaisesRegex(WriterAssetMappingError, "empty_image_field_not_applied"):
            build_writer_graphic_updates(empty, {0: "Sig"})

    def test_applies_existing_graphics_and_keeps_frame_properties(self):
        document = FakeDocument({"sig": FakeGraphic("file:///old.png")})
        update = WriterGraphicUpdate(0, "Signature", "sig", "image/png", PNG_PAYLOAD)
        with tempfile.TemporaryDirectory() as tmp:
            result = apply_writer_graphic_updates(document, (update,), Path(tmp))
            self.assertEqual(result, ("sig",))
            graphic = document.graphics.values["sig"]
            self.assertTrue(graphic.url.endswith("emwat-image-0-0.png"))
            self.assertEqual(graphic.calls, 1)

    def test_validates_all_targets_before_mutation(self):
        document = FakeDocument({"sig": FakeGraphic("file:///old.png")})
        updates = (
            WriterGraphicUpdate(0, "Signature", "sig", "image/png", PNG_PAYLOAD),
            WriterGraphicUpdate(1, "QR", "missing", "image/png", PNG_PAYLOAD),
        )
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(KeyError, "writer_graphic_object_not_found"):
                apply_writer_graphic_updates(document, updates, Path(tmp))
        self.assertEqual(document.graphics.values["sig"].url, "file:///old.png")

    def test_rolls_back_prior_graphics_when_later_setter_fails(self):
        class FailsOnSecond(FakeGraphic):
            def setPropertyValue(self, name, value):
                if value.startswith("file:") and "image-1" in value:
                    raise RuntimeError("UNO setter failed")
                super().setPropertyValue(name, value)

        document = FakeDocument({
            "one": FakeGraphic("file:///old-one.png"),
            "two": FailsOnSecond("file:///old-two.png"),
        })
        updates = (
            WriterGraphicUpdate(0, "Sig0", "one", "image/png", PNG_PAYLOAD),
            WriterGraphicUpdate(1, "Sig1", "two", "image/png", PNG_PAYLOAD),
        )
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(WriterAssetMappingError, "update_failed"):
                apply_writer_graphic_updates(document, updates, Path(tmp))
        self.assertEqual(document.graphics.values["one"].url, "file:///old-one.png")
        self.assertEqual(document.graphics.values["two"].url, "file:///old-two.png")

    def test_rolls_back_imported_graphics_when_graphic_url_is_write_only(self):
        first = WriteOnlyGraphicURL("file:///old-one.png", "old-graphic-one")
        second = WriteOnlyGraphicURL(
            "file:///old-two.png", "old-graphic-two", fail_on_set=True
        )
        document = FakeDocument({"one": first, "two": second})
        updates = (
            WriterGraphicUpdate(0, "Sig0", "one", "image/png", PNG_PAYLOAD),
            WriterGraphicUpdate(1, "Sig1", "two", "image/png", PNG_PAYLOAD),
        )
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(WriterAssetMappingError, "update_failed"):
                apply_writer_graphic_updates(document, updates, Path(tmp))
        self.assertEqual(first.graphic, "old-graphic-one")
        self.assertEqual(second.graphic, "old-graphic-two")

    def test_rejects_incomplete_rollback(self):
        class BrokenGraphic(FakeGraphic):
            def setPropertyValue(self, name, value):
                if value.startswith("file:"):
                    raise RuntimeError("setter failure")
                raise RuntimeError("rollback failure")

        document = FakeDocument({"sig": BrokenGraphic("file:///old.png")})
        update = WriterGraphicUpdate(0, "Sig", "sig", "image/png", PNG_PAYLOAD)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(WriterAssetMappingError, "rollback_incomplete"):
                apply_writer_graphic_updates(document, (update,), Path(tmp))


    def test_only_single_nonempty_twin_marker_pair_is_split(self):
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "<field id='single' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "<field id='A&#8224;B&#8224;C' mimetype='image/png' encryption='base64'>iVBORw0KGgoAAAAAAAAAAA==</field>"
            "</fields></word-document>"
        ))
        self.assertEqual(
            (inventory.images[0].start_field_id, inventory.images[0].end_field_id),
            ("SignsStart", "SignsEnd"),
        )
        self.assertEqual(
            (inventory.images[1].start_field_id, inventory.images[1].end_field_id),
            (None, None),
        )
        self.assertEqual(
            (inventory.images[2].start_field_id, inventory.images[2].end_field_id),
            (None, None),
        )

    def test_tolerant_inventory_reports_bad_image_field_and_continues(self):
        valid_png = base64.b64encode(b"\x89PNG\r\n\x1a\npayload").decode("ascii")
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            "<field id='UnsupportedInline' mimetype='image/*' encryption='base64'>AQID</field>"
            f"<field id='ValidInline' mimetype='image/png' encryption='base64'>{valid_png}</field>"
            "</fields></word-document>"
        ), strict=False)

        self.assertEqual([item.field_index for item in inventory.images], [1])
        self.assertEqual(inventory.images[0].field_id, "ValidInline")
        self.assertEqual(len(inventory.image_errors), 1)
        error = inventory.image_errors[0]
        self.assertEqual(error.field_index, 0)
        self.assertEqual(error.field_id, "UnsupportedInline")
        self.assertEqual(error.error_code, "unsupported_image_payload_format")
        self.assertEqual(error.payload_length_bytes, 3)
        self.assertEqual(error.payload_kind, "unknown_binary")


    def test_tolerant_inventory_classifies_encoded_image_path_without_exposing_it(self):
        image_path = b"C:" + bytes([92]) + b"Temp" + bytes([92]) + b"signature.png"
        encoded_path = base64.b64encode(image_path).decode("ascii")
        inventory = inspect_word_assets(config(
            "<word-document><fields>"
            f"<field id='PathLikeImage' mimetype='image/*' encryption='base64'>{encoded_path}</field>"
            "</fields></word-document>"
        ), strict=False)

        self.assertEqual(len(inventory.images), 0)
        self.assertEqual(len(inventory.image_errors), 1)
        self.assertEqual(inventory.image_errors[0].error_code, "unsupported_image_payload_format")
        self.assertEqual(inventory.image_errors[0].payload_kind, "text_path_candidate")
        self.assertNotIn(image_path.decode("utf-8"), repr(inventory))


if __name__ == "__main__":
    unittest.main()
