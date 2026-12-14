import tempfile
import unittest
from pathlib import Path

from raeasy.report import main, process_folder

EMAIL = "jane@example.com"


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.inp = root / "in"
        self.out = root / "out"
        self.inp.mkdir()
        (self.inp / "a.txt").write_text("Mail me at " + EMAIL + " please.", encoding="utf-8")
        (self.inp / "b.txt").write_text("Nothing personal here.", encoding="utf-8")

    def run_main(self, *extra):
        return main([str(self.inp), str(self.out)] + list(extra))

    def report(self):
        return (self.out / "report.md").read_text(encoding="utf-8")

    def test_masks_files_and_writes_report(self):
        self.assertEqual(self.run_main(), 0)
        self.assertNotIn(EMAIL, (self.out / "a.txt").read_text(encoding="utf-8"))
        self.assertTrue((self.out / "b.txt").exists())
        self.assertTrue((self.out / "report.md").exists())

    def test_counts_per_file(self):
        files = process_folder(self.inp, self.out)
        totals = {f["name"]: f["total"] for f in files}
        self.assertGreaterEqual(totals["a.txt"], 1)
        self.assertEqual(totals["b.txt"], 0)

    def test_default_report_has_no_original_text(self):
        self.run_main()
        self.assertNotIn(EMAIL, self.report())

    def test_show_original_includes_excerpt(self):
        self.run_main("--show-original")
        self.assertIn(EMAIL, self.report())

    def test_report_states_name_limit_and_synthetic_label(self):
        self.run_main("--synthetic")
        text = self.report()
        self.assertIn("cue phrase", text)
        self.assertIn("synthetic test files", text)

    def test_inputs_kept_without_flag(self):
        self.run_main()
        self.assertTrue((self.inp / "a.txt").exists())
        self.assertTrue((self.inp / "b.txt").exists())

    def test_delete_inputs_after_report_exists(self):
        self.assertEqual(self.run_main("--delete-inputs"), 0)
        self.assertFalse((self.inp / "a.txt").exists())
        self.assertFalse((self.inp / "b.txt").exists())
        self.assertTrue((self.out / "report.md").exists())
        self.assertTrue((self.out / "a.txt").exists())

    def test_nothing_deleted_when_a_file_fails(self):
        (self.inp / "c.txt").write_bytes(b"\xff\xfe\xfa")
        self.assertEqual(self.run_main("--delete-inputs"), 1)
        self.assertTrue((self.inp / "a.txt").exists())
        self.assertTrue((self.inp / "c.txt").exists())
        self.assertIn("not processed", self.report())

    def test_same_folder_is_rejected(self):
        self.assertEqual(main([str(self.inp), str(self.inp)]), 2)
        self.assertTrue((self.inp / "a.txt").exists())

    def test_empty_folder_is_rejected(self):
        empty = self.inp.parent / "empty"
        empty.mkdir()
        self.assertEqual(main([str(empty), str(self.out)]), 2)


if __name__ == "__main__":
    unittest.main()
