import unittest

from emwat_linux.writer_direction_audit import inspect_writer_text_direction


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


class FakeText:
    def createEnumeration(self):
        return FakeEnumeration([FakeParagraph()])


class FakeDocument:
    def getText(self):
        return FakeText()

    def getTextFrames(self):
        raise RuntimeError("no frames")


class WriterDirectionAuditTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
