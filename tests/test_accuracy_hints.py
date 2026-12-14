import unittest

from raeasy.accuracy import CATEGORY_HINTS, build_prompt


class HintTests(unittest.TestCase):
    def test_hints_appear_by_default(self):
        text = build_prompt(["data_privacy"], ["quote"])
        self.assertIn(CATEGORY_HINTS["data_privacy"], text)
        self.assertIn(CATEGORY_HINTS["quote"], text)

    def test_empty_hints_give_plain_lists(self):
        text = build_prompt(["a", "b"], ["x"], hints={})
        self.assertIn("one of: a; b\n", text)

    def test_unknown_category_stays_plain(self):
        text = build_prompt(["mystery"], ["x"])
        self.assertIn("one of: mystery\n", text)


if __name__ == "__main__":
    unittest.main()
