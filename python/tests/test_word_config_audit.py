import base64
import unittest

from emwat_linux.word_config import parse_word_config
from emwat_linux.word_config_audit import audit_word_config_schema


def config(xml):
    encoded = base64.b64encode(xml.encode("utf-8")).decode("ascii")
    return parse_word_config(encoded)


class WordConfigSchemaAuditTests(unittest.TestCase):
    def test_reports_ordered_field_metadata_without_values(self):
        parsed = config(
            '<word-document><fields>'
            '<field id="Subject" encryption="urlencoded">SECRET</field>'
            '<field id="SignStart†SignEnd" encryption="base64" '
            'mimetype="image/*" paramId="signData" separator="&amp;" '
            'concater="\\n">PAYLOAD</field>'
            '<field id="Plain">PRIVATE</field>'
            '</fields></word-document>'
        )
        audit = audit_word_config_schema(parsed)
        self.assertEqual(audit.field_count, 3)
        self.assertEqual([row.index for row in audit.rows], [0, 1, 2])
        self.assertEqual(audit.rows[0].field_id, "Subject")
        self.assertEqual(audit.rows[1].twin_members, ("SignStart", "SignEnd"))
        self.assertEqual(audit.rows[1].external_parameter, "signData")
        self.assertTrue(audit.rows[1].has_separator)
        self.assertTrue(audit.rows[1].has_concater)
        self.assertEqual(audit.rows[2].encoding, None)
        self.assertEqual(audit.fields_without_encoding, ("Plain",))
        self.assertEqual(audit.encoding_counts, (("base64", 1), ("urlencoded", 1)))
        self.assertEqual(audit.external_parameter_counts, (("signData", 1),))
        self.assertFalse(hasattr(audit.rows[0], "value"))
        self.assertFalse(hasattr(audit.rows[0], "text"))

    def test_preserves_duplicate_ids_as_rows_and_reports_them(self):
        parsed = config(
            '<word-document><fields><field id="A">one</field>'
            '<field id="A">two</field></fields></word-document>'
        )
        audit = audit_word_config_schema(parsed)
        self.assertEqual(len(audit.rows), 2)
        self.assertEqual(audit.duplicate_field_ids, ("A",))

    def test_keeps_concater_and_concator_as_distinct_flags(self):
        parsed = config(
            '<word-document><fields>'
            '<field id="A" concater="x"/><field id="B" concator="y"/>'
            '</fields></word-document>'
        )
        audit = audit_word_config_schema(parsed)
        self.assertTrue(audit.rows[0].has_concater)
        self.assertFalse(audit.rows[0].has_concator)
        self.assertTrue(audit.rows[0].native_concater_ignored)
        self.assertFalse(audit.rows[0].native_concator_present)
        self.assertFalse(audit.rows[1].has_concater)
        self.assertTrue(audit.rows[1].has_concator)
        self.assertFalse(audit.rows[1].native_concater_ignored)
        self.assertTrue(audit.rows[1].native_concator_present)
        self.assertEqual(audit.fields_with_native_ignored_concater, ("A",))


if __name__ == "__main__":
    unittest.main()
