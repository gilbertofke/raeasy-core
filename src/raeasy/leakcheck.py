"""Leak check. Standard library only.

For every personal value listed in an event's labels, checks whether it survives
in the redacted text. Structured identifiers must show zero survivors. Names and
spoken digits are reported but not enforced, because they are known gaps.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

from raeasy.redact import DEFAULT_ENGINE, Engine

STRICT = ("email", "phone", "phone_spoken", "ssn", "national_insurance", "card", "iban", "date_of_birth")
REPORT_ONLY = ("name", "first_name")
WORD_LABELS = {"name", "first_name"}


def _as_list(value: object) -> List[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def survives(label: str, value: str, text: str) -> bool:
    if label in WORD_LABELS:
        return re.search(r"(?<!\w)" + re.escape(value) + r"(?!\w)", text) is not None
    return value in text


def check_payloads(
    payloads: Iterable[dict], engine: Optional[Engine] = None
) -> Dict[str, Tuple[int, int]]:
    """Return {label: (total, leaked)}."""
    engine = engine or DEFAULT_ENGINE
    totals: Dict[str, int] = {}
    leaks: Dict[str, int] = {}
    for payload in payloads:
        redacted = engine.redact(payload["text"]).text
        for label, raw in payload.get("labels", {}).items():
            for value in _as_list(raw):
                totals[label] = totals.get(label, 0) + 1
                if survives(label, value, redacted):
                    leaks[label] = leaks.get(label, 0) + 1
    return {label: (totals[label], leaks.get(label, 0)) for label in totals}


def read_payloads(path: Path) -> List[dict]:
    payloads = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            payloads.append(json.loads(line)["payload"])
    return payloads


def render(report: Dict[str, Tuple[int, int]]) -> str:
    rows = ["label                 total  leaked  rate"]
    for label in list(STRICT) + list(REPORT_ONLY):
        if label in report:
            total, leaked = report[label]
            kind = "must be 0" if label in STRICT else "report only"
            rows.append("%-20s %6d %7d  %5.1f%%  %s" % (label, total, leaked, 100.0 * leaked / total, kind))
    return "\n".join(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Count personal values that survive redaction.")
    parser.add_argument("path", nargs="?", default="data/synthetic/revops_calls.jsonl")
    args = parser.parse_args()
    report = check_payloads(read_payloads(Path(args.path)))
    print(render(report))
    failed = [label for label in STRICT if report.get(label, (0, 0))[1] > 0]
    if failed:
        raise SystemExit("leaks in: " + ", ".join(failed))


if __name__ == "__main__":
    main()
