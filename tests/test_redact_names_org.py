import unittest

from raeasy.redact.engine import Engine
from raeasy.redact.listed_names import ListedNameRecognizer

# Stand-in counts for testing the mechanism. The real SSA list is not in the repo.
NAMES = {"marlow": 9000, "priya": 30000}

NEW_ORG_WORDS = [
    "media", "health", "healthcare", "energy", "capital", "bank", "financial",
    "networks", "digital", "analytics", "ventures", "global", "motors", "foods",
    "pharma", "insurance", "airlines", "entertainment", "robotics", "therapeutics",
]


def found(text):
    rec = ListedNameRecognizer(NAMES)
    return [text[m.start:m.end] for m in rec.find(text)]


class OrgVetoTests(unittest.TestCase):
    def test_company_names_are_not_pairs(self):
        for word in NEW_ORG_WORDS:
            text = "Marlow " + word.capitalize() + " signed the deal."
            with self.subTest(text=text):
                self.assertEqual(found(text), [])

    def test_two_companies_in_one_sentence(self):
        self.assertEqual(found("Marlow Health and Marlow Energy both bid."), [])

    def test_a_real_person_with_the_same_first_name_is_still_found(self):
        self.assertEqual(found("Marlow Tan signed the deal."), ["Marlow Tan"])
        self.assertEqual(found("Priya Larsen signed the deal."), ["Priya Larsen"])

    def test_a_vetoed_company_does_not_feed_the_alias_step(self):
        text = "Marlow Media signed. Later Media rose."
        self.assertEqual(Engine([ListedNameRecognizer(NAMES)]).redact(text).text, text)


if __name__ == "__main__":
    unittest.main()
