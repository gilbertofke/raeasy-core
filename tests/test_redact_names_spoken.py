import unittest

from raeasy.redact import redact_text


def masked(text):
    return redact_text(text).text


class NamePropagationTests(unittest.TestCase):
    def test_later_mentions_of_an_introduced_name_are_masked(self):
        self.assertEqual(
            masked("Hi, this is Sarah Mitchell. Thanks Sarah, and Mitchell agrees."),
            "Hi, this is [PERSON]. Thanks [PERSON], and [PERSON] agrees.",
        )

    def test_names_never_introduced_are_left_alone(self):
        # Built without a name list, so the result does not depend on RAEASY_FIRST_NAMES.
        from raeasy.redact import build_engine
        self.assertEqual(build_engine().redact("Sarah called and Daniel replied.").text,
                         "Sarah called and Daniel replied.")

    def test_titles_are_not_propagated(self):
        self.assertEqual(
            masked("I am Dr. Raj Patel. The Dr said Raj is fine."),
            "I am [PERSON]. The Dr said [PERSON] is fine.",
        )

    def test_partial_words_are_not_masked(self):
        self.assertEqual(masked("I'm Ian Cole and the Colegate team agrees."),
                         "I'm [PERSON] and the Colegate team agrees.")


class SpokenDigitTests(unittest.TestCase):
    def test_spoken_phone_number(self):
        self.assertEqual(
            masked("My line is four one five, five five five, zero one two three."),
            "My line is [PHONE].",
        )

    def test_spoken_phone_with_oh(self):
        self.assertEqual(
            masked("Call oh seven seven oh oh nine oh oh one two three now"),
            "Call [PHONE] now",
        )

    def test_short_digit_words_are_left_alone(self):
        for text in ["We need one or two reps", "Give me one two three", "Top five of nine"]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)


if __name__ == "__main__":
    unittest.main()
