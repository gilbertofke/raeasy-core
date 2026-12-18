import os
import tempfile
import unittest

from raeasy.redact import Engine, build_engine, counts_from_env, global_pack
from raeasy.redact.listed_names import AMBIGUOUS_WORDS, load_counts

# Stand-in counts for testing the mechanism. The real SSA list is not in the repo.
COUNTS = {"stefan": 9000, "keiko": 800, "priya": 30000, "will": 20184,
          "mark": 273000}

PLAIN = [
    "Stefan Brandt and Keiko Mori both attended.",
    "Priya said hello.",
    "Will the team use it? Mark the date for June.",
    "We will see in June.",
    "Contact sam@example.com today.",
]


def masked(text, counts=COUNTS):
    return build_engine(counts).redact(text).text


class DefaultEngineTests(unittest.TestCase):
    def test_no_list_means_the_plain_pack(self):
        plain = Engine(global_pack())
        for text in PLAIN:
            with self.subTest(text=text):
                self.assertEqual(build_engine().redact(text).text,
                                 plain.redact(text).text)

    def test_empty_list_means_the_plain_pack(self):
        plain = Engine(global_pack())
        for text in PLAIN:
            with self.subTest(text=text):
                self.assertEqual(build_engine({}).redact(text).text,
                                 plain.redact(text).text)


class WiredEngineTests(unittest.TestCase):
    def test_pair_rule_is_wired(self):
        self.assertEqual(masked("Stefan Brandt and Keiko Mori both attended."),
                         "[PERSON] and [PERSON] both attended.")

    def test_lone_rule_is_wired(self):
        self.assertEqual(masked("Priya said hello."), "[PERSON] said hello.")

    def test_existing_rules_still_run(self):
        self.assertEqual(masked("Contact sam@example.com today."),
                         "Contact [EMAIL] today.")

    def test_ambiguous_word_is_not_propagated(self):
        self.assertEqual(masked("Will Smith joined. Will the team use it?"),
                         "[PERSON] joined. Will the team use it?")

    def test_ordinary_sentences_are_untouched(self):
        for text in ["Will the team use it? Mark the date for June.",
                     "Mark will review it on Monday.",
                     "We will see in June."]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)

    def test_ambiguous_words_set(self):
        for word in ("can", "will", "seven", "my", "de", "la", "may", "june"):
            self.assertIn(word, AMBIGUOUS_WORDS)


class LoaderTests(unittest.TestCase):
    def test_load_counts_reads_name_and_count(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "names.tsv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("Priya\t30000\nstefan\t9000\n\nbroken\nbad\tx\n")
            self.assertEqual(load_counts(path), {"priya": 30000, "stefan": 9000})

    def test_env_unset_or_missing_file_gives_none(self):
        self.assertIsNone(counts_from_env({}))
        self.assertIsNone(counts_from_env({"RAEASY_FIRST_NAMES": "/no/such/file.tsv"}))

    def test_env_with_a_real_file_gives_counts(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "names.tsv")
            with open(path, "w", encoding="utf-8") as f:
                f.write("priya\t30000\n")
            self.assertEqual(counts_from_env({"RAEASY_FIRST_NAMES": path}),
                             {"priya": 30000})


if __name__ == "__main__":
    unittest.main()
