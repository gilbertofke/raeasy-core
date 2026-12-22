"""Metering for raeasy-core. Standard library only.

Records tokens, seconds and cost for each task, and summarizes cost per
completed task. All money and time maths uses Decimal. The model never
does arithmetic.

Cost of a local task = seconds / 3600 * hourly_rate (from settings).
"completed" means the model returned valid JSON with every required field.
It does not mean the values are correct.
"""

from __future__ import annotations

import argparse
import json
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

from raeasy.leakcheck import read_payloads
from raeasy.redact import redact_text
from raeasy.review import NEEDS_REVIEW, ReviewResult, evaluate_review
from raeasy.settings import Settings, load_settings

REQUIRED_FIELDS = (
    "pain", "competitor", "decision_maker_role",
    "budget_amount", "budget_currency", "next_step",
)
PROMPT = (
    "Extract these fields from the sales call transcript below and answer with "
    "one JSON object using exactly these seven keys: pain, competitor, "
    "decision_maker_role, budget_amount, budget_currency, next_step, evidence. "
    "evidence must map each of the six fields to a verbatim quote from the transcript "
    "or null when the field is null. Use null for anything not stated.\n\nTranscript:\n"
)
_SIX = Decimal("0.000001")
_MILLI = Decimal("0.001")
_CENT = Decimal("0.01")


@dataclass(frozen=True)
class MeterRecord:
    task_id: str
    tenant_id: str
    started_at: str
    model: str
    backend: str
    hardware_label: str
    ollama_version: str
    prompt_tokens: int
    completion_tokens: int
    seconds: Decimal
    cost: Decimal
    currency: str
    completed: bool
    review_status: str = "READY"
    reason_codes: tuple[str, ...] = ()

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        data["seconds"] = str(self.seconds)
        data["cost"] = str(self.cost)
        data["reason_codes"] = list(self.reason_codes)
        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MeterRecord":
        fixed = dict(data)
        fixed["seconds"] = Decimal(str(data["seconds"]))
        fixed["cost"] = Decimal(str(data["cost"]))
        fixed["review_status"] = str(data.get("review_status", "READY"))
        fixed["reason_codes"] = tuple(data.get("reason_codes", ()))
        return cls(**fixed)


def compute_cost(seconds: Decimal, hourly_rate: Decimal) -> Decimal:
    return (seconds * hourly_rate / Decimal(3600)).quantize(_SIX, ROUND_HALF_UP)


def parse_fields(text: str) -> Optional[Dict[str, Any]]:
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if any(key not in data for key in REQUIRED_FIELDS):
        return None
    return data


def append_record(path: Path, record: MeterRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record.to_dict(), sort_keys=True) + "\n")


def read_records(path: Path) -> List[MeterRecord]:
    records: List[MeterRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(MeterRecord.from_dict(json.loads(line)))
    return records


def summarize(records: Iterable[MeterRecord]) -> Dict[str, Any]:
    items = list(records)
    done = [r for r in items if r.completed]
    total_cost = sum((r.cost for r in items), Decimal("0"))
    total_seconds = sum((r.seconds for r in items), Decimal("0"))
    out_tokens = sum(r.completion_tokens for r in items)
    per_done = None
    if done:
        per_done = (total_cost / len(done)).quantize(_SIX, ROUND_HALF_UP)
    seconds_per_task = None
    if items:
        seconds_per_task = (total_seconds / len(items)).quantize(_CENT, ROUND_HALF_UP)
    tokens_per_second = None
    if total_seconds > 0:
        tokens_per_second = (Decimal(out_tokens) / total_seconds).quantize(_CENT, ROUND_HALF_UP)
    return {
        "tasks": len(items),
        "completed": len(done),
        "failed": len(items) - len(done),
        "total_cost": total_cost.quantize(_SIX, ROUND_HALF_UP),
        "cost_per_completed_task": per_done,
        "seconds_per_task": seconds_per_task,
        "end_to_end_tokens_per_second": tokens_per_second,
    }


def render_summary(summary: Dict[str, Any]) -> str:
    return "\n".join(key.ljust(30) + str(value) for key, value in summary.items())


def _post_json(url: str, body: Dict[str, Any], timeout: int) -> Dict[str, Any]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def ollama_version(settings: Settings) -> str:
    try:
        with urllib.request.urlopen(settings.ollama_host + "/api/version", timeout=10) as response:
            return str(json.loads(response.read().decode("utf-8")).get("version", "unknown"))
    except (OSError, ValueError):
        return "unknown"


def generate(settings: Settings, prompt: str, timeout: int) -> Dict[str, Any]:
    body = {
        "model": settings.model,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "seed": settings.seed},
    }
    return _post_json(settings.ollama_host + "/api/generate", body, timeout)


def run(settings: Settings, payloads: List[dict], log_path: Path,
        currency: str, timeout: int) -> List[MeterRecord]:
    version = ollama_version(settings)
    print("warming up the model (not logged)...")
    generate(settings, 'Reply with {"ok": true}', timeout)
    records: List[MeterRecord] = []
    for number, payload in enumerate(payloads, start=1):
        redacted = redact_text(payload["text"]).text
        started = datetime.now(timezone.utc).isoformat()
        begin = time.perf_counter()
        prompt_tokens = 0
        completion_tokens = 0
        completed = False
        raw_output: Optional[str] = None
        seconds: Optional[Decimal] = None
        try:
            response = generate(settings, PROMPT + redacted, timeout)
            prompt_tokens = int(response.get("prompt_eval_count", 0))
            completion_tokens = int(response.get("eval_count", 0))
            total_ns = response.get("total_duration")
            if total_ns:
                seconds = (Decimal(int(total_ns)) / Decimal(10 ** 9)).quantize(_MILLI, ROUND_HALF_UP)
            raw_output = response.get("response", "")
            completed = parse_fields(raw_output) is not None
        except (OSError, ValueError) as error:
            print("task " + str(number) + " failed: " + type(error).__name__)
        if seconds is None:
            seconds = Decimal(str(round(time.perf_counter() - begin, 3)))
        review = (
            evaluate_review(raw_output, redacted)
            if raw_output is not None
            else ReviewResult(NEEDS_REVIEW, ("MODEL_ERROR",))
        )
        record = MeterRecord(
            task_id="task-%03d" % number,
            tenant_id="demo-revops",
            started_at=started,
            model=settings.model,
            backend=settings.model_backend,
            hardware_label=settings.hardware_label,
            ollama_version=version,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            seconds=seconds,
            cost=compute_cost(seconds, settings.hourly_rate),
            currency=currency,
            completed=completed,
            review_status=review.status,
            reason_codes=review.reason_codes,
        )
        append_record(log_path, record)
        records.append(record)
        print("task %d: %s s, %d tokens out, completed=%s"
              % (number, seconds, completion_tokens, completed))
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Time the local model on redacted synthetic calls.")
    parser.add_argument("--count", type=int, default=5)
    parser.add_argument("--path", default="data/synthetic/revops_calls.jsonl")
    parser.add_argument("--log", default="data/metering/runs.jsonl")
    parser.add_argument("--currency", default="USD")
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()

    settings = load_settings()
    if settings.hourly_rate == 0:
        print("note: RAEASY_HOURLY_RATE is 0, so every cost will read 0")
    if settings.hardware_label == "unlabelled":
        print("note: set RAEASY_HARDWARE_LABEL so the numbers carry their hardware")
    payloads = read_payloads(Path(args.path))[: args.count]
    try:
        records = run(settings, payloads, Path(args.log), args.currency, args.timeout)
    except OSError:
        raise SystemExit("Ollama is not reachable at " + settings.ollama_host
                         + ". Start it with: ollama serve")
    print()
    print(render_summary(summarize(records)))


if __name__ == "__main__":
    main()
