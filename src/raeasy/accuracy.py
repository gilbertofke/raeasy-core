"""Field accuracy for raeasy-core. Standard library only.

Compares what the model extracted with the expected values stored in the
synthetic data. Money is compared as Decimal. Categories are read from the
dataset, so the prompt always lists the values the scorer will accept.
"completed" in the metering log means valid JSON. Accuracy here means the
values match.
"""

from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from raeasy.leakcheck import read_payloads
from raeasy.meter import (
    REQUIRED_FIELDS, compute_cost, generate, ollama_version, parse_fields,
)
from raeasy.redact import redact_text
from raeasy.settings import load_settings

_TENTH = Decimal("0.1")


def norm_text(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = " ".join(str(value).split()).lower()
    return text or None


def norm_amount(value: Any) -> Optional[Decimal]:
    if value is None or isinstance(value, bool):
        return None
    cleaned = str(value).strip()
    for symbol in ("$", ",", " "):
        cleaned = cleaned.replace(symbol, "")
    try:
        number = Decimal(cleaned)
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def score_fields(expected: Dict[str, Any], actual: Optional[Dict[str, Any]]) -> Dict[str, bool]:
    if actual is None:
        return {field: False for field in REQUIRED_FIELDS}
    scores: Dict[str, bool] = {}
    for field in REQUIRED_FIELDS:
        want, got = expected.get(field), actual.get(field)
        if field == "budget_amount":
            scores[field] = norm_amount(want) == norm_amount(got)
        elif field == "budget_currency":
            a, b = norm_text(want), norm_text(got)
            scores[field] = (a.upper() if a else None) == (b.upper() if b else None)
        else:
            scores[field] = norm_text(want) == norm_text(got)
    return scores


def summarize_accuracy(rows: Sequence[Dict[str, bool]]) -> Dict[str, Any]:
    total = len(rows)
    summary: Dict[str, Any] = {"tasks": total}
    if total == 0:
        return summary
    for field in REQUIRED_FIELDS:
        correct = sum(1 for row in rows if row.get(field))
        pct = (Decimal(correct) * 100 / Decimal(total)).quantize(_TENTH, ROUND_HALF_UP)
        summary[field] = str(correct) + " of " + str(total) + " (" + str(pct) + "%)"
    perfect = sum(1 for row in rows if all(row.get(f) for f in REQUIRED_FIELDS))
    pct = (Decimal(perfect) * 100 / Decimal(total)).quantize(_TENTH, ROUND_HALF_UP)
    summary["all_six_correct"] = str(perfect) + " of " + str(total) + " (" + str(pct) + "%)"
    return summary


def render_accuracy(summary: Dict[str, Any]) -> str:
    return "\n".join(key.ljust(24) + str(value) for key, value in summary.items())


def categories_from(payloads: Sequence[dict], field: str) -> List[str]:
    found = {str(p["expected"][field]) for p in payloads
             if p.get("expected", {}).get(field) is not None}
    return sorted(found)


CATEGORY_HINTS = {
    "data_privacy": "the buyer cannot send customer calls to outside or public AI tools because of legal or privacy rules",
    "deal_visibility": "managers lack visibility into why deals slip or stall",
    "manual_crm_entry": "reps type call notes into the CRM by hand",
    "seat_cost": "per seat pricing is too expensive for how little the tool is used",
    "demo": "the rep will book a product demo",
    "involve_finance": "someone from finance will be brought into the next conversation",
    "quote": "the rep will send a price quote",
    "sample_run": "the rep will run a trial on a few sample transcripts",
}


def _describe(values: Sequence[str], hints: Dict[str, str]) -> str:
    parts = []
    for value in values:
        hint = hints.get(value)
        parts.append(value + " (" + hint + ")" if hint else value)
    return "; ".join(parts)


def build_prompt(pains: Sequence[str], steps: Sequence[str],
                 hints: Optional[Dict[str, str]] = None) -> str:
    hints = CATEGORY_HINTS if hints is None else hints
    return (
        "Extract these fields from the sales call transcript below and answer with "
        "one JSON object using exactly these seven keys: pain, competitor, "
        "decision_maker_role, budget_amount, budget_currency, next_step, evidence.\n"
        "Rules:\n"
        "- pain must be exactly one of: " + _describe(pains, hints) + "\n"
        "- next_step must be exactly one of: " + _describe(steps, hints) + "\n"
        "- competitor is the product name as stated in the call.\n"
        "- decision_maker_role is the job title of the person who signs off.\n"
        "- budget_amount is digits only, with no currency symbol or commas.\n"
        "- budget_currency is a three letter code such as USD.\n"
        "- evidence is an object with those exact six field names, mapping each "
        "non-null field to a short verbatim quote copied directly from the transcript, "
        "or null when that field is null.\n"
        "- Use null for anything not stated.\n\nTranscript:\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Score field accuracy of the local model.")
    parser.add_argument("--count", type=int, default=50)
    parser.add_argument("--path", default="data/synthetic/revops_calls.jsonl")
    parser.add_argument("--log", default="data/metering/accuracy_runs.jsonl")
    parser.add_argument("--currency", default="USD")
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--misses", type=int, default=8)
    args = parser.parse_args()

    settings = load_settings()
    everything = read_payloads(Path(args.path))
    prompt = build_prompt(categories_from(everything, "pain"),
                          categories_from(everything, "next_step"))
    payloads = everything[: args.count]
    version = ollama_version(settings)
    log_path = Path(args.log)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        print("warming up the model (not logged)...")
        generate(settings, 'Reply with {"ok": true}', args.timeout)
    except OSError:
        raise SystemExit("Ollama is not reachable at " + settings.ollama_host
                         + ". Start it with: ollama serve")

    rows: List[Dict[str, bool]] = []
    misses: List[str] = []
    total_seconds = Decimal("0")
    for number, payload in enumerate(payloads, start=1):
        redacted = redact_text(payload["text"]).text
        begin = time.perf_counter()
        actual = None
        seconds = None
        try:
            response = generate(settings, prompt + redacted, args.timeout)
            total_ns = response.get("total_duration")
            if total_ns:
                seconds = (Decimal(int(total_ns)) / Decimal(10 ** 9)).quantize(
                    Decimal("0.001"), ROUND_HALF_UP)
            actual = parse_fields(response.get("response", ""))
        except (OSError, ValueError) as error:
            print("task " + str(number) + " failed: " + type(error).__name__)
        if seconds is None:
            seconds = Decimal(str(round(time.perf_counter() - begin, 3)))
        total_seconds += seconds
        scores = score_fields(payload["expected"], actual)
        rows.append(scores)
        for field, ok in scores.items():
            if not ok and len(misses) < args.misses:
                misses.append("task-%03d %s: expected %r, got %r" % (
                    number, field, payload["expected"].get(field),
                    None if actual is None else actual.get(field)))
        record = {
            "task_id": "task-%03d" % number,
            "model": settings.model,
            "hardware_label": settings.hardware_label,
            "ollama_version": version,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "seconds": str(seconds),
            "cost": str(compute_cost(seconds, settings.hourly_rate)),
            "json_valid": actual is not None,
            "scores": scores,
        }
        with log_path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")
        print("task %d: %s s, all_six=%s" % (number, seconds, all(scores.values())))

    print()
    print(render_accuracy(summarize_accuracy(rows)))
    if misses:
        print()
        print("first misses (synthetic data):")
        for line in misses:
            print("  " + line)


if __name__ == "__main__":
    main()
