import unittest
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from emwat_linux.docx_ooxml_inspector import inspect_docx_ooxml


def make_docx(document_xml, custom_xml=None):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", document_xml)
        if custom_xml is not None:
            archive.writestr("docProps/custom.xml", custom_xml)
    return stream.getvalue()


class DocxOoxmlInspectorTests(unittest.TestCase):
    def test_extracts_complex_and_simple_field_codes_without_result_text(self):
        docx = make_docx(
            """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
            <w:body>
              <w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>
              <w:r><w:instrText> DOCPROPERTY  LetterRegistrationNo </w:instrText></w:r>
              <w:r><w:fldChar w:fldCharType="separate"/></w:r>
              <w:r><w:t>PRIVATE-RESULT</w:t></w:r>
              <w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
              <w:p><w:fldSimple w:instr=" DOCPROPERTY &quot;LetterRegistrationDate&quot; \\* MERGEFORMAT ">
                <w:r><w:t>SECRET-DATE</w:t></w:r></w:fldSimple></w:p>
            </w:body></w:document>"""
        )
        report = inspect_docx_ooxml(docx)
        self.assertEqual(
            [(item.field_kind, item.identifier) for item in report.field_codes],
            [("DOCPROPERTY", "LetterRegistrationNo"),
             ("DOCPROPERTY", "LetterRegistrationDate")],
        )
        self.assertNotIn("PRIVATE-RESULT", repr(report))
        self.assertNotIn("SECRET-DATE", repr(report))

    def test_extracts_bookmarks_sdt_tags_and_custom_property_names_only(self):
        docx = make_docx(
            """<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
            <w:body><w:bookmarkStart w:id="1" w:name="LetterSubject"/>
            <w:sdt><w:sdtPr><w:tag w:val="EMWAT.Subject"/>
            <w:alias w:val="Subject Control"/></w:sdtPr></w:sdt></w:body></w:document>""",
            """<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-properties"
            xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">
            <property name="LetterRegistrationNo" pid="2"><vt:lpwstr>SECRET-VALUE</vt:lpwstr></property>
            </Properties>""",
        )
        report = inspect_docx_ooxml(docx)
        self.assertEqual(report.bookmarks, ("LetterSubject",))
        self.assertEqual(report.content_control_tags, ("EMWAT.Subject",))
        self.assertEqual(report.content_control_aliases, ("Subject Control",))
        self.assertEqual(report.custom_property_names, ("LetterRegistrationNo",))
        self.assertNotIn("SECRET-VALUE", repr(report))

    def test_rejects_non_zip_and_oversized_input(self):
        with self.assertRaisesRegex(ValueError, "invalid_docx_zip"):
            inspect_docx_ooxml(b"not a zip")
        with self.assertRaisesRegex(ValueError, "docx_archive_too_large"):
            inspect_docx_ooxml(b"x" * (64 * 1024 * 1024 + 1))

    def test_rejects_wrong_source_type(self):
        with self.assertRaisesRegex(TypeError, "docx_source_must_be"):
            inspect_docx_ooxml(object())


if __name__ == "__main__":
    unittest.main()
