import unittest

from emwat_linux.native_receiver_cleanup import normalize_native_receiver_collections


class NativeReceiverCleanupTests(unittest.TestCase):
    def test_applies_fallback_then_trims_only_four_source_collections(self):
        result = normalize_native_receiver_collections(
            receivers=(" R1 ", "D1", " ", "D2", "R3"),
            tokenized_receivers=(),
            receiver_deps=(" ", " D1 ", "\t"),
            cc_receivers=("placeholder", " CC1 ", "  "),
            cc_receiver_deps=("\n", "placeholder", " CD1 "),
        )
        self.assertEqual(result.receivers, (" R1 ", "D1", "D2", "R3"))
        # Fallback is built before cleanup, and tokenized entries are not trimmed.
        self.assertEqual(result.tokenized_receivers, (" R1 †D1", " †D2", "R3"))
        self.assertEqual(result.receiver_deps, (" D1 ",))
        self.assertEqual(result.cc_receivers, (" CC1 ",))
        self.assertEqual(result.cc_receiver_deps, (" CD1 ",))

    def test_supplied_tokenized_collection_is_preserved_verbatim(self):
        result = normalize_native_receiver_collections(
            receivers=("A", "B"),
            tokenized_receivers=("  ready  ", "", "\t"),
            receiver_deps=(),
            cc_receivers=(),
            cc_receiver_deps=(),
        )
        self.assertEqual(result.tokenized_receivers, ("  ready  ", "", "\t"))

    def test_cc_first_item_is_removed_after_blank_cleanup(self):
        result = normalize_native_receiver_collections(
            receivers=(),
            tokenized_receivers=(),
            receiver_deps=("first", "second"),
            cc_receivers=(" ", "first-visible", "second-visible"),
            cc_receiver_deps=("first-visible",),
        )
        self.assertEqual(result.receiver_deps, ("first", "second"))
        self.assertEqual(result.cc_receivers, ("second-visible",))
        self.assertEqual(result.cc_receiver_deps, ())

    def test_groups_remain_separate_and_inputs_are_not_mutated(self):
        receivers = ["R", "D"]
        deps = ["RD"]
        result = normalize_native_receiver_collections(
            receivers=receivers,
            tokenized_receivers=(),
            receiver_deps=deps,
            cc_receivers=("C", "CC"),
            cc_receiver_deps=("CD", "CCD"),
        )
        self.assertEqual(receivers, ["R", "D"])
        self.assertEqual(deps, ["RD"])
        self.assertEqual(result.receivers, ("R", "D"))
        self.assertEqual(result.receiver_deps, ("RD",))
        self.assertEqual(result.cc_receivers, ("CC",))
        self.assertEqual(result.cc_receiver_deps, ("CCD",))


if __name__ == "__main__":
    unittest.main()
