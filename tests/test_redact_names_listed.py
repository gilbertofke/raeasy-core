"""End-to-end behaviour of the listed-name rules through build_engine.

Stand-in counts only; the real name list is not needed. Characterises the
shipped design, including its known gaps.
"""
import unittest

from raeasy.redact import build_engine

COUNTS = {
    "sarah": 40000, "daniel": 60000, "priya": 30000, "will": 20184,
    "mark": 273000, "stefan": 9000, "keiko": 800, "marlow": 9000,
    "samir": 11163, "idris": 5059, "lars": 6394, "beatriz": 16303,
    "joaquin": 33729,
}


def masked(text):
    return build_engine(COUNTS).redact(text).text


class ShippedDesignTests(unittest.TestCase):
    def test_pair_without_a_cue(self):
        self.assertEqual(masked("Stefan Brandt and Keiko Mori both attended."),
                         "[PERSON] and [PERSON] both attended.")

    def test_lone_name_with_a_speech_verb_cue(self):
        self.assertEqual(masked("Sarah called and Daniel replied."),
                         "[PERSON] called and [PERSON] replied.")

    def test_lone_name_without_a_cue_is_left_alone(self):
        self.assertEqual(masked("Priya is handling it."), "Priya is handling it.")

    def test_ambiguous_words_are_left_alone(self):
        for text in ["Will the team use it? Mark the date for June.",
                     "Mark will review it on Monday.",
                     "We will see in June."]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)

    def test_ambiguous_first_name_is_not_propagated(self):
        self.assertEqual(masked("Will Smith joined. Will the team use it?"),
                         "[PERSON] joined. Will the team use it?")

    def test_companies_and_roles_are_left_alone(self):
        for text in ["Tidewater Logistics is our largest client.",
                     "Marlow Media signed the deal.",
                     "Stefan Logistics is their main carrier.",
                     "The Head of Revenue Operations will decide.",
                     "CallPilot will not work for us.",
                     "Salesforce and HubSpot both came up."]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)


class KnownGapTests(unittest.TestCase):
    """These names LEAK today. If you fix one, flip its expectation."""

    def test_is_is_not_a_cue(self):
        t = "Samir is the person who decides on vendors."
        self.assertEqual(masked(t), t)

    def test_adverb_between_name_and_verb(self):
        t = "Idris usually signs off on anything above that amount."
        self.assertEqual(masked(t), t)

    def test_will_is_not_a_cue(self):
        t = "Lars will present the numbers on Wednesday."
        self.assertEqual(masked(t), t)

    def test_cue_before_the_name(self):
        t = "Please copy Beatriz on the summary."
        self.assertEqual(masked(t), t)

    def test_comma_after_the_name(self):
        t = "Joaquin, thanks for the quick turnaround."
        self.assertEqual(masked(t), t)

    def test_particle_surname_defeats_the_pair_rule(self):
        # Seen on both generator seeds: 19 of 19 remaining name leaks.
        out = masked("Stefan de la Cruz joined late.")
        self.assertIn("Cruz", out)


if __name__ == "__main__":
    unittest.main()
