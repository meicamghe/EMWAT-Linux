import unittest

from emwat_linux.writer_inspector import (
    inspect_writer_document,
    inspect_writer_protection,
    protection_allows_automatic_writes,
    _safe_enum_name,
    _same_uno_text_identity,
)


class FakeContainer:
    def __init__(self, names):
        self.names = names

    def getElementNames(self):
        return tuple(self.names) if isinstance(self.names, dict) else self.names

    def getByName(self, name):
        if isinstance(self.names, dict):
            return self.names[name]
        return FakeGraphic()


class FakeAnchor:
    def __init__(self, text, offset=0):
        self.text = text
        self.offset = offset

    def getString(self):
        return self.text

    def getStart(self):
        return self


class FakeFrameAnchor(FakeAnchor):
    def __init__(self, text, offset, frame_text):
        super().__init__(text, offset)
        self.frame_text = frame_text

    def getText(self):
        return self.frame_text


class FakeSize:
    Width = 2540
    Height = 1270


class FakeGraphic:
    def getPropertySetInfo(self):
        return type("PropertyInfo", (), {
            "getProperties": lambda _self: [
                type("Property", (), {"Name": "AnchorType"})(),
                type("Property", (), {"Name": "GraphicURL"})(),
                type("Property", (), {"Name": "Graphic"})(),
                type("Property", (), {"Name": "Size"})(),
                type("Property", (), {"Name": "Visible"})(),
            ]
        })()

    def getPropertyValue(self, name):
        values = {
            "AnchorType": "AT_PARAGRAPH",
            "GraphicURL": "vnd.sun.star.GraphicObject:secret-image-id",
            "Graphic": object(),
            "Size": FakeSize(),
            "Visible": True,
        }
        if name not in values:
            raise AssertionError("unexpected graphic property read")
        return values[name]

    def getAnchor(self):
        return FakeAnchor("signature", 30)


class FakeEnumeration:
    def __init__(self, values):
        self.values = iter(values)

    def hasMoreElements(self):
        if not hasattr(self, "_next"):
            self._next = next(self.values, None)
        return self._next is not None

    def nextElement(self):
        value = self._next
        del self._next
        return value


class FakeFields:
    def createEnumeration(self):
        return FakeEnumeration([FakeField(), FakeCustomPropertyField()])


class FakeField:
    def getImplementationName(self):
        return "com.sun.star.text.TextField.DateTime"

    def getAnchor(self):
        return FakeAnchor("date", 10)

    def getSupportedServiceNames(self):
        return ("com.sun.star.text.TextField.DateTime",)

    def getPresentation(self, _show_command):
        raise AssertionError("field values must not be read by the inspector")

    def getPropertySetInfo(self):
        return type(
            "PropertyInfo",
            (),
            {
                "getProperties": lambda _self: [
                    type("Property", (), {"Name": "IsDate"})(),
                    type("Property", (), {"Name": "IsFixed"})(),
                ]
            },
        )()


class FakeCustomPropertyField:
    def getImplementationName(self):
        return "com.sun.star.comp.Writer.SwXTextField"

    def getAnchor(self):
        return FakeAnchor("letter-number", 20)

    def getSupportedServiceNames(self):
        return ("com.sun.star.text.TextField.DocInfo.Custom",)

    def getPropertyValue(self, name):
        if name != "Name":
            raise AssertionError("only custom field names may be read")
        return "EMWATIntegrationMarker"

    def getPresentation(self, _show_command):
        raise AssertionError("field values must not be read by the inspector")

    def getPropertySetInfo(self):
        return type(
            "PropertyInfo",
            (),
            {
                "getProperties": lambda _self: [
                    type("Property", (), {"Name": "Name"})(),
                    type("Property", (), {"Name": "CurrentPresentation"})(),
                ]
            },
        )()


class FakeUserDefinedProperties:
    def getPropertySetInfo(self):
        return type("PropertyInfo", (), {
            "getProperties": lambda _self: [
                type("Property", (), {"Name": "EMWATSubject"})(),
                type("Property", (), {"Name": "EMWATLetterNumber"})(),
            ]
        })()

    def getPropertyValue(self, _name):
        raise AssertionError("custom property values must not be read")


class FakeDocumentProperties:
    def getUserDefinedProperties(self):
        return FakeUserDefinedProperties()


class FakeFrameGraphic(FakeGraphic):
    def __init__(self, frame_text):
        self.frame_text = frame_text

    def getAnchor(self):
        return FakeFrameAnchor("signature", 30, self.frame_text)

    def getPropertySetInfo(self):
        return type("PropertyInfo", (), {
            "getProperties": lambda _self: [
                type("Property", (), {"Name": "Name"})(),
                type("Property", (), {"Name": "AnchorType"})(),
                type("Property", (), {"Name": "GraphicURL"})(),
                type("Property", (), {"Name": "Graphic"})(),
                type("Property", (), {"Name": "Size"})(),
                type("Property", (), {"Name": "Visible"})(),
            ]
        })()

    def getPropertyValue(self, name):
        if name == "Name":
            return "FrameImage1"
        if name == "GraphicURL":
            return "vnd.sun.star.GraphicObject:private-frame-image-id"
        return super().getPropertyValue(name)


class FakeTextPortion:
    def __init__(self, portion_type, content):
        self.portion_type = portion_type
        self.content = content

    def getPropertyValue(self, name):
        if name == "TextPortionType":
            return self.portion_type
        if name in {"TextField", "TextGraphicObject"}:
            return self.content
        raise AssertionError("unexpected text portion property read")


class FakeFrameParagraph:
    def __init__(self, graphic):
        self.graphic = graphic

    def createEnumeration(self):
        return FakeEnumeration([
            FakeTextPortion("TextField", FakeCustomPropertyField()),
            FakeTextPortion("TextGraphicObject", self.graphic),
        ])


class FakeFrameText:
    def __init__(self):
        self.graphic = None

    def createTextCursor(self):
        return FakeDocumentTextCursor()

    def getString(self):
        return "signature placeholder"

    def createEnumeration(self):
        return FakeEnumeration([FakeFrameParagraph(self.graphic)])


class FakeFrame:
    def __init__(self):
        self.text = FakeFrameText()
        self.graphic = FakeFrameGraphic(self.text)
        self.text.graphic = self.graphic

    def getPropertySetInfo(self):
        return type("PropertyInfo", (), {
            "getProperties": lambda _self: [
                type("Property", (), {"Name": "AnchorType"})(),
                type("Property", (), {"Name": "Size"})(),
                type("Property", (), {"Name": "Visible"})(),
            ]
        })()

    def getPropertyValue(self, name):
        values = {
            "AnchorType": "AT_PARAGRAPH",
            "Size": FakeSize(),
            "Visible": True,
        }
        if name not in values:
            raise AssertionError("unexpected frame property read")
        return values[name]

    def getAnchor(self):
        return FakeAnchor("frame-anchor", 40)

    def getText(self):
        return self.text


class FakeFrameContainer(FakeContainer):
    def __init__(self, frame):
        super().__init__({"Frame1": frame})


class FakeDocumentTextCursor:
    def __init__(self):
        self.position = 0

    def gotoRange(self, anchor, _expand):
        self.position = anchor.offset

    def getString(self):
        return "x" * self.position


class FakeDocumentText:
    def createTextCursor(self):
        return FakeDocumentTextCursor()


class FakeDocument:
    def __init__(self):
        self.frame = FakeFrame()

    def getText(self):
        return FakeDocumentText()

    def getBookmarks(self):
        return FakeContainer(["LetterSubject", "LetterNumber"])

    def getNamedRanges(self):
        return FakeContainer(["NamedRangeA"])

    def getTextSections(self):
        return FakeContainer([])

    def getTextTables(self):
        return FakeContainer(["Table1"])

    def getTextFrames(self):
        return FakeFrameContainer(self.frame)

    def getGraphicObjects(self):
        return FakeContainer({"Image1": self.frame.graphic})

    def getDocumentIndexes(self):
        return FakeContainer([])

    def getTextFields(self):
        return FakeFields()

    def getDocumentProperties(self):
        return FakeDocumentProperties()


class FakeParagraphCursor:
    def collapseToStart(self):
        return None

    def getPropertyValue(self, name):
        return {
            "ParaAdjust": "BLOCK",
            "WritingMode": "RL_TB",
            "ParaLastLineAdjust": "START",
            "ParaExpandSingleWord": True,
        }[name]


class FakeParagraphText:
    def createTextCursorByRange(self, _anchor):
        return FakeParagraphCursor()


class FakeParagraphAnchor(FakeAnchor):
    def getText(self):
        return FakeParagraphText()


class FakePropertyValue:
    def __init__(self, name, value):
        self.Name = name
        self.Value = value


class FakeWriterSettings:
    def __init__(self, protect_form):
        self.protect_form = protect_form

    def getPropertyValue(self, name):
        if name != "ProtectForm":
            raise AssertionError("unexpected settings property")
        return self.protect_form


class ProtectedLegacyDoc(FakeDocument):
    def createInstance(self, service_name):
        if service_name != "com.sun.star.document.Settings":
            raise AssertionError("unexpected service")
        return FakeWriterSettings(True)

    def getPropertyValue(self, name):
        if name != "InteropGrabBag":
            raise AssertionError("unexpected document property")
        return (
            FakePropertyValue("FormPasswordHash", 987654321),
            FakePropertyValue("DocumentProtection", ()),
        )


class ProtectedDocx(FakeDocument):
    def createInstance(self, service_name):
        if service_name != "com.sun.star.document.Settings":
            raise AssertionError("unexpected service")
        return FakeWriterSettings(False)

    def getPropertyValue(self, name):
        if name != "InteropGrabBag":
            raise AssertionError("unexpected document property")
        return (
            FakePropertyValue(
                "DocumentProtection",
                (
                    FakePropertyValue("edit", "readOnly"),
                    FakePropertyValue("enforcement", "1"),
                    FakePropertyValue("hash", "private-hash"),
                    FakePropertyValue("salt", "private-salt"),
                ),
            ),
        )


class UnprotectedWriterDocument(FakeDocument):
    def createInstance(self, service_name):
        if service_name != "com.sun.star.document.Settings":
            raise AssertionError("unexpected service")
        return FakeWriterSettings(False)

    def getPropertyValue(self, name):
        if name != "InteropGrabBag":
            raise AssertionError("unexpected document property")
        return ()


class WriterInspectorTests(unittest.TestCase):
    def test_classifies_special_date_and_number_anchor_markers_without_exposing_text(self):
        markers = (
            ("LetterRegistrationDate", "letter_registration_date"),
            ("LetterRegistrationNo", "letter_registration_no"),
            ("ProduceDate", "produce_date"),
            ("letterId", "letter_id"),
            ("RtlDate", "rtl_date"),
        )

        class MarkerField(FakeField):
            def __init__(self, marker):
                self.marker = marker

            def getAnchor(self):
                return FakeAnchor(self.marker)

        class MarkerFields:
            def createEnumeration(self):
                return FakeEnumeration([MarkerField(marker) for marker, _kind in markers])

        class MarkerDocument(FakeDocument):
            def getTextFields(self):
                return MarkerFields()

        catalog = inspect_writer_document(MarkerDocument())
        self.assertEqual(
            tuple(field.anchor_marker_kind for field in catalog.text_fields),
            tuple(kind for _marker, kind in markers),
        )
        for marker, _kind in markers:
            self.assertNotIn(marker, repr(catalog.text_fields))

    def test_classifies_only_known_signature_anchor_markers(self):
        class MarkerGraphic(FakeGraphic):
            def getAnchor(self):
                return FakeAnchor("gamsign SignOfSignerEnd3")

        class MarkerContainer(FakeContainer):
            def getByName(self, _name):
                return MarkerGraphic()

        class MarkerDocument(FakeDocument):
            def getGraphicObjects(self):
                return MarkerContainer(["Image1"])

        catalog = inspect_writer_document(MarkerDocument())
        graphic = catalog.graphic_object_details[0]
        self.assertEqual(graphic.anchor_marker_kind, "signer_end_3")
        self.assertNotIn("gamsign", repr(graphic))
        self.assertNotIn("SignOfSignerEnd3", repr(graphic))

    def test_rejects_anchor_with_multiple_signature_field_markers(self):
        class MarkerGraphic(FakeGraphic):
            def getAnchor(self):
                return FakeAnchor("SignOfSenderStart SignOfSignerStart0")

        class MarkerContainer(FakeContainer):
            def getByName(self, _name):
                return MarkerGraphic()

        class MarkerDocument(FakeDocument):
            def getGraphicObjects(self):
                return MarkerContainer(["Image1"])

        catalog = inspect_writer_document(MarkerDocument())
        self.assertEqual(
            catalog.graphic_object_details[0].anchor_marker_kind,
            "multiple_signature_markers",
        )

    def test_preserves_sender_and_indexed_signer_anchor_kinds(self):
        class MarkerGraphic(FakeGraphic):
            def __init__(self, marker):
                self.marker = marker

            def getAnchor(self):
                return FakeAnchor(self.marker)

        class MarkerContainer(FakeContainer):
            def __init__(self, names, markers):
                super().__init__(names)
                self.markers = markers

            def getByName(self, name):
                return MarkerGraphic(self.markers[name])

        class MarkerDocument(FakeDocument):
            def getGraphicObjects(self):
                return MarkerContainer(
                    ("SenderImage", "SignerImage"),
                    {
                        "SenderImage": "SignOfSenderStart",
                        "SignerImage": "SignOfSignerStart0",
                    },
                )

        catalog = inspect_writer_document(MarkerDocument())
        kinds = {item.name: item.anchor_marker_kind for item in catalog.graphic_object_details}
        self.assertEqual(kinds["SenderImage"], "sender_start")
        self.assertEqual(kinds["SignerImage"], "signer_start_0")

    def test_reports_unavailable_writer_containers_instead_of_silently_omitting_them(self):
        class PartiallyUnavailableDocument(FakeDocument):
            def getBookmarks(self):
                raise RuntimeError("UNO container unavailable")

        catalog = inspect_writer_document(PartiallyUnavailableDocument())
        self.assertEqual(catalog.bookmarks, ())
        self.assertIn("getBookmarks_unavailable", catalog.inspection_warnings)
        self.assertEqual(len(catalog.inspection_warnings), 1)

    def test_detects_legacy_doc_form_protection_without_exposing_hash(self):
        report = inspect_writer_protection(ProtectedLegacyDoc())
        self.assertTrue(report.inspection_available)
        self.assertTrue(report.is_protected)
        self.assertEqual(report.mode, "forms")
        self.assertIn("writer_protect_form", report.sources)
        self.assertIn("legacy_doc_form_password_hash", report.sources)
        self.assertNotIn("987654321", repr(report))

    def test_detects_enforced_word_docx_read_only_protection_without_hash_or_salt(self):
        report = inspect_writer_protection(ProtectedDocx())
        self.assertTrue(report.inspection_available)
        self.assertTrue(report.is_protected)
        self.assertEqual(report.mode, "readOnly")
        self.assertIs(report.enforced, True)
        self.assertIn("word_document_protection", report.sources)
        self.assertNotIn("private-hash", repr(report))
        self.assertNotIn("private-salt", repr(report))

    def test_reports_unprotected_writer_document(self):
        report = inspect_writer_protection(UnprotectedWriterDocument())
        self.assertTrue(report.inspection_available)
        self.assertFalse(report.is_protected)
        self.assertEqual(report.sources, ())

    def test_unknown_protection_state_fails_closed_for_automatic_writes(self):
        report = inspect_writer_protection(object())
        self.assertFalse(report.inspection_available)
        self.assertFalse(report.is_protected)
        self.assertFalse(protection_allows_automatic_writes(report))

    def test_partial_protection_probe_failure_is_not_treated_as_unprotected(self):
        class PartialProtectionDocument(UnprotectedWriterDocument):
            def createInstance(self, _service_name):
                raise RuntimeError("settings service unavailable")

        report = inspect_writer_protection(PartialProtectionDocument())
        self.assertFalse(report.inspection_available)
        self.assertFalse(report.is_protected)
        self.assertFalse(protection_allows_automatic_writes(report))

    def test_only_confirmed_unprotected_state_allows_automatic_writes(self):
        report = inspect_writer_protection(UnprotectedWriterDocument())
        self.assertTrue(protection_allows_automatic_writes(report))
        protected = inspect_writer_protection(ProtectedLegacyDoc())
        self.assertFalse(protection_allows_automatic_writes(protected))

    def test_pyuno_enum_name_is_normalized_to_member_name(self):
        class Enum:
            value = "AS_CHARACTER"

        self.assertEqual(_safe_enum_name(Enum()), "AS_CHARACTER")

    def test_returns_sorted_structural_metadata_without_document_text(self):
        catalog = inspect_writer_document(FakeDocument())
        self.assertEqual(catalog.bookmarks, ("LetterNumber", "LetterSubject"))
        self.assertEqual(catalog.named_ranges, ("NamedRangeA",))
        self.assertEqual(catalog.text_tables, ("Table1",))
        self.assertEqual(catalog.graphic_objects, ("Image1",))
        self.assertEqual(len(catalog.graphic_object_details), 1)
        self.assertEqual(catalog.graphic_object_details[0].name, "Image1")
        self.assertEqual(
            catalog.graphic_object_details[0].property_names,
            ("AnchorType", "Graphic", "GraphicURL", "Name", "Size", "Visible"),
        )
        graphic = catalog.graphic_object_details[0]
        self.assertEqual(graphic.anchor_type, "AT_PARAGRAPH")
        self.assertEqual((graphic.width, graphic.height), (2540, 1270))
        self.assertTrue(graphic.visible)
        self.assertEqual(graphic.graphic_url_kind, "embedded")
        self.assertTrue(graphic.graphic_data_available)
        self.assertTrue(graphic.anchor_present)
        self.assertEqual(graphic.anchor_text_length_chars, len("signature"))
        self.assertEqual(graphic.anchor_start_offset, 30)
        self.assertIsNone(graphic.anchor_marker_kind)
        self.assertNotIn("secret-image-id", repr(graphic))
        self.assertEqual(len(catalog.text_frame_details), 1)
        frame = catalog.text_frame_details[0]
        self.assertEqual(frame.name, "Frame1")
        self.assertEqual(frame.anchor_type, "AT_PARAGRAPH")
        self.assertEqual((frame.width, frame.height), (2540, 1270))
        self.assertTrue(frame.visible)
        self.assertEqual(frame.anchor_text_length_chars, len("frame-anchor"))
        self.assertEqual(frame.anchor_start_offset, 40)
        self.assertEqual(frame.text_length_chars, len("signature placeholder"))
        self.assertEqual(len(frame.contained_text_fields), 1)
        frame_field = frame.contained_text_fields[0]
        self.assertEqual(
            frame_field.implementation_name,
            "com.sun.star.comp.Writer.SwXTextField",
        )
        self.assertEqual(
            frame_field.supported_services,
            ("com.sun.star.text.TextField.DocInfo.Custom",),
        )
        self.assertEqual(frame_field.custom_property_name, "EMWATIntegrationMarker")
        self.assertEqual(frame_field.relative_start_offset, 20)
        self.assertEqual(len(frame.contained_graphic_objects), 1)
        frame_graphic = frame.contained_graphic_objects[0]
        self.assertEqual(frame_graphic.name, "FrameImage1")
        self.assertEqual(frame_graphic.anchor_type, "AT_PARAGRAPH")
        self.assertEqual((frame_graphic.width, frame_graphic.height), (2540, 1270))
        self.assertTrue(frame_graphic.visible)
        self.assertEqual(frame_graphic.graphic_url_kind, "embedded")
        self.assertTrue(frame_graphic.graphic_data_available)
        self.assertEqual(frame_graphic.relative_start_offset, 30)
        self.assertNotIn("letter-number", repr(frame.contained_text_fields))
        self.assertNotIn("signature", repr(frame.contained_graphic_objects))
        self.assertNotIn("private-frame-image-id", repr(frame.contained_graphic_objects))
        self.assertEqual(len(catalog.text_fields), 2)
        self.assertEqual(
            catalog.text_fields[0].implementation_name,
            "com.sun.star.text.TextField.DateTime",
        )
        self.assertEqual(catalog.text_fields[0].property_names, ("IsDate", "IsFixed"))
        self.assertEqual(
            catalog.text_fields[0].supported_services,
            ("com.sun.star.text.TextField.DateTime",),
        )
        self.assertIsNone(catalog.text_fields[0].custom_property_name)
        self.assertEqual(
            catalog.text_fields[1].custom_property_name,
            "EMWATIntegrationMarker",
        )
        self.assertEqual(catalog.text_fields[1].enumeration_index, 1)
        self.assertTrue(catalog.text_fields[1].anchor_present)
        self.assertEqual(catalog.text_fields[1].anchor_text_length_chars, len("letter-number"))
        self.assertEqual(catalog.text_fields[1].anchor_start_offset, 20)
        self.assertEqual(
            catalog.custom_document_properties,
            ("EMWATLetterNumber", "EMWATSubject"),
        )
        self.assertEqual(
            catalog.custom_document_properties_in_info_order,
            ("EMWATSubject", "EMWATLetterNumber"),
        )


    def test_text_frame_identity_uses_text_story_not_proxy_equality(self):
        class TextRange:
            def __init__(self, story, position):
                self.story = story
                self.position = position

        class TextStory:
            def __init__(self, story):
                self.story = story

            def getStart(self):
                return TextRange(self.story, 0)

            def getEnd(self):
                return TextRange(self.story, 12)

            def compareRegionStarts(self, left, right):
                if left.story != self.story or right.story != self.story:
                    return -1
                return (left.position > right.position) - (left.position < right.position)

            def compareRegionEnds(self, left, right):
                if left.story != self.story or right.story != self.story:
                    return -1
                return (left.position > right.position) - (left.position < right.position)

        first_proxy = TextStory("frame-a")
        same_frame_proxy = TextStory("frame-a")
        other_frame_proxy = TextStory("frame-b")

        self.assertIsNot(first_proxy, same_frame_proxy)
        self.assertTrue(_same_uno_text_identity(first_proxy, same_frame_proxy))
        self.assertFalse(_same_uno_text_identity(first_proxy, other_frame_proxy))

    def test_captures_paragraph_alignment_and_direction_without_text(self):
        class LayoutField(FakeField):
            def getAnchor(self):
                return FakeParagraphAnchor("recipient-private-text")

        class LayoutFields:
            def createEnumeration(self):
                return FakeEnumeration([LayoutField()])

        class LayoutDocument(FakeDocument):
            def getTextFields(self):
                return LayoutFields()

        catalog = inspect_writer_document(LayoutDocument())
        field = catalog.text_fields[0]
        self.assertEqual(field.paragraph_adjustment, "BLOCK")
        self.assertEqual(field.paragraph_writing_mode, "RL_TB")
        self.assertEqual(field.paragraph_last_line_adjustment, "START")
        self.assertTrue(field.paragraph_expand_single_word)
        self.assertNotIn("recipient-private-text", repr(field))


if __name__ == "__main__":
    unittest.main()
