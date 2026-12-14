"""Classify the wrong answers of a held-out accuracy run, no model needed.

Reads the miss list from the console file of the run and checks each wrong
role or competitor answer against the dataset's own name labels.
Synthetic data only.

Usage (repo root):
    PYTHONPATH=src python scripts/classify_misses.py
"""

import argparse
import ast
import hashlib
import re
import subprocess
from pathlib import Path

from raeasy.leakcheck import read_payloads

PATTERN = re.compile(r"^  task-(\d+) (\w+): expected (.+), got (.+)$")


def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                             capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--short"],
                               capture_output=True, text=True, check=True).stdout.strip()
        return out + (" (uncommitted changes present)" if dirty else " (clean)")
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data/synthetic/revops_calls_200_seed7.jsonl")
    parser.add_argument("--console", default="docs/evidence/heldout-200-rerun-console.txt")
    parser.add_argument("--out", default="docs/evidence/name-miss-classification-heldout-200.txt")
    args = parser.parse_args()

    data_path = Path(args.data)
    payloads = read_payloads(data_path)
    tally = {}
    failing = set()
    name_tasks = set()
    for line in Path(args.console).read_text(encoding="utf-8").splitlines():
        m = PATTERN.match(line)
        if not m:
            continue
        n, field, got = int(m[1]), m[2], ast.literal_eval(m[4])
        failing.add(n)
        names = set()
        for full in payloads[n - 1]["labels"]["name"] + payloads[n - 1]["labels"]["first_name"]:
            names.add(full.lower())
            names.update(full.lower().split())
        kind = "person name" if got is not None and str(got).lower() in names else "other"
        if kind == "person name":
            name_tasks.add(n)
        tally[(field, kind)] = tally.get((field, kind), 0) + 1

    lines = [
        "Name-miss classification (synthetic data only)",
        "Git commit: " + git_commit(),
        "Dataset: " + str(data_path) + ", " + str(len(payloads)) + " calls",
        "Dataset sha256: " + hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "Miss list: " + args.console,
        "Method: reads the logged wrong answers; no model is run.",
        "",
    ]
    for (field, kind), count in sorted(tally.items()):
        lines.append("%-22s %-12s %d" % (field, kind, count))
    lines.append("Failing tasks: %d" % len(failing))
    lines.append("Tasks with at least one person-name wrong answer: %d of %d failing"
                 % (len(name_tasks), len(failing)))
    text = "\n".join(lines) + "\n"
    print(text)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8")
    print("wrote " + str(out))


if __name__ == "__main__":
    main()
