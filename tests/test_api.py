import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from raeasy.accuracy import build_prompt, categories_from
from raeasy.api import PAINS, STEPS, create_app
from raeasy.contracts import EventType, new_event
from raeasy.leakcheck import read_payloads
from raeasy.settings import Settings

TEXT = "Hi, email me at jane@example.com. We have set aside about $50,000 for this."
GOOD = {
    "response": json.dumps({
        "pain": "seat_cost", "competitor": "Orbitly", "decision_maker_role": "CFO",
        "budget_amount": "50000", "budget_currency": "USD", "next_step": "demo",
        "evidence": {
            "pain": "We have set aside about $50,000 for this.",
            "competitor": "We have set aside about $50,000 for this.",
            "decision_maker_role": "We have set aside about $50,000 for this.",
            "budget_amount": "We have set aside about $50,000 for this.",
            "budget_currency": "We have set aside about $50,000 for this.",
            "next_step": "We have set aside about $50,000 for this.",
        },
    }),
    "prompt_eval_count": 10,
    "eval_count": 5,
    "total_duration": 2000000000,
}


def body(text=TEXT, event_type=EventType.MESSAGE_RECEIVED):
    return new_event(event_type, "t1", "test", {"text": text}).to_dict()


class ApiTests(unittest.TestCase):
    def make(self, tmp, fn):
        self.crm = Path(tmp) / "crm.jsonl"
        self.meter = Path(tmp) / "meter.jsonl"
        app = create_app(Settings(), generate_fn=fn, version_fn=lambda s: "test",
                         crm_path=self.crm, meter_path=self.meter)
        return TestClient(app)

    def test_happy_path_and_no_raw_text_anywhere(self):
        seen = []

        def fake(settings, prompt, timeout):
            seen.append(prompt)
            return GOOD

        with TemporaryDirectory() as tmp:
            client = self.make(tmp, fake)
            reply = client.post("/events", json=body())
            self.assertEqual(reply.status_code, 200)
            kinds = [e["event_type"] for e in reply.json()["events"]]
            self.assertEqual(kinds, ["message.scrubbed", "agent.responded", "metric.recorded"])
            outputs = [seen[0], reply.text, self.crm.read_text(), self.meter.read_text()]
            for text in outputs:
                self.assertNotIn("jane@example.com", text)
            self.assertIn("seat_cost", self.crm.read_text())
            self.assertEqual(len(self.meter.read_text().splitlines()), 1)

    def test_wrong_event_type_is_422(self):
        with TemporaryDirectory() as tmp:
            client = self.make(tmp, lambda s, p, t: GOOD)
            reply = client.post("/events", json=body(event_type=EventType.AGENT_RESPONDED))
            self.assertEqual(reply.status_code, 422)

    def test_missing_text_is_422(self):
        with TemporaryDirectory() as tmp:
            client = self.make(tmp, lambda s, p, t: GOOD)
            self.assertEqual(client.post("/events", json=body(text="  ")).status_code, 422)
            self.assertEqual(client.post("/events", json={"x": 1}).status_code, 422)

    def test_model_failure_is_502_and_nothing_goes_to_crm(self):
        def broken(settings, prompt, timeout):
            raise OSError("down")

        with TemporaryDirectory() as tmp:
            client = self.make(tmp, broken)
            self.assertEqual(client.post("/events", json=body()).status_code, 502)
            self.assertFalse(self.crm.exists())
            record = json.loads(self.meter.read_text().splitlines()[0])
            self.assertIs(record["completed"], False)

    def test_needs_review_blocks_crm_write_and_records_reasons(self):
        bad_quote = {
            "response": json.dumps({
                "pain": "seat_cost", "competitor": "Orbitly", "decision_maker_role": "CFO",
                "budget_amount": "24600", "budget_currency": "USD", "next_step": "demo",
                "evidence": {
                    "pain": "We have set aside about $50,000 for this.",
                    "competitor": "We have set aside about $50,000 for this.",
                    "decision_maker_role": "We have set aside about $50,000 for this.",
                    "budget_amount": "Budget is $24,600.",
                    "budget_currency": "We have set aside about $50,000 for this.",
                    "next_step": "We have set aside about $50,000 for this.",
                },
            }),
            "prompt_eval_count": 10,
            "eval_count": 5,
            "total_duration": 2000000000,
        }
        with TemporaryDirectory() as tmp:
            client = self.make(tmp, lambda s, p, to: bad_quote)
            reply = client.post("/events", json=body())
            self.assertEqual(reply.status_code, 200)
            self.assertFalse(self.crm.exists())
            responded = [e for e in reply.json()["events"] if e["event_type"] == "agent.responded"][0]
            self.assertEqual(responded["payload"]["review"]["status"], "NEEDS_REVIEW")
            self.assertIn("UNSUPPORTED_QUOTE", responded["payload"]["review"]["reason_codes"])
            record = json.loads(self.meter.read_text().splitlines()[0])
            self.assertEqual(record["review_status"], "NEEDS_REVIEW")
            self.assertIn("UNSUPPORTED_QUOTE", record["reason_codes"])

    def test_prompt_lists_match_the_dataset(self):
        root = Path(__file__).resolve().parents[1]
        payloads = read_payloads(root / "data/synthetic/revops_calls_200_seed7.jsonl")
        self.assertEqual(
            build_prompt(PAINS, STEPS),
            build_prompt(categories_from(payloads, "pain"), categories_from(payloads, "next_step")),
        )


if __name__ == "__main__":
    unittest.main()
