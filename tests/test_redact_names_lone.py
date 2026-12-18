import unittest

from raeasy.redact.listed_names import ListedNameRecognizer

# Stand-in counts for testing the mechanism. The real SSA list is not in the repo.
NAMES = {
    "stefan": 9000, "keiko": 800, "priya": 30000, "vikram": 2100,
    "lorraine": 25000, "will": 20184, "mark": 273000, "tunde": 6,
}


def found(text):
    rec = ListedNameRecognizer(NAMES)
    return [text[m.start:m.end] for m in rec.find(text)]


class LoneRuleTests(unittest.TestCase):
    def test_speech_verb_cue(self):
        self.assertEqual(found("Priya said she would send it."), ["Priya"])
        self.assertEqual(found("Priya called and Stefan replied."),
                         ["Priya", "Stefan"])

    def test_from_cue(self):
        self.assertEqual(found("Stefan from Larkspur joined late."), ["Stefan"])

    def test_and_i_cue(self):
        self.assertEqual(found("Priya and I met on Tuesday."), ["Priya"])

    def test_comma_role_cue(self):
        self.assertEqual(found("Vikram, the director of sales, agreed."),
                         ["Vikram"])

    def test_no_cue_no_mask(self):
        self.assertEqual(found("Priya is handling it."), [])
        self.assertEqual(found("We spoke to Stefan yesterday."), [])

    def test_below_lone_cutoff_is_not_masked(self):
        # keiko has 800 births: enough for a pair, not for a lone name.
        self.assertEqual(found("Keiko said hello."), [])
        self.assertEqual(found("Keiko Mori said hello."), ["Keiko Mori"])

    def test_guard_words_are_never_lone_names(self):
        self.assertEqual(found("Will said yes."), [])
        self.assertEqual(found("May said yes."), [])

    def test_lowercase_is_not_a_name(self):
        self.assertEqual(found("priya said hi."), [])

    def test_pair_still_wins_over_lone(self):
        self.assertEqual(found("Priya Larsen said hi."), ["Priya Larsen"])

    def test_vetoed_pair_does_not_leak_into_lone(self):
        self.assertEqual(found("Stefan Logistics said hi."), [])

    def test_low_count_name_with_cue_is_not_masked(self):
        self.assertEqual(found("Tunde said hi."), [])


if __name__ == "__main__":
    unittest.main()
