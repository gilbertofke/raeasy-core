"""Evidence report for raeasy-core. Standard library only.

Writes one dated markdown report that records what was measured, on which
commit, on which hardware, with which dataset. Synthetic data only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

from raeasy.accuracy import render_accuracy, summarize_accuracy
from raeasy.leakcheck import check_payloads, read_payloads, render
from raeasy.meter import ollama_version, read_records, render_summary, summarize
from raeasy.redact import redact_text
from raeasy.settings import load_settings


def slugify(name: str) -> str:
    cleaned = "".join(ch.lower() if ch.isalnum() else "-" for ch in name.strip())
    while "--" in cleaned:
        cleaned = cleaned.replace("--", "-")
    return cleaned.strip("-") or "report"


def sha256_of(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run(args) -> str:
    try:
        done = subprocess.run(args, capture_output=True, text=True, timeout=300)
    except (OSError, subprocess.TimeoutExpired):
        return "unavailable"
    return (done.stdout + done.stderr).strip()


def render_report(
    name: str,
    facts: Dict[str, str],
    tests_line: str,
    leak_table: str,
    sample_before: str,
    sample_after: str,
    meter_text: Optional[str],
    accuracy_text: Optional[str] = None,
) -> str:
    lines = [
        "# Evidence: " + name,
        "",
        "Measured on synthetic data only. This is not a client result.",
        "",
        "## Context",
        "",
    ]
    for key, value in facts.items():
        lines.append("- " + key + ": " + value)
    lines += ["", "## Tests", "", "```", tests_line, "```", "",
              "## Leak check (personal values surviving redaction)", "", "```", leak_table, "```", "",
              "## Redaction sample (first synthetic call, invented people)", "",
              "Before:", "", "```", sample_before, "```", "",
              "After:", "", "```", sample_after, "```", ""]
    if meter_text:
        lines += ["## Metering summary", "", "```", meter_text, "```", "",
                  "Cost uses the hourly rate shown above. Treat that rate as an assumption "
                  "unless it is described as measured.", ""]
    else:
        lines += ["## Metering summary", "", "No metering log found at the time of this report.", ""]
    if accuracy_text:
        lines += ["## Field accuracy (model answers compared with expected values)", "",
                  "```", accuracy_text, "```", "",
                  "Data is synthetic and template based. The log stores pass or fail per field, "
                  "not the model answers, so a list of misses is not part of this report.", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Write a dated evidence report.")
    parser.add_argument("--name", default="milestone")
    parser.add_argument("--data", default="data/synthetic/revops_calls.jsonl")
    parser.add_argument("--log", default="data/metering/runs.jsonl")
    parser.add_argument("--out", default="docs/evidence")
    parser.add_argument("--accuracy-log", default=None)
    args = parser.parse_args()

    settings = load_settings()
    data_path, log_path = Path(args.data), Path(args.log)
    payloads = read_payloads(data_path)

    test_output = _run([sys.executable, "-m", "pytest", "-q"]).splitlines()
    tests_line = test_output[-1] if test_output else "unavailable"
    dirty = _run(["git", "status", "--short"])
    now = datetime.now(timezone.utc)

    facts = {
        "Created (UTC)": now.strftime("%Y-%m-%d %H:%M"),
        "Git commit": _run(["git", "rev-parse", "--short", "HEAD"])
        + (" (uncommitted changes present)" if dirty else " (clean)"),
        "Python": platform.python_version(),
        "Ollama version": ollama_version(settings),
        "Model": settings.model,
        "Backend": settings.model_backend,
        "Hardware label": settings.hardware_label,
        "Hourly rate used for cost": str(settings.hourly_rate),
        "Dataset": str(data_path) + ", " + str(len(payloads)) + " calls",
        "Dataset sha256": sha256_of(data_path),
    }
    meter_text = None
    if log_path.exists():
        meter_text = render_summary(summarize(read_records(log_path)))
        facts["Metering log sha256"] = sha256_of(log_path)

    accuracy_text = None
    if args.accuracy_log:
        acc_path = Path(args.accuracy_log)
        rows = [json.loads(x)["scores"] for x in acc_path.read_text(encoding="utf-8").splitlines() if x.strip()]
        accuracy_text = render_accuracy(summarize_accuracy(rows))
        facts["Accuracy log"] = str(acc_path)
        facts["Accuracy log sha256"] = sha256_of(acc_path)

    before = payloads[0]["text"] if payloads else ""
    report = render_report(
        args.name, facts, tests_line, render(check_payloads(payloads)),
        before, redact_text(before).text, meter_text, accuracy_text,
    )
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / (now.strftime("%Y-%m-%d-%H%M") + "-" + slugify(args.name) + ".md")
    target.write_text(report, encoding="utf-8", newline="\n")
    print("wrote " + str(target))


if __name__ == "__main__":
    main()
