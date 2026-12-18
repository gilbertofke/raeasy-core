import unittest

from raeasy.redact.listed_names import ListedNameRecognizer

# Stand-in counts for testing the mechanism. The real SSA list is not in the repo.
NAMES = {
    "stefan": 9000, "keiko": 800, "priya": 30000, "vikram": 2100,
    "bronwyn": 600, "lorraine": 25000, "colm": 700, "tunde": 6,
    "mark": 273000,
}


def found(text):
    rec = ListedNameRecognizer(NAMES)
    return [text[m.start:m.end] for m in rec.find(text)]


class PairRuleTests(unittest.TestCase):
    def test_first_name_plus_surname_is_found(self):
        self.assertEqual(found("Priya Larsen signs off on anything like this."),
                         ["Priya Larsen"])
        self.assertEqual(found("Stefan Brandt and Keiko Mori both attended."),
                         ["Stefan Brandt", "Keiko Mori"])

    def test_works_after_a_greeting_word(self):
        self.assertEqual(found("Thanks Vikram Rao for the update."), ["Vikram Rao"])

    def test_lone_listed_name_is_not_found_yet(self):
        self.assertEqual(found("Priya called and Stefan replied."), [])

    def test_name_below_the_count_cutoff_is_not_found(self):
        # Honest limit: tunde has 6 births in the stand-in list.
        self.assertEqual(found("Tunde Balogun owns the CRM decision."), [])

    def test_organisation_suffix_vetoes_the_pair(self):
        for text in ["Stefan Logistics is our carrier.",
                     "We use Priya Systems and Keiko Partners.",
                     "Colm Group won the bid."]:
            with self.subTest(text=text):
                self.assertEqual(found(text), [])

    def test_role_word_vetoes_the_pair(self):
        for text in ["Stefan Director attended.", "Lorraine Manager replied."]:
            with self.subTest(text=text):
                self.assertEqual(found(text), [])

    def test_day_and_month_words_veto_the_pair(self):
        for text in ["Mark Monday on the calendar.", "Mark March as the deadline."]:
            with self.subTest(text=text):
                self.assertEqual(found(text), [])

    def test_ambiguous_first_name_needs_a_real_surname(self):
        self.assertEqual(found("Mark Taylor approved it."), ["Mark Taylor"])
        self.assertEqual(found("Mark the date for later."), [])

    def test_lowercase_second_word_is_not_a_surname(self):
        self.assertEqual(found("Priya and Stefan are evaluating options."), [])


if __name__ == "__main__":
    unittest.main()
