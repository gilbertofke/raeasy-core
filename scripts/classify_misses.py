"""Re-run the failing tasks of an accuracy log and classify each wrong answer.

A wrong answer counts as "person name" when it matches a name listed for that
call in the dataset labels. Needs `ollama serve` running. Synthetic data only.

Usage (from the repo root):
    PYTHONPATH=src python scripts/classify_misses.py
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from raeasy.accuracy import build_prompt, categories_from, score_fields
from raeasy.leakcheck import read_payloads
from raeasy.meter import generate, parse_fields
from raeasy.redact import redact_text
from raeasy.settings import load_settings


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
    parser.add_argument("--log", default="data/metering/accuracy_heldout.jsonl")
    parser.add_argument("--out", default="docs/evidence/name-miss-classification-heldout-200.txt")
    args = parser.parse_args()

    data_path = Path(args.data)
    payloads = read_payloads(data_path)
    prompt = build_prompt(categories_from(payloads, "pain"), categories_from(payloads, "next_step"))
    settings = load_settings()

    failing = []
    for line in Path(args.log).read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if not all(rec["scores"].values()):
            failing.append(int(rec["task_id"].split("-")[1]))

    lines = [
        "Name-miss classification (synthetic data only)",
        "Git commit: " + git_commit(),
        "Model: " + settings.model,
        "Dataset: " + str(data_path) + ", " + str(len(payloads)) + " calls",
        "Dataset sha256: " + hashlib.sha256(data_path.read_bytes()).hexdigest(),
        "Accuracy log: " + args.log,
        "Failing tasks in original run: " + str(len(failing)),
        "",
    ]
    tally = {}
    passed_now = 0
    name_tasks = set()
    for n in failing:
        p = payloads[n - 1]
        response = generate(settings, prompt + redact_text(p["text"]).text, 300)
        actual = parse_fields(response.get("response", ""))
        scores = score_fields(p["expected"], actual)
        if all(scores.values()):
            passed_now += 1
            lines.append("task %d: passes on re-run" % n)
            continue
        names = set()
        for full in p["labels"]["name"] + p["labels"]["first_name"]:
            names.add(full.lower())
            names.update(full.lower().split())
        for field, ok in scores.items():
            if ok:
                continue
            got = None if actual is None else actual.get(field)
            is_name = got is not None and str(got).lower() in names
            kind = "person name" if is_name else "other"
            if is_name:
                name_tasks.add(n)
            tally[(field, kind)] = tally.get((field, kind), 0) + 1
            lines.append("task %d %s: expected %r, got %r [%s]"
                         % (n, field, p["expected"][field], got, kind))

    lines += ["", "Passed on re-run: " + str(passed_now)]
    for (field, kind), count in sorted(tally.items()):
        lines.append("%-22s %-12s %d" % (field, kind, count))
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
