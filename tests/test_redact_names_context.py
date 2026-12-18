import unittest

from raeasy.redact import redact_text


def masked(text):
    return redact_text(text).text


class ContextCueNameTests(unittest.TestCase):
    def test_greeting_and_thanks_cues(self):
        self.assertEqual(masked("Thanks Gareth, that is helpful."),
                         "Thanks [PERSON], that is helpful.")
        self.assertEqual(masked("Hi Marisol, good to see you again."),
                         "Hi [PERSON], good to see you again.")

    def test_action_cues(self):
        self.assertEqual(masked("Can we loop in Rashida before Friday?"),
                         "Can we loop in [PERSON] before Friday?")
        self.assertEqual(masked("I will ask Anneliese to send the contract."),
                         "I will ask [PERSON] to send the contract.")
        self.assertEqual(masked("cc Ngozi on the follow up please."),
                         "cc [PERSON] on the follow up please.")
        self.assertEqual(masked("Please send it to Vikram Rao directly."),
                         "Please send it to [PERSON] directly.")

    def test_talk_and_spoke_cues_take_full_names(self):
        self.assertEqual(masked("You should talk to Bronwyn Hale about the budget."),
                         "You should talk to [PERSON] about the budget.")
        self.assertEqual(masked("I spoke with Lorraine Fox yesterday."),
                         "I spoke with [PERSON] yesterday.")

    def test_colleague_and_role_comma_cues(self):
        self.assertEqual(masked("My colleague Colm Reilly handles our renewals."),
                         "My colleague [PERSON] handles our renewals.")
        self.assertEqual(masked("Our CFO, Wei Chen, will need to approve it."),
                         "Our CFO, [PERSON], will need to approve it.")

    def test_later_mentions_follow_a_context_cue(self):
        self.assertEqual(masked("Thanks Gareth. Then Gareth will join."),
                         "Thanks [PERSON]. Then [PERSON] will join.")

    def test_groups_roles_and_companies_are_not_names(self):
        for text in ["Hi team, quick update.", "Thanks everyone for joining.",
                     "Please ask Sales to confirm.", "Let us loop in Finance first.",
                     "Thanks Monday works for me."]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)

    def test_uncued_names_are_still_not_masked_yet(self):
        # Known limit until step B. Name masking is still not claimed.
        # Built without a name list, so the result does not depend on RAEASY_FIRST_NAMES.
        from raeasy.redact import build_engine
        self.assertEqual(build_engine().redact("Sarah called and Daniel replied.").text,
                         "Sarah called and Daniel replied.")


if __name__ == "__main__":
    unittest.main()
