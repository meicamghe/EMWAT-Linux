import unittest

from emwat_linux.writer_direction_audit import _safe_value, inspect_writer_text_direction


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


class FakePropertyInfo:
    def __init__(self, names):
        self.names = names

    def getProperties(self):
        return [type("Property", (), {"Name": name})() for name in self.names]


class FakeCustomTextField:
    def getSupportedServiceNames(self):
        return ("com.sun.star.text.TextField.DocInfo.Custom",)

    def getPropertySetInfo(self):
        return FakePropertyInfo(("Name", "CurrentPresentation"))

    def getPropertyValue(self, name):
        if name == "Name":
            return "Receivers"
        raise AssertionError("field result/presentation must never be read")


class FakePortion:
    def __init__(self, portion_type, locale):
        self.values = {
            "TextPortionType": portion_type,
            "CharLocale": type("Locale", (), {
                "Language": locale, "Country": "IR", "Variant": ""
            })(),
        }
        if portion_type == "TextField":
            self.values["TextField"] = FakeCustomTextField()

    def getPropertySetInfo(self):
        return FakePropertyInfo(tuple(self.values))

    def getPropertyValue(self, name):
        if name == "String":
            raise AssertionError("paragraph/run text must never be read")
        return self.values[name]


class FakeParagraph:
    def __init__(self):
        self.values = {
            "ParaStyleName": "Body Text",
            "ParaAdjust": "RIGHT",
            "WritingMode": "RL_TB",
        }

    def getSupportedServiceNames(self):
        return ("com.sun.star.text.Paragraph",)

    def getPropertySetInfo(self):
        return FakePropertyInfo(tuple(self.values))

    def getPropertyValue(self, name):
        if name == "String":
            raise AssertionError("paragraph text must never be read")
        return self.values[name]

    def createEnumeration(self):
        return FakeEnumeration([FakePortion("Text", "fa"), FakePortion("TextField", "en")])


class FakeParagraphWithCustomStyle(FakeParagraph):
    def __init__(self):
        super().__init__()
        self.values["ParaStyleName"] = "Customer-ACME-Confidential-Template"


class FakeText:
    def __init__(self, paragraphs=None):
        self.paragraphs = paragraphs if paragraphs is not None else [FakeParagraph()]

    def createEnumeration(self):
        return FakeEnumeration(self.paragraphs)


class FakeDocument:
    def getText(self):
        return FakeText()

    def getTextFrames(self):
        raise RuntimeError("no frames")


class FakeDocumentWithCustomStyle(FakeDocument):
    def getText(self):
        return FakeText([FakeParagraphWithCustomStyle()])


class FakePageStyle:
    def __init__(self):
        self.values = {
            "WritingMode": "RL_TB",
            "HeaderIsOn": True,
            "FooterIsOn": False,
            "HeaderIsShared": True,
            "HeaderText": FakeText([FakeParagraph()]),
            "FooterText": FakeText([]),
        }

    def getPropertySetInfo(self):
        return FakePropertyInfo(tuple(self.values))

    def getPropertyValue(self, name):
        if name == "FooterText":
            raise AssertionError("disabled footer must not be traversed")
        return self.values[name]


class FakePageStyles:
    def getElementNames(self):
        return ("Sensitive template page-style name",)

    def getByName(self, _name):
        return FakePageStyle()


class FakeStyleFamilies:
    def getByName(self, name):
        if name != "PageStyles":
            raise AssertionError("only page styles may be inspected")
        return FakePageStyles()


class FakeDocumentWithPageStyle(FakeDocument):
    def getStyleFamilies(self):
        return FakeStyleFamilies()


class FakeTableCell:
    def getText(self):
        return FakeText([FakeParagraph()])


class FakeTable:
    def getSupportedServiceNames(self):
        return ("com.sun.star.text.TextTable",)

    def getCellNames(self):
        return ("A1-private-cell-name",)

    def getCellByName(self, _name):
        return FakeTableCell()


class FakeFrame:
    def getText(self):
        return FakeText([FakeParagraph()])


class FakeFrames:
    def getElementNames(self):
        return ("Private frame name",)

    def getByName(self, _name):
        return FakeFrame()


class FakeDocumentWithTableAndFrame(FakeDocument):
    def getText(self):
        return FakeText([FakeTable()])

    def getTextFrames(self):
        return FakeFrames()


class PrivateAsciiObject:
    def __str__(self):
        return "customer-specific ASCII payload"


class UnoEnumObject:
    def __str__(self):
        return "com.sun.star.text.WritingMode2.RL_TB"


class PrivateLocaleComponent:
    def __str__(self):
        return "private locale payload"


class LocaleWithPrivateComponent:
    Language = PrivateLocaleComponent()
    Country = "IR"
    Variant = ""


class WriterDirectionAuditTests(unittest.TestCase):
    def test_unknown_ascii_object_repr_is_not_exposed(self):
        self.assertEqual(_safe_value(PrivateAsciiObject()), "PrivateAsciiObject")

    def test_non_scalar_locale_component_is_not_stringified(self):
        self.assertEqual(
            _safe_value(LocaleWithPrivateComponent()),
            "Country=IR",
        )

    def test_known_uno_enum_symbol_is_preserved(self):
        self.assertEqual(
            _safe_value(UnoEnumObject()),
            "com.sun.star.text.WritingMode2.RL_TB",
        )

    def test_custom_paragraph_style_name_is_redacted(self):
        report = inspect_writer_text_direction(FakeDocumentWithCustomStyle())
        properties = dict(report.paragraphs[0].properties)
        self.assertEqual(properties["ParaStyleName"], "custom")
        self.assertNotIn("Customer-ACME-Confidential-Template", repr(report))

    def test_reports_rtl_paragraph_and_mixed_locale_runs_without_text(self):
        report = inspect_writer_text_direction(FakeDocument())
        self.assertEqual(len(report.paragraphs), 1)
        paragraph = report.paragraphs[0]
        self.assertEqual(paragraph.location, "body/item[0]")
        self.assertIn(("ParaAdjust", "RIGHT"), paragraph.properties)
        self.assertIn(("WritingMode", "RL_TB"), paragraph.properties)
        self.assertEqual(len(paragraph.runs), 2)
        self.assertEqual(paragraph.runs[0].portion_type, "Text")
        self.assertIn(("CharLocale", "Language=fa;Country=IR"), paragraph.runs[0].properties)
        self.assertEqual(paragraph.runs[1].portion_type, "TextField")
        self.assertEqual(
            paragraph.runs[1].field_services,
            ("com.sun.star.text.TextField.DocInfo.Custom",),
        )
        self.assertEqual(paragraph.runs[1].field_name, "Receivers")
        self.assertIn(("CharLocale", "Language=en;Country=IR"), paragraph.runs[1].properties)
        self.assertEqual(report.tables_inspected, 0)
        self.assertEqual(report.frames_inspected, 0)

    def test_traverses_table_cells_and_text_frames_without_exposing_names_or_text(self):
        report = inspect_writer_text_direction(FakeDocumentWithTableAndFrame())
        self.assertEqual(report.tables_inspected, 1)
        self.assertEqual(report.frames_inspected, 1)
        locations = {paragraph.location for paragraph in report.paragraphs}
        self.assertIn("body/item[0]/cell[0]/item[0]", locations)
        self.assertIn("frame[0]/item[0]", locations)
        for paragraph in report.paragraphs:
            self.assertIn(("ParaAdjust", "RIGHT"), paragraph.properties)
            self.assertIn(("WritingMode", "RL_TB"), paragraph.properties)
        rendered = repr(report)
        self.assertNotIn("A1-private-cell-name", rendered)
        self.assertNotIn("Private frame name", rendered)
        self.assertNotIn("paragraph text", rendered)

    def test_inspects_enabled_page_header_without_emitting_style_names_or_text(self):
        report = inspect_writer_text_direction(FakeDocumentWithPageStyle())
        self.assertEqual(report.page_styles_inspected, 1)
        self.assertEqual(report.header_footer_regions_inspected, 1)
        self.assertEqual(len(report.page_style_properties), 1)
        style_index, style_properties = report.page_style_properties[0]
        self.assertEqual(style_index, 0)
        self.assertIn(("WritingMode", "RL_TB"), style_properties)
        self.assertIn(("HeaderIsOn", "True"), style_properties)
        header_paragraphs = [
            paragraph for paragraph in report.paragraphs
            if paragraph.location.startswith("page-style[0]/header/")
        ]
        self.assertEqual(len(header_paragraphs), 1)
        self.assertIn(("WritingMode", "RL_TB"), header_paragraphs[0].properties)
        self.assertNotIn("Sensitive template page-style name", repr(report))


    def test_traverses_nested_table_inside_frame_with_anonymous_locations(self):
        class NestedTableCell:
            def getText(self):
                return FakeText([FakeParagraph()])

        class NestedTable(FakeTable):
            def getCellNames(self):
                return ("Nested-private-cell",)

            def getCellByName(self, _name):
                return NestedTableCell()

        class FrameWithNestedTable(FakeFrame):
            def getText(self):
                return FakeText([NestedTable()])

        class FramesWithNestedTable(FakeFrames):
            def getByName(self, _name):
                return FrameWithNestedTable()

        class DocumentWithNestedTable(FakeDocument):
            def getText(self):
                return FakeText([])

            def getTextFrames(self):
                return FramesWithNestedTable()

        report = inspect_writer_text_direction(DocumentWithNestedTable())
        self.assertEqual(report.frames_inspected, 1)
        self.assertEqual(report.tables_inspected, 1)
        self.assertEqual(len(report.paragraphs), 1)
        self.assertEqual(
            report.paragraphs[0].location,
            "frame[0]/item[0]/cell[0]/item[0]",
        )
        self.assertNotIn("Nested-private-cell", repr(report))

    def test_traverses_enabled_left_right_header_and_footer_regions(self):
        class VariantPageStyle:
            def __init__(self):
                self.values = {
                    "WritingMode": "RL_TB",
                    "HeaderIsOn": True,
                    "FooterIsOn": True,
                    "HeaderIsShared": False,
                    "FooterIsShared": False,
                    "HeaderText": FakeText([FakeParagraph()]),
                    "HeaderTextLeft": FakeText([FakeParagraph()]),
                    "HeaderTextRight": FakeText([FakeParagraph()]),
                    "FooterText": FakeText([FakeParagraph()]),
                    "FooterTextLeft": FakeText([FakeParagraph()]),
                    "FooterTextRight": FakeText([FakeParagraph()]),
                }

            def getPropertySetInfo(self):
                return FakePropertyInfo(tuple(self.values))

            def getPropertyValue(self, name):
                return self.values[name]

        class VariantPageStyles:
            def getElementNames(self):
                return ("private-style-one",)

            def getByName(self, _name):
                return VariantPageStyle()

        class VariantStyleFamilies:
            def getByName(self, name):
                if name != "PageStyles":
                    raise AssertionError("only page styles may be inspected")
                return VariantPageStyles()

        class VariantDocument(FakeDocument):
            def getStyleFamilies(self):
                return VariantStyleFamilies()

        report = inspect_writer_text_direction(VariantDocument())
        self.assertEqual(report.page_styles_inspected, 1)
        self.assertEqual(report.header_footer_regions_inspected, 6)
        locations = {paragraph.location for paragraph in report.paragraphs}
        self.assertEqual(
            locations,
            {
                "body/item[0]",
                "page-style[0]/header/item[0]",
                "page-style[0]/header-left/item[0]",
                "page-style[0]/header-right/item[0]",
                "page-style[0]/footer/item[0]",
                "page-style[0]/footer-left/item[0]",
                "page-style[0]/footer-right/item[0]",
            },
        )
        self.assertNotIn("private-style-one", repr(report))

if __name__ == "__main__":
    unittest.main()
