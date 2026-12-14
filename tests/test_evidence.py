import tempfile
import unittest
from pathlib import Path

from raeasy.evidence import render_report, sha256_of, slugify


class EvidenceTests(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(slugify("Redaction v1: names + digits"), "redaction-v1-names-digits")
        self.assertEqual(slugify("   "), "report")

    def test_sha256_is_stable_and_handles_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.txt"
            path.write_bytes(b"abc")
            self.assertEqual(
                sha256_of(path),
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
            )
            self.assertEqual(sha256_of(Path(folder) / "none.txt"), "missing")

    def test_report_contains_key_sections(self):
        text = render_report("demo", {"Git commit": "abc123 (clean)"}, "71 passed",
                             "label total", "raw", "[PERSON]", None)
        for needle in ("# Evidence: demo", "synthetic data only", "abc123 (clean)",
                       "71 passed", "Before:", "After:", "No metering log found"):
            self.assertIn(needle.lower(), text.lower())

    def test_report_includes_metering_when_given(self):
        text = render_report("demo", {}, "ok", "t", "a", "b", "tasks   5")
        self.assertIn("tasks   5", text)
        self.assertIn("assumption", text)


if __name__ == "__main__":
    unittest.main()
