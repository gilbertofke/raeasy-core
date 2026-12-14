import unittest

from raeasy.leakcheck import REPORT_ONLY, STRICT, check_payloads, render
from raeasy.synthetic_revops import generate_events


def report(count=50, seed=42):
    return check_payloads([event.payload for event in generate_events(count, seed)])


class DatasetTests(unittest.TestCase):
    def test_same_seed_gives_same_data(self):
        first = [event.to_json() for event in generate_events(20, 7)]
        second = [event.to_json() for event in generate_events(20, 7)]
        self.assertEqual(first, second)

    def test_different_seed_gives_different_data(self):
        self.assertNotEqual(generate_events(5, 1)[0].to_json(), generate_events(5, 2)[0].to_json())

    def test_every_call_has_ground_truth_and_labels(self):
        for event in generate_events(10, 42):
            payload = event.payload
            self.assertEqual(event.tenant_id, "demo-revops")
            for key in ("budget_amount", "budget_currency", "pain", "competitor",
                        "decision_maker_role", "next_step"):
                self.assertIn(key, payload["expected"])
            self.assertIn("email", payload["labels"])


class LeakTests(unittest.TestCase):
    def test_structured_identifiers_never_survive(self):
        result = report()
        leaked = {label: result[label] for label in STRICT if label in result and result[label][1]}
        self.assertEqual(leaked, {}, "structured identifiers leaked: " + str(leaked))

    def test_every_structured_label_is_actually_tested(self):
        result = report()
        for label in STRICT:
            with self.subTest(label=label):
                self.assertIn(label, result)
                self.assertGreaterEqual(result[label][0], 3)

    def test_known_gaps_are_measured_not_hidden(self):
        result = report()
        for label in REPORT_ONLY:
            with self.subTest(label=label):
                self.assertIn(label, result)
        self.assertIn("report only", render(result))


if __name__ == "__main__":
    unittest.main()
