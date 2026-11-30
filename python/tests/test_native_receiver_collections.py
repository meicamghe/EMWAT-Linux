import unittest

from emwat_linux.native_receiver_collections import (
    build_tokenized_receivers_fallback,
    drop_native_cc_collection_first_item,
)


class NativeReceiverCollectionTests(unittest.TestCase):
    def test_existing_tokenized_receivers_take_precedence_unchanged(self):
        self.assertEqual(
            build_tokenized_receivers_fallback(
                ("A", "B", "C"),
                ("prebuilt-1", "prebuilt-2"),
            ),
            ("prebuilt-1", "prebuilt-2"),
        )

    def test_empty_tokenized_list_groups_receivers_in_pairs(self):
        self.assertEqual(
            build_tokenized_receivers_fallback(
                ("receiver-1", "department-1", "receiver-2", "department-2"),
                (),
            ),
            ("receiver-1†department-1", "receiver-2†department-2"),
        )

    def test_odd_last_receiver_is_preserved_without_separator(self):
        self.assertEqual(
            build_tokenized_receivers_fallback(
                ("receiver-1", "department-1", "receiver-2"),
                (),
            ),
            ("receiver-1†department-1", "receiver-2"),
        )

    def test_whitespace_and_empty_items_are_not_normalized_here(self):
        self.assertEqual(
            build_tokenized_receivers_fallback((" A ", "", "B"), ()),
            (" A †", "B"),
        )

    def test_native_cc_rule_drops_first_item_after_separate_cleanup(self):
        self.assertEqual(
            drop_native_cc_collection_first_item(("first", "second", "third")),
            ("second", "third"),
        )
        self.assertEqual(drop_native_cc_collection_first_item(("only",)), ())
        self.assertEqual(drop_native_cc_collection_first_item(()), ())

    def test_cc_rule_does_not_trim_or_normalize_remaining_values(self):
        self.assertEqual(
            drop_native_cc_collection_first_item(("placeholder", " A ", "")),
            (" A ", ""),
        )

    def test_rejects_non_text_collections(self):
        with self.assertRaises(TypeError):
            build_tokenized_receivers_fallback("not-a-list", ())
        with self.assertRaises(TypeError):
            build_tokenized_receivers_fallback(("A", 2), ())


if __name__ == "__main__":
    unittest.main()
