"""Write an evidence report for one run of the report tool.

Builds N input files from the first N calls of a synthetic dataset, runs
`python -m raeasy.report` on them, measures personal values that survive in the
masked output, and writes one dated markdown report. Synthetic data only.

Refuses to run on a dirty git tree, so the report always names a clean commit.
Set RAEASY_HARDWARE_LABEL so the report carries its hardware.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import subprocess
import sys
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Dict, Iterable, List, Sequence, Tuple

ROOT = Path(__file__).resolve().parents[1]
FILES_LINE = re.compile(r"^Files: (\d+) processed, (\d+) failed", re.MULTILINE)
TOTALS_LINE = re.compile(r"^Totals: (\d+) items masked in ([0-9.]+) seconds", re.MULTILINE)
_TENTH = Decimal("0.1")


def parse_report(text: str) -> Tuple[int, int, int, str]:
    """Return (processed, failed, items masked, seconds as printed)."""
    files = FILES_LINE.search(text)
    totals = TOTALS_LINE.search(text)
    if not files or not totals:
        raise ValueError("report.md lacks the expected Files and Totals lines")
    return int(files.group(1)), int(files.group(2)), int(totals.group(1)), totals.group(2)


def rate(leaked: int, total: int) -> str:
    value = (Decimal(leaked) * 100 / Decimal(total)).quantize(_TENTH, ROUND_HALF_UP)
    return f"{value}%"


def render_table(
    counts: Dict[str, Tuple[int, int]], strict: Sequence[str], report_only: Sequence[str]
) -> str:
    lines = [f"{'label':20} {'total':>6} {'leaked':>7} {'rate':>7}"]
    for label in list(strict) + list(report_only):
        total, leaked = counts.get(label, (0, 0))
        if total == 0:
            continue
        note = "must be 0" if label in strict else "report only"
        lines.append(f"{label:20} {total:6d} {leaked:7d} {rate(leaked, total):>7}  {note}")
    return "\n".join(lines)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(65536), b""):
            digest.update(block)
    return digest.hexdigest()


def as_list(value: object) -> List[str]:
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def git(*args: str) -> str:
    done = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


def fail(message: str) -> None:
    print("error: " + message, file=sys.stderr)
    raise SystemExit(1)


def read_payloads(path: Path) -> List[dict]:
    payloads = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                payloads.append(json.loads(line)["payload"])
    return payloads


def main() -> None:
    parser = argparse.ArgumentParser(description="Write an evidence report for a report-tool run.")
    parser.add_argument("--work", required=True, help="new folder outside the repo; gets in/ and out/")
    parser.add_argument("--data", default="data/synthetic/revops_calls_200_seed7.jsonl")
    parser.add_argument("--count", type=int, default=10)
    parser.add_argument("--out", default="docs/evidence")
    args = parser.parse_args()

    if git("status", "--porcelain"):
        fail("git tree is not clean. Commit the code first, then write the report.")
    hardware = os.environ.get("RAEASY_HARDWARE_LABEL", "").strip()
    if not hardware:
        fail("set RAEASY_HARDWARE_LABEL so the report carries its hardware")

    from raeasy.leakcheck import REPORT_ONLY, STRICT, check_payloads, survives

    work = Path(args.work)
    in_dir, out_dir = work / "in", work / "out"
    for folder in (in_dir, out_dir):
        if folder.exists() and any(folder.iterdir()):
            fail(f"{folder} is not empty. Use a new --work folder.")
        folder.mkdir(parents=True, exist_ok=True)

    data_path = (ROOT / args.data) if not Path(args.data).is_absolute() else Path(args.data)
    payloads = read_payloads(data_path)
    if len(payloads) < args.count:
        fail(f"dataset has {len(payloads)} calls, fewer than --count {args.count}")

    manifest = []
    for number, payload in enumerate(payloads[: args.count], 1):
        target = in_dir / f"call_{number:02d}.txt"
        with open(target, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload["text"] + "\n")
        manifest.append(f"{target.name} {sha256_file(target)}")
    manifest_sha = hashlib.sha256("\n".join(manifest).encode("utf-8")).hexdigest()

    tests = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True
    )
    test_lines = [ln for ln in tests.stdout.splitlines() if ln.strip()]
    if tests.returncode != 0 or not test_lines:
        fail("tests did not pass. No report written.")
    test_summary = test_lines[-1]

    subprocess.run(
        [sys.executable, "-m", "raeasy.report", str(in_dir), str(out_dir), "--synthetic"],
        check=True,
    )
    processed, failed, items, seconds = parse_report(
        (out_dir / "report.md").read_text(encoding="utf-8")
    )
    if failed or processed != args.count:
        fail(f"report tool processed {processed} and failed {failed}. No report written.")

    local: Dict[str, List[int]] = {}
    for number, payload in enumerate(payloads[: args.count], 1):
        masked = (out_dir / f"call_{number:02d}.txt").read_text(encoding="utf-8")
        for label, raw in payload.get("labels", {}).items():
            for value in as_list(raw):
                row = local.setdefault(label, [0, 0])
                row[0] += 1
                if survives(label, value, masked):
                    row[1] += 1
    local_counts = {k: (v[0], v[1]) for k, v in local.items()}
    full_counts = check_payloads(payloads)

    commit = git("rev-parse", "--short", "HEAD")
    now = datetime.now(timezone.utc)
    body = f"""# Evidence: report tool on {args.count} synthetic files

Measured on synthetic data only. This is not a client result.

## Context

- Created (UTC): {now.strftime('%Y-%m-%d %H:%M')}
- Git commit: {commit} (clean)
- Python: {platform.python_version()}
- Platform: {platform.platform()}
- Tool: python -m raeasy.report INPUT OUTPUT --synthetic
- Model: none. The report tool masks without a model.
- Hardware label: {hardware}
- Dataset: {args.data}, first {args.count} of {len(payloads)} calls written as .txt files
- Dataset sha256: {sha256_file(data_path)}
- Input manifest sha256: {manifest_sha}

The manifest is the sha256 of the lines "file sha256" for each input file.

## Tests

```
{test_summary}
```

## Run (measured on synthetic data)

- Files: {processed} processed, {failed} failed
- Items masked: {items}
- Masking time: {seconds} seconds in total. Redaction only, no model involved.
- Cost: not recorded. The report tool measures masking time only.

## Leak check, these {args.count} files (measured on synthetic data)

```
{render_table(local_counts, STRICT, REPORT_ONLY)}
```

## Leak check, all {len(payloads)} calls (measured on synthetic data)

```
{render_table(full_counts, STRICT, REPORT_ONLY)}
```

## Limits

- {args.count} files are too few to estimate a rate. Quote the all-calls table.
- Structured values come from this project's own generator. Zero survivors
  means the rules catch these formats, not that real-world formats are covered.
- Names are masked only after a cue phrase (ADR 1). Name rows are report only.
- The hardware label was supplied by the operator and is not in the report
  tool's own output.
"""
    out_folder = ROOT / args.out
    out_folder.mkdir(parents=True, exist_ok=True)
    target = out_folder / f"{now.strftime('%Y-%m-%d-%H%M')}-report-tool-{args.count}-files.md"
    if target.exists():
        fail(f"{target} already exists. Never edit an old report.")
    target.write_text(body, encoding="utf-8", newline="\n")
    print("wrote", target)


if __name__ == "__main__":
    main()
