import unittest

from raeasy.redact.engine import Engine
from raeasy.redact.listed_names import ListedNameRecognizer

# Stand-in counts for testing the mechanism. The real SSA list is not in the repo.
NAMES = {"will": 20184, "mark": 273000, "priya": 30000}


def red(text, stop=None):
    rec = ListedNameRecognizer(NAMES)
    if stop is None:
        engine = Engine([rec])
    else:
        engine = Engine([rec], alias_stop=stop)
    return engine.redact(text).text


class AliasGuardTests(unittest.TestCase):
    def test_default_behaviour_is_unchanged(self):
        # No stop words: a masked first name still propagates to every capitalised use.
        self.assertEqual(red("Will Smith joined. Will the team use it?"),
                         "[PERSON] joined. [PERSON] the team use it?")

    def test_stop_word_is_not_propagated(self):
        self.assertEqual(red("Will Smith joined. Will the team use it?", ("will",)),
                         "[PERSON] joined. Will the team use it?")

    def test_imperative_mark_is_not_propagated(self):
        self.assertEqual(red("Mark Taylor approved it. Mark the date.", ("mark",)),
                         "[PERSON] approved it. Mark the date.")

    def test_surname_still_propagates(self):
        self.assertEqual(red("Will Smith joined. Smith agreed.", ("will",)),
                         "[PERSON] joined. [PERSON] agreed.")

    def test_full_name_still_propagates(self):
        self.assertEqual(red("Will Smith joined. Later Will Smith left.", ("will",)),
                         "[PERSON] joined. Later [PERSON] left.")

    def test_stop_words_are_case_insensitive(self):
        self.assertEqual(red("Will Smith joined. Will the team use it?", ("Will",)),
                         "[PERSON] joined. Will the team use it?")

    def test_other_names_still_propagate(self):
        self.assertEqual(red("Priya Larsen signed. Priya agreed.", ("will", "mark")),
                         "[PERSON] signed. [PERSON] agreed.")


if __name__ == "__main__":
    unittest.main()
