import base64
import unittest

from emwat_linux.word_config import parse_word_config
from emwat_linux.word_config_apply import apply_exact_word_config_fields
from emwat_linux.writer_inspector import WriterDocumentCatalog, WriterTextFieldInfo


def config(xml):
    return parse_word_config(base64.b64encode(xml.encode()).decode())


class FakePropertyInfo:
    def __init__(self, names):
        self.names = set(names)

    def hasPropertyByName(self, name):
        return name in self.names


class FakeUserProperties:
    def __init__(self, values):
        self.values = dict(values)
        self.info = FakePropertyInfo(self.values)

    def getPropertySetInfo(self):
        return self.info

    def getPropertyValue(self, name):
        return self.values[name]

    def setPropertyValue(self, name, value):
        if name not in self.values:
            raise KeyError(name)
        self.values[name] = value

    def addProperty(self, name, _attributes, value):
        if name in self.values:
            raise KeyError(name)
        self.values[name] = value
        self.info.names.add(name)

    def removeProperty(self, name):
        self.values.pop(name)
        self.info.names.discard(name)


class FakeTextFields:
    def __init__(self, fail=False):
        self.refresh_count = 0
        self.fail = fail

    def refresh(self):
        self.refresh_count += 1
        if self.fail:
            raise RuntimeError("private UNO detail")


class FakeDocument:
    def __init__(self, values, *, refresh_fail=False):
        self.properties = FakeUserProperties(values)
        self.fields = FakeTextFields(refresh_fail)

    def getDocumentProperties(self):
        return type(
            "DocumentProperties",
            (),
            {"getUserDefinedProperties": lambda _self: self.properties},
        )()

    def getTextFields(self):
        return self.fields


def catalog(property_names, *, text_field_names=None, text_field_details=None):
    text_field_names = tuple(text_field_names if text_field_names is not None else property_names)
    fields = tuple(text_field_details) if text_field_details is not None else tuple(
        WriterTextFieldInfo(
            implementation_name="DocInfoCustom",
            property_names=("Name",),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name=name,
            enumeration_index=index,
        )
        for index, name in enumerate(text_field_names)
    )
    return WriterDocumentCatalog(
        bookmarks=(),
        named_ranges=(),
        text_sections=(),
        text_tables=(),
        text_frames=(),
        graphic_objects=(),
        document_indexes=(),
        text_fields=fields,
        custom_document_properties=tuple(sorted(property_names)),
        custom_document_properties_in_info_order=tuple(property_names),
    )


class FakeTextRange:
    def __init__(self, value):
        self.value = value

    def getString(self):
        return self.value

    def setString(self, value):
        self.value = value


class FakeRangePosition:
    def __init__(self, position):
        self.position = position


class FakeCompareText:
    def compareRegionStarts(self, left, right):
        # UNO returns 1 when the left range is before the right range.
        return (left.position < right.position) - (left.position > right.position)


class FakePositionedRange(FakeTextRange):
    def __init__(self, value, start, end, text):
        super().__init__(value)
        self.start = start
        self.end = end
        self.text = text

    def getText(self):
        return self.text

    def getStart(self):
        return FakeRangePosition(self.start)

    def getEnd(self):
        return FakeRangePosition(self.end)


class FakeNativeTextField:
    def __init__(self, name, anchor):
        self.name = name
        self.anchor = anchor

    def getImplementationName(self):
        return "SwXTextField"

    def getPropertyValue(self, name):
        if name != "Name":
            raise AssertionError("only exact custom field names may be read")
        return self.name

    def getAnchor(self):
        return self.anchor


class FakeTextFieldEnumeration:
    def __init__(self, values):
        self.values = iter(values)
        self.next_value = None
        self.has_next = False

    def hasMoreElements(self):
        if not self.has_next:
            self.next_value = next(self.values, None)
            self.has_next = self.next_value is not None
        return self.has_next

    def nextElement(self):
        if not self.hasMoreElements():
            raise StopIteration
        value = self.next_value
        self.next_value = None
        self.has_next = False
        return value


class FakeNativeTextFields(FakeTextFields):
    def __init__(self, values):
        super().__init__()
        self.values = tuple(values)

    def createEnumeration(self):
        return FakeTextFieldEnumeration(self.values)


class FakeResultTextDocument(FakeDocument):
    def __init__(self, values, writer_fields):
        super().__init__(values)
        self.fields = FakeNativeTextFields(writer_fields)


class WordConfigApplyTests(unittest.TestCase):
    def test_applies_exact_properties_without_unproven_native_gate_or_conflating_letter_id(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain' encryption='urlencoded'>1405%2F09%2F30</field>"
            "<field id='LetterRegistrationNo' mimetype='text/plain'>01-02-1405</field>"
            "<field id='letterId' mimetype='text/plain'>A/123</field>"
            "<field id='Receivers' mimetype='text/plain'>receiver-list</field>"
            "<field id='SignsStart&#8224;SignsEnd' mimetype='image/jpeg' paramId='signData'/>"
            "</fields></word-document>"
        )
        names = (
            "LetterRegistrationDate", "LetterRegistrationNo", "letterId",
            "Receivers", "RtlDate",
        )
        document = FakeDocument({name: "old" for name in names})
        report = apply_exact_word_config_fields(
            document, parsed,
            catalog(names, text_field_names=(
                "LetterRegistrationDate", "LetterRegistrationNo",
                "letterId", "Receivers",
            )),
        )

        self.assertEqual(
            report.updated_field_ids,
            ("LetterRegistrationDate", "LetterRegistrationNo", "letterId"),
        )
        self.assertEqual(report.updated_field_indices, (0, 1, 2))
        # Writer's imported custom-property inventory does not prove the
        # native Windows RtlDate runtime gate. Preserve the supplied strings.
        self.assertFalse(report.native_transform_gate_enabled)
        self.assertEqual(
            report.native_transform_gate_source,
            "native_runtime_gate_not_proven",
        )
        self.assertEqual(document.properties.values["LetterRegistrationDate"], "1405/09/30")
        self.assertEqual(document.properties.values["LetterRegistrationNo"], "01-02-1405")
        self.assertEqual(document.properties.values["letterId"], "A/123")
        self.assertEqual(document.properties.values["Receivers"], "old")
        self.assertEqual(document.fields.refresh_count, 1)
        self.assertNotIn("1405", repr(report))


    def test_applies_native_fields_without_mimetype_or_encoding_attributes(self):
        # The supplied Almas diagnostic has these registration fields with no
        # mimetype/encryption attributes; the native decoder therefore retains
        # their XML text as strings and the exact custom-property path must apply.
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate'>1405/09/30</field>"
            "<field id='LetterRegistrationNo'>01-02-1405</field>"
            "<field id='letterId'>A/123</field>"
            "</fields></word-document>"
        )
        names = ("LetterRegistrationDate", "LetterRegistrationNo", "letterId")
        document = FakeDocument({name: "old" for name in names})
        report = apply_exact_word_config_fields(
            document, parsed,
            catalog(names, text_field_names=names),
        )
        self.assertEqual(
            report.updated_field_ids,
            ("LetterRegistrationDate", "LetterRegistrationNo", "letterId"),
        )
        self.assertEqual(document.properties.values["LetterRegistrationDate"], "1405/09/30")
        self.assertEqual(document.properties.values["LetterRegistrationNo"], "01-02-1405")
        self.assertEqual(document.properties.values["letterId"], "A/123")
        self.assertFalse(report.native_transform_gate_enabled)
        self.assertEqual(document.fields.refresh_count, 1)
        self.assertNotIn("1405", repr(report))

    def test_reports_native_field_result_text_candidates_without_writing_them(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain'>1405/09/30</field>"
            "<field id='LetterRegistrationNo' mimetype='text/plain'>1405/123</field>"
            "<field id='ProduceDate' mimetype='text/plain'>1405/09/29</field>"
            "<field id='Receivers' mimetype='text/plain'>receiver-list</field>"
            "</fields></word-document>"
        )
        writer_fields = (
            WriterTextFieldInfo(
                implementation_name="Input",
                property_names=("Content", "Anchor"),
                supported_services=("com.sun.star.text.TextField.Input",),
                enumeration_index=7,
                anchor_present=True,
                anchor_text_length_chars=22,
                anchor_marker_kind="letter_registration_date",
            ),
            WriterTextFieldInfo(
                implementation_name="Input",
                property_names=("Content", "Anchor"),
                supported_services=("com.sun.star.text.TextField.Input",),
                enumeration_index=8,
                anchor_present=True,
                anchor_text_length_chars=20,
                anchor_marker_kind="letter_registration_no",
            ),
            WriterTextFieldInfo(
                implementation_name="Input",
                property_names=("Content", "Anchor"),
                supported_services=("com.sun.star.text.TextField.Input",),
                enumeration_index=9,
                anchor_present=True,
                anchor_text_length_chars=10,
                anchor_marker_kind="receivers",
            ),
        )
        document = FakeDocument({"RtlDate": "old"})
        report = apply_exact_word_config_fields(
            document, parsed, catalog(("RtlDate",), text_field_details=writer_fields)
        )
        self.assertEqual(report.updated_field_ids, ())
        self.assertEqual(
            [item["field_id"] for item in report.native_result_text_candidates],
            ["LetterRegistrationDate", "LetterRegistrationNo", "Receivers"],
        )
        self.assertEqual(
            [item["writer_text_field_index"] for item in report.native_result_text_candidates],
            [7, 8, 9],
        )
        self.assertTrue(all(
            item["content_property_available"]
            for item in report.native_result_text_candidates
        ))
        self.assertEqual(report.native_result_text_unmapped_field_indices, (2,))
        self.assertEqual(report.native_result_text_ambiguous_field_indices, ())
        self.assertEqual(document.properties.values["RtlDate"], "old")

    def test_reports_ambiguous_native_result_text_anchor_without_guessing(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationNo' mimetype='text/plain'>1405/123</field>"
            "</fields></word-document>"
        )
        writer_fields = (
            WriterTextFieldInfo(
                implementation_name="InputA",
                property_names=("Content",),
                enumeration_index=1,
                anchor_marker_kind="letter_registration_no",
            ),
            WriterTextFieldInfo(
                implementation_name="InputB",
                property_names=("Content",),
                enumeration_index=2,
                anchor_marker_kind="letter_registration_no",
            ),
        )
        report = apply_exact_word_config_fields(
            FakeDocument({"RtlDate": "old"}),
            parsed,
            catalog(("RtlDate",), text_field_details=writer_fields),
        )
        self.assertEqual(report.native_result_text_candidates, ())
        self.assertEqual(report.native_result_text_unmapped_field_indices, ())
        self.assertEqual(report.native_result_text_ambiguous_field_indices, (0,))
    def test_writer_rtl_date_property_does_not_prove_native_runtime_gate(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain'>1405/09/30</field>"
            "</fields></word-document>"
        )
        names = ("LetterRegistrationDate", "RtlDate")
        document = FakeDocument({name: "old" for name in names})
        report = apply_exact_word_config_fields(
            document, parsed,
            catalog(names, text_field_names=("LetterRegistrationDate",)),
        )
        self.assertFalse(report.native_transform_gate_enabled)
        self.assertEqual(report.native_transform_gate_source, "native_runtime_gate_not_proven")
        self.assertEqual(document.properties.values["LetterRegistrationDate"], "1405/09/30")


    def test_docinfo_rtl_date_field_without_custom_property_does_not_enable_transform(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain'>1405/09/30</field>"
            "</fields></word-document>"
        )
        document = FakeDocument({"LetterRegistrationDate": "old"})
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(
                ("LetterRegistrationDate",),
                text_field_names=("LetterRegistrationDate", "RtlDate"),
            ),
        )
        self.assertFalse(report.native_transform_gate_enabled)
        self.assertEqual(
            report.native_transform_gate_source,
            "native_runtime_gate_not_proven",
        )
        self.assertEqual(
            document.properties.values["LetterRegistrationDate"],
            "1405/09/30",
        )

    def test_keeps_special_values_unchanged_when_rtl_date_is_not_observed(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain'>1405/09/30</field>"
            "</fields></word-document>"
        )
        names = ("LetterRegistrationDate",)
        document = FakeDocument({"LetterRegistrationDate": "old"})
        report = apply_exact_word_config_fields(
            document, parsed, catalog(names)
        )
        self.assertFalse(report.native_transform_gate_enabled)
        self.assertEqual(
            document.properties.values["LetterRegistrationDate"], "1405/09/30"
        )

    def test_rejects_casefold_collisions(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain'>1405/09/30</field>"
            "</fields></word-document>"
        )
        document = FakeDocument({
            "LetterRegistrationDate": "old",
            "letterregistrationdate": "other",
        })
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(
                ("LetterRegistrationDate", "letterregistrationdate"),
                text_field_names=("LetterRegistrationDate",),
            ),
        )
        self.assertEqual(report.updated_field_ids, ())
        self.assertEqual(document.properties.values["LetterRegistrationDate"], "old")
        self.assertEqual(document.fields.refresh_count, 0)

    def test_requires_existing_docinfo_custom_field(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='LetterRegistrationDate' mimetype='text/plain'>1405/09/30</field>"
            "</fields></word-document>"
        )
        document = FakeDocument({"LetterRegistrationDate": "old"})
        report = apply_exact_word_config_fields(
            document, parsed, catalog(("LetterRegistrationDate",), text_field_names=())
        )
        self.assertEqual(report.updated_field_ids, ())
        self.assertEqual(document.properties.values["LetterRegistrationDate"], "old")

    def test_refresh_failure_rolls_back_custom_properties(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='letterId' mimetype='text/plain'>new-id</field>"
            "</fields></word-document>"
        )
        document = FakeDocument({"letterId": "old"}, refresh_fail=True)
        with self.assertRaisesRegex(
            Exception, "custom_property_refresh_failed_and_rollback_incomplete"
        ):
            apply_exact_word_config_fields(
                document, parsed, catalog(("letterId",))
            )
        self.assertEqual(document.properties.values["letterId"], "old")
        self.assertEqual(document.fields.refresh_count, 2)


    def test_updates_exact_native_result_text_property_without_replacing_anchor(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Receivers' mimetype='text/plain'>نام گیرنده</field>"
            "</fields></word-document>"
        )
        anchor = FakeTextRange("old")
        writer_field = FakeNativeTextField("Receivers", anchor)
        writer_info = WriterTextFieldInfo(
            implementation_name="SwXTextField",
            property_names=("Name", "CurrentPresentation"),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name="Receivers",
            enumeration_index=0,
            anchor_present=True,
            anchor_text_length_chars=3,
        )
        document = FakeResultTextDocument(
            {"Receivers": "property-must-not-change"},
            (writer_field,),
        )
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(("Receivers",), text_field_details=(writer_info,)),
        )

        self.assertEqual(anchor.getString(), "old")
        self.assertEqual(report.updated_result_text_field_ids, ("Receivers",))
        self.assertEqual(report.updated_result_text_field_indices, (0,))
        self.assertEqual(report.updated_field_ids, ())
        self.assertIsNone(report.native_result_text_update_error)
        self.assertEqual(
            document.properties.values["Receivers"],
            "نام گیرنده",
        )

    def test_skips_result_text_when_anchor_no_longer_matches_catalog_snapshot(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Receivers' mimetype='text/plain'>نام گیرنده</field>"
            "</fields></word-document>"
        )
        anchor = FakeTextRange("changed-anchor")
        writer_field = FakeNativeTextField("Receivers", anchor)
        writer_info = WriterTextFieldInfo(
            implementation_name="SwXTextField",
            property_names=("Name", "CurrentPresentation"),
            supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
            custom_property_name="Receivers",
            enumeration_index=0,
            anchor_present=True,
            anchor_text_length_chars=3,
        )
        document = FakeResultTextDocument(
            {"Receivers": "property-must-not-change"},
            (writer_field,),
        )
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(("Receivers",), text_field_details=(writer_info,)),
        )

        self.assertEqual(anchor.getString(), "changed-anchor")
        self.assertEqual(report.updated_result_text_field_ids, ())
        self.assertEqual(report.updated_result_text_field_indices, ())
        self.assertIsNone(report.native_result_text_update_error)


    def test_updates_overlapping_docinfo_anchors_without_replacing_ranges(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Receivers' mimetype='text/plain'>new recipient</field>"
            "<field id='ccReceivers' mimetype='text/plain'>new copy</field>"
            "</fields></word-document>"
        )
        text = FakeCompareText()
        receiver_anchor = FakePositionedRange("old", 0, 5, text)
        cc_anchor = FakePositionedRange("oldcc", 4, 9, text)
        writer_fields = (
            FakeNativeTextField("Receivers", receiver_anchor),
            FakeNativeTextField("ccReceivers", cc_anchor),
        )
        writer_info = (
            WriterTextFieldInfo(
                implementation_name="SwXTextField",
                property_names=("Name", "CurrentPresentation"),
                supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                custom_property_name="Receivers",
                enumeration_index=0,
                anchor_present=True,
                anchor_text_length_chars=3,
            ),
            WriterTextFieldInfo(
                implementation_name="SwXTextField",
                property_names=("Name", "CurrentPresentation"),
                supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                custom_property_name="ccReceivers",
                enumeration_index=1,
                anchor_present=True,
                anchor_text_length_chars=5,
            ),
        )
        document = FakeResultTextDocument(
            {"Receivers": "old-property", "ccReceivers": "old-copy-property"},
            writer_fields,
        )
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(("Receivers", "ccReceivers"), text_field_details=writer_info),
        )

        self.assertEqual(receiver_anchor.getString(), "old")
        self.assertEqual(cc_anchor.getString(), "oldcc")
        self.assertEqual(report.updated_result_text_field_ids, ("Receivers", "ccReceivers"))
        self.assertEqual(document.properties.values["Receivers"], "new recipient")
        self.assertEqual(document.properties.values["ccReceivers"], "new copy")
        self.assertEqual(report.native_result_text_unsafe_range_field_indices, ())
        self.assertIsNone(report.native_result_text_update_error)


    def test_updates_multiple_docinfo_fields_and_preserves_anchors(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Receivers' mimetype='text/plain'>new recipient</field>"
            "<field id='ccReceivers' mimetype='text/plain'>new copy</field>"
            "</fields></word-document>"
        )
        text = FakeCompareText()
        # WordConfig enumeration order is intentionally opposite to the
        # document range order; both directions must be recognized as disjoint.
        receiver_anchor = FakePositionedRange("old", 4, 9, text)
        cc_anchor = FakePositionedRange("oldcc", 0, 3, text)
        writer_fields = (
            FakeNativeTextField("Receivers", receiver_anchor),
            FakeNativeTextField("ccReceivers", cc_anchor),
        )
        writer_info = (
            WriterTextFieldInfo(
                implementation_name="SwXTextField",
                property_names=("Name", "CurrentPresentation"),
                supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                custom_property_name="Receivers",
                enumeration_index=0,
                anchor_present=True,
                anchor_text_length_chars=3,
            ),
            WriterTextFieldInfo(
                implementation_name="SwXTextField",
                property_names=("Name", "CurrentPresentation"),
                supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                custom_property_name="ccReceivers",
                enumeration_index=1,
                anchor_present=True,
                anchor_text_length_chars=5,
            ),
        )
        document = FakeResultTextDocument(
            {"Receivers": "old-property", "ccReceivers": "old-copy-property"},
            writer_fields,
        )
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(("Receivers", "ccReceivers"), text_field_details=writer_info),
        )

        self.assertEqual(receiver_anchor.getString(), "old")
        self.assertEqual(cc_anchor.getString(), "oldcc")
        self.assertEqual(document.properties.values["Receivers"], "new recipient")
        self.assertEqual(document.properties.values["ccReceivers"], "new copy")
        self.assertEqual(
            report.updated_result_text_field_ids,
            ("Receivers", "ccReceivers"),
        )
        self.assertEqual(report.native_result_text_unsafe_range_field_indices, ())


    def test_updates_identical_empty_docinfo_anchors_without_replacing_them(self):
        parsed = config(
            "<word-document><fields>"
            "<field id='Receivers' mimetype='text/plain'>recipient</field>"
            "<field id='ccReceivers' mimetype='text/plain'>copy</field>"
            "</fields></word-document>"
        )
        text = FakeCompareText()
        receiver_anchor = FakePositionedRange("", 4, 4, text)
        cc_anchor = FakePositionedRange("", 4, 4, text)
        writer_fields = (
            FakeNativeTextField("Receivers", receiver_anchor),
            FakeNativeTextField("ccReceivers", cc_anchor),
        )
        writer_info = (
            WriterTextFieldInfo(
                implementation_name="SwXTextField",
                property_names=("Name", "CurrentPresentation"),
                supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                custom_property_name="Receivers",
                enumeration_index=0,
                anchor_present=True,
                anchor_text_length_chars=0,
            ),
            WriterTextFieldInfo(
                implementation_name="SwXTextField",
                property_names=("Name", "CurrentPresentation"),
                supported_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                custom_property_name="ccReceivers",
                enumeration_index=1,
                anchor_present=True,
                anchor_text_length_chars=0,
            ),
        )
        document = FakeResultTextDocument(
            {"Receivers": "old-property", "ccReceivers": "old-copy-property"},
            writer_fields,
        )
        report = apply_exact_word_config_fields(
            document,
            parsed,
            catalog(("Receivers", "ccReceivers"), text_field_details=writer_info),
        )

        self.assertEqual(receiver_anchor.getString(), "")
        self.assertEqual(cc_anchor.getString(), "")
        self.assertEqual(report.updated_result_text_field_ids, ("Receivers", "ccReceivers"))
        self.assertEqual(document.properties.values["Receivers"], "recipient")
        self.assertEqual(document.properties.values["ccReceivers"], "copy")
        self.assertEqual(report.native_result_text_unsafe_range_field_indices, ())


if __name__ == "__main__":
    unittest.main()
