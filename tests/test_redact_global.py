import unittest

from raeasy.contracts import EventType, new_event
from raeasy.redact import Engine, RegexRecognizer, global_pack, redact_text, scrub_event


def masked(text):
    return redact_text(text).text


class EmailAndPhoneTests(unittest.TestCase):
    def test_email(self):
        self.assertEqual(masked("Write to jane.doe@example.co.uk today."),
                         "Write to [EMAIL] today.")

    def test_phone_formats_from_several_countries(self):
        numbers = [
            "(415) 555-0123", "415-555-0123", "415.555.0123", "+1 415 555 0123",
            "+44 7700 900123", "07700 900123", "020 7946 0958",
            "+61 412 345 678", "0412 345 678", "+49 30 12345678",
        ]
        for number in numbers:
            with self.subTest(number=number):
                self.assertEqual(masked("Call me on " + number + " please"),
                                 "Call me on [PHONE] please")

    def test_ordinary_numbers_are_left_alone(self):
        for text in ["We closed 120 deals in Q3 2026", "Version 3.2.1 ships on 2026-12-14",
                     "The budget is $120 000 000", "Order 12345 is late"]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)


class IdentifierTests(unittest.TestCase):
    def test_ssn(self):
        self.assertEqual(masked("SSN 123-45-6789 ok"), "SSN [SSN] ok")
        self.assertEqual(masked("my social security number is 123456789."),
                         "my social security number is [SSN].")

    def test_invalid_ssn_is_left_alone(self):
        self.assertEqual(masked("ref 666-12-3456 ok"), "ref 666-12-3456 ok")

    def test_national_insurance(self):
        self.assertEqual(masked("NI AB123456C ok"), "NI [NATIONAL_INSURANCE] ok")
        self.assertEqual(masked("NI AB 12 34 56 C ok"), "NI [NATIONAL_INSURANCE] ok")
        self.assertEqual(masked("NI BG 12 34 56 A ok"), "NI BG 12 34 56 A ok")

    def test_card_uses_luhn(self):
        self.assertEqual(masked("card 4111 1111 1111 1111 ok"), "card [CARD] ok")
        self.assertEqual(masked("card 4111-1111-1111-1111 ok"), "card [CARD] ok")
        self.assertEqual(masked("card 4111 1111 1111 1112 ok"),
                         "card 4111 1111 1111 1112 ok")

    def test_iban_uses_checksum(self):
        self.assertEqual(masked("pay GB82 WEST 1234 5698 7654 32 now"), "pay [IBAN] now")
        self.assertEqual(masked("pay DE89 3704 0044 0532 0130 00 now"), "pay [IBAN] now")
        self.assertEqual(masked("pay GB00 WEST 1234 5698 7654 32 now"),
                         "pay GB00 WEST 1234 5698 7654 32 now")

    def test_date_of_birth_needs_a_cue(self):
        self.assertEqual(masked("born on 03/14/1985."), "born on [DATE_OF_BIRTH].")
        self.assertEqual(masked("date of birth: 14 March 1985"), "date of birth: [DATE_OF_BIRTH]")
        self.assertEqual(masked("DOB 1985-03-14"), "DOB [DATE_OF_BIRTH]")
        self.assertEqual(masked("Launch on 14 March 2027"), "Launch on 14 March 2027")


class NameTests(unittest.TestCase):
    def test_names_after_introduction(self):
        self.assertEqual(masked("Hi, this is Sarah Mitchell from Acme."),
                         "Hi, this is [PERSON] from Acme.")
        self.assertEqual(masked("I'm Priya Natarajan and I lead sales."),
                         "I'm [PERSON] and I lead sales.")
        self.assertEqual(masked("My name is Jean-Luc O'Brien."), "My name is [PERSON].")

    def test_title_is_part_of_the_name(self):
        self.assertEqual(masked("I am Dr. Raj Patel, nice to meet you."),
                         "I am [PERSON], nice to meet you.")

    def test_non_names_are_left_alone(self):
        for text in ["I am the owner", "this is Tuesday", "I am sorry about that"]:
            with self.subTest(text=text):
                self.assertEqual(masked(text), text)


class EngineTests(unittest.TestCase):
    def test_counts_only_never_values(self):
        result = redact_text("Mail a@b.com or c@d.com, call +44 7700 900123")
        self.assertEqual(result.counts, {"EMAIL": 2, "PHONE": 1})
        self.assertNotIn("a@b.com", result.text)

    def test_overlap_longest_wins(self):
        engine = Engine([RegexRecognizer("SHORT", r"abc"), RegexRecognizer("LONG", r"abcdef")])
        self.assertEqual(engine.redact("xx abcdef yy").text, "xx [LONG] yy")

    def test_tie_goes_to_earlier_recognizer(self):
        engine = Engine([RegexRecognizer("FIRST", r"abc"), RegexRecognizer("SECOND", r"abc")])
        self.assertEqual(engine.redact("abc").text, "[FIRST]")

    def test_pack_has_eleven_recognizers(self):
        self.assertEqual(len(global_pack()), 11)


class ScrubEventTests(unittest.TestCase):
    def make(self):
        return new_event(EventType.MESSAGE_RECEIVED, "demo-revops", "synthetic",
                         {"text": "Hi, this is Sarah Mitchell, mail sarah@acme.com.",
                          "labels": {"name": "Sarah Mitchell", "email": "sarah@acme.com"}})

    def test_scrubbed_event_has_no_raw_values(self):
        out = scrub_event(self.make())
        self.assertEqual(out.event_type, EventType.MESSAGE_SCRUBBED)
        self.assertNotIn("labels", out.payload)
        blob = out.to_json()
        self.assertNotIn("Sarah Mitchell", blob)
        self.assertNotIn("sarah@acme.com", blob)

    def test_only_received_events_can_be_scrubbed(self):
        with self.assertRaises(ValueError):
            scrub_event(scrub_event(self.make()))


if __name__ == "__main__":
    unittest.main()
