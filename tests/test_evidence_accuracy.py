import unittest

from raeasy.evidence import render_report


def build(accuracy_text=None):
    return render_report("t", {"k": "v"}, "1 passed", "table", "a", "b", None, accuracy_text)


class AccuracySectionTests(unittest.TestCase):
    def test_section_present_when_given(self):
        text = build("pain  1 of 1 (100.0%)")
        self.assertIn("## Field accuracy", text)
        self.assertIn("pain  1 of 1 (100.0%)", text)

    def test_section_absent_by_default(self):
        self.assertNotIn("## Field accuracy", build())


if __name__ == "__main__":
    unittest.main()
