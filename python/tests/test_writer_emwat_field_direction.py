import unittest

from emwat_linux.writer_direction_audit import (
    WriterParagraphDirection,
    WriterTextDirectionAudit,
    WriterTextRunDirection,
)
from emwat_linux.writer_emwat_field_direction import summarize_emwat_field_directions


class WriterEmwatFieldDirectionTests(unittest.TestCase):
    def test_projects_field_run_with_parent_paragraph_metadata(self):
        audit = WriterTextDirectionAudit(
            paragraphs=(
                WriterParagraphDirection(
                    location="body/item[4]",
                    properties=(("WritingMode", "RL_TB"), ("ParaAdjust", "RIGHT")),
                    runs=(
                        WriterTextRunDirection(
                            index=0, portion_type="Text", field_services=(),
                            field_name=None, properties=(("CharLocale", "Language=fa"),)
                        ),
                        WriterTextRunDirection(
                            index=1, portion_type="TextField",
                            field_services=("com.sun.star.text.TextField.DocInfo.Custom",),
                            field_name="Receivers",
                            properties=(("CharLocaleComplex", "Language=fa"),)
                        ),
                    ),
                ),
            ),
            tables_inspected=0,
            frames_inspected=0,
        )
        rows = summarize_emwat_field_directions(audit)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].field_name, "Receivers")
        self.assertEqual(rows[0].location, "body/item[4]")
        self.assertIn(("WritingMode", "RL_TB"), rows[0].paragraph_properties)
        self.assertIn(("CharLocaleComplex", "Language=fa"), rows[0].run_properties)
        self.assertEqual(
            rows[0].field_services,
            ("com.sun.star.text.TextField.DocInfo.Custom",),
        )
        self.assertNotIn("paragraph text", repr(rows))

    def test_preserves_multiple_recipient_and_registration_field_rows(self):
        names = ("Receivers", "ccReceivers", "LetterRegistrationNo")
        paragraphs = tuple(
            WriterParagraphDirection(
                location=f"body/item[{index}]", properties=(), runs=(
                    WriterTextRunDirection(
                        index=0, portion_type="TextField", field_services=(),
                        field_name=name, properties=()
                    ),
                )
            )
            for index, name in enumerate(names)
        )
        audit = WriterTextDirectionAudit(
            paragraphs=paragraphs, tables_inspected=0, frames_inspected=0
        )
        self.assertEqual(
            tuple(row.field_name for row in summarize_emwat_field_directions(audit)),
            names,
        )

    def test_ignores_non_emwat_and_unidentified_runs(self):
        audit = WriterTextDirectionAudit(
            paragraphs=(
                WriterParagraphDirection(
                    location="body/item[0]", properties=(), runs=(
                        WriterTextRunDirection(
                            index=0, portion_type="TextField", field_services=(),
                            field_name=None, properties=()
                        ),
                    )
                ),
            ),
            tables_inspected=0,
            frames_inspected=0,
        )
        self.assertEqual(summarize_emwat_field_directions(audit), ())


if __name__ == "__main__":
    unittest.main()
