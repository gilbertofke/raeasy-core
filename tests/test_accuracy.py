import unittest

from raeasy.accuracy import (
    build_prompt, categories_from, norm_amount, score_fields, summarize_accuracy,
)

EXPECTED = {
    "budget_amount": "35000", "budget_currency": "USD", "competitor": "CallPilot",
    "decision_maker_role": "VP of Sales", "next_step": "demo", "pain": "deal_visibility",
}


class ScoreTests(unittest.TestCase):
    def test_exact_match_scores_all_true(self):
        self.assertTrue(all(score_fields(EXPECTED, dict(EXPECTED)).values()))

    def test_budget_formats_compare_as_decimal(self):
        for shape in ("$35,000", 35000, "35000.00", " 35 000 "):
            with self.subTest(shape=shape):
                got = dict(EXPECTED, budget_amount=shape)
                self.assertTrue(score_fields(EXPECTED, got)["budget_amount"])

    def test_wrong_values_score_false(self):
        got = dict(EXPECTED, budget_amount="3500", competitor="Gong", pain="other")
        scores = score_fields(EXPECTED, got)
        self.assertFalse(scores["budget_amount"])
        self.assertFalse(scores["competitor"])
        self.assertFalse(scores["pain"])
        self.assertTrue(scores["next_step"])

    def test_failed_parse_scores_all_false(self):
        self.assertFalse(any(score_fields(EXPECTED, None).values()))

    def test_case_and_spacing_ignored(self):
        got = dict(EXPECTED, decision_maker_role="  vp   OF sales ", budget_currency="usd")
        scores = score_fields(EXPECTED, got)
        self.assertTrue(scores["decision_maker_role"])
        self.assertTrue(scores["budget_currency"])

    def test_null_expected_matches_null(self):
        want = dict(EXPECTED, competitor=None)
        self.assertTrue(score_fields(want, dict(want))["competitor"])
        self.assertFalse(score_fields(want, dict(EXPECTED))["competitor"])

    def test_bad_amounts_are_none(self):
        self.assertIsNone(norm_amount("about thirty"))
        self.assertIsNone(norm_amount(True))
        self.assertIsNone(norm_amount("NaN"))


class PromptAndSummaryTests(unittest.TestCase):
    def test_categories_from_payloads(self):
        payloads = [{"expected": {"pain": "b"}}, {"expected": {"pain": "a"}},
                    {"expected": {"pain": "b"}}, {"expected": {"pain": None}}]
        self.assertEqual(categories_from(payloads, "pain"), ["a", "b"])

    def test_prompt_lists_categories(self):
        text = build_prompt(["deal_visibility", "manual_crm_entry"], ["demo", "pilot"])
        for needle in ("deal_visibility", "manual_crm_entry", "demo", "pilot", "evidence"):
            self.assertIn(needle, text)

    def test_summary_percentages(self):
        good = {f: True for f in EXPECTED}
        bad = dict(good, pain=False)
        out = summarize_accuracy([good, bad])
        self.assertEqual(out["pain"], "1 of 2 (50.0%)")
        self.assertEqual(out["all_six_correct"], "1 of 2 (50.0%)")
        self.assertEqual(summarize_accuracy([]), {"tasks": 0})


if __name__ == "__main__":
    unittest.main()
