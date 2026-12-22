import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from raeasy.meter import (
    MeterRecord, append_record, compute_cost, parse_fields, read_records, summarize,
)

FIELDS = {"pain": "x", "competitor": "y", "decision_maker_role": "z",
          "budget_amount": "1", "budget_currency": "USD", "next_step": "demo"}


def make(cost="0.01", seconds="10", completed=True, tokens=50):
    return MeterRecord(
        task_id="t", tenant_id="demo-revops", started_at="2026-12-14T00:00:00+00:00",
        model="m", backend="cpu", hardware_label="lab", ollama_version="0",
        prompt_tokens=100, completion_tokens=tokens, seconds=Decimal(seconds),
        cost=Decimal(cost), currency="USD", completed=completed,
    )


class CostTests(unittest.TestCase):
    def test_one_hour_costs_the_hourly_rate(self):
        self.assertEqual(compute_cost(Decimal("3600"), Decimal("0.50")), Decimal("0.5"))

    def test_thirty_six_seconds_is_one_hundredth_of_the_rate(self):
        self.assertEqual(compute_cost(Decimal("36"), Decimal("1")), Decimal("0.01"))

    def test_zero_rate_costs_nothing(self):
        self.assertEqual(compute_cost(Decimal("12.5"), Decimal("0")), Decimal("0"))


class SummaryTests(unittest.TestCase):
    def test_cost_per_completed_task_counts_failed_cost(self):
        out = summarize([make(cost="0.02"), make(cost="0.01", completed=False)])
        self.assertEqual(out["total_cost"], Decimal("0.03"))
        self.assertEqual(out["completed"], 1)
        self.assertEqual(out["cost_per_completed_task"], Decimal("0.03"))

    def test_no_completed_tasks_gives_no_figure(self):
        out = summarize([make(completed=False)])
        self.assertIsNone(out["cost_per_completed_task"])

    def test_empty_input(self):
        out = summarize([])
        self.assertEqual(out["tasks"], 0)
        self.assertIsNone(out["seconds_per_task"])

    def test_tokens_per_second(self):
        out = summarize([make(seconds="10", tokens=100)])
        self.assertEqual(out["end_to_end_tokens_per_second"], Decimal("10.00"))


class ParseTests(unittest.TestCase):
    def test_valid(self):
        import json
        self.assertIsNotNone(parse_fields(json.dumps(FIELDS)))

    def test_missing_key(self):
        import json
        bad = dict(FIELDS)
        del bad["pain"]
        self.assertIsNone(parse_fields(json.dumps(bad)))

    def test_not_json_or_not_an_object(self):
        self.assertIsNone(parse_fields("not json"))
        self.assertIsNone(parse_fields("[1, 2]"))
        self.assertIsNone(parse_fields(None))


class LogTests(unittest.TestCase):
    def test_round_trip_keeps_decimals(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sub" / "runs.jsonl"
            append_record(path, make(cost="0.012345", seconds="12.345"))
            append_record(path, make(completed=False))
            back = read_records(path)
        self.assertEqual(len(back), 2)
        self.assertEqual(back[0].cost, Decimal("0.012345"))
        self.assertEqual(back[0].seconds, Decimal("12.345"))
        self.assertFalse(back[1].completed)
        self.assertEqual(back[0].review_status, "READY")
        self.assertEqual(back[0].reason_codes, ())




class RunReviewTests(unittest.TestCase):
    def test_run_persists_review_status_and_reason_codes(self):
        import json
        from unittest.mock import patch
        from raeasy.meter import run
        from raeasy.settings import Settings

        bad_resp = {
            "response": json.dumps({
                "pain": "seat_cost", "competitor": "Orbitly", "decision_maker_role": "CFO",
                "budget_amount": "24600", "budget_currency": "USD", "next_step": "demo",
                "evidence": {
                    "pain": "We pay per seat.",
                    "competitor": "We tried Orbitly.",
                    "decision_maker_role": "CFO signs off.",
                    "budget_amount": "Budget is 24600.",
                    "budget_currency": "We pay per seat.",
                    "next_step": "Let's do a demo.",
                },
            }),
            "prompt_eval_count": 20,
            "eval_count": 10,
            "total_duration": 1000000000,
        }
        payloads = [{"text": "We pay per seat. We tried Orbitly. CFO signs off. Budget is 50000. Let's do a demo."}]
        with tempfile.TemporaryDirectory() as folder:
            log_path = Path(folder) / "runs.jsonl"
            with patch("raeasy.meter.ollama_version", return_value="test"), patch(
                "raeasy.meter.generate", side_effect=[{"ok": True}, bad_resp]
            ):
                records = run(Settings(), payloads, log_path, "USD", 30)
            saved = read_records(log_path)
        self.assertEqual(records[0].review_status, "NEEDS_REVIEW")
        self.assertIn("UNSUPPORTED_QUOTE", records[0].reason_codes)
        self.assertEqual(saved[0].review_status, "NEEDS_REVIEW")


if __name__ == "__main__":
    unittest.main()
