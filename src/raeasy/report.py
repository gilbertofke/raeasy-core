"""Per-file redaction report for raeasy-core. Standard library only.

Masks every .txt file in a folder, writes the masked copies and one
report.md, and can delete the input files once the output exists.
The default report holds masked text only. Original excerpts appear only
with --show-original.

Usage (repo root):
    python -m raeasy.report INPUT_DIR OUTPUT_DIR [--synthetic]
        [--show-original] [--delete-inputs]
"""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from raeasy.redact import redact_text

_QUANT = Decimal("0.0001")

LIMITS = (
    'Person names are masked only when introduced with a cue phrase such as '
    '"this is" or "I am". Other mentions of a name can pass through.',
    "Structured identifiers (emails, phone numbers, ID numbers, cards, IBANs) "
    "are matched by pattern rules. Read the excerpts below to check what was removed.",
    "No compliance claim is made, including for GDPR or HIPAA.",
)


def _excerpt(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + " [...]"


def _indent(text: str) -> str:
    lines = text.splitlines() or [""]
    return "\n".join("    " + line for line in lines)


def process_folder(input_dir, output_dir, excerpt_chars: int = 3000) -> List[Dict[str, Any]]:
    source = Path(input_dir)
    target = Path(output_dir)
    if not source.is_dir():
        raise ValueError("input folder does not exist: " + str(source))
    if source.resolve() == target.resolve():
        raise ValueError("output folder must differ from the input folder")
    paths = sorted(p for p in source.iterdir()
                   if p.is_file() and p.suffix.lower() == ".txt")
    if not paths:
        raise ValueError("no .txt files found in " + str(source))
    target.mkdir(parents=True, exist_ok=True)

    files: List[Dict[str, Any]] = []
    for path in paths:
        entry: Dict[str, Any] = {"name": path.name, "path": path, "error": None}
        try:
            original = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            entry["error"] = type(error).__name__
            files.append(entry)
            continue
        begin = time.perf_counter()
        result = redact_text(original)
        seconds = Decimal(str(time.perf_counter() - begin)).quantize(_QUANT, ROUND_HALF_UP)
        (target / path.name).write_text(result.text, encoding="utf-8", newline="\n")
        entry.update({
            "characters": len(original),
            "counts": dict(result.counts),
            "total": sum(result.counts.values()),
            "seconds": seconds,
            "masked_excerpt": _excerpt(result.text, excerpt_chars),
            "original_excerpt": _excerpt(original, excerpt_chars),
        })
        files.append(entry)
    return files


def render_report(files: Sequence[Dict[str, Any]], synthetic: bool,
                  show_original: bool, generated_at: str) -> str:
    done = [f for f in files if f["error"] is None]
    total_items = sum(f["total"] for f in done)
    total_seconds = sum((f["seconds"] for f in done), Decimal("0"))
    label_totals: Dict[str, int] = {}
    for f in done:
        for label, n in f["counts"].items():
            label_totals[label] = label_totals.get(label, 0) + n

    lines = [
        "# Redaction report",
        "",
        "Generated: " + generated_at,
        "Data: " + ("synthetic test files." if synthetic else "files supplied for this run."),
        "Files: %d processed, %d failed." % (len(done), len(files) - len(done)),
    ]
    if show_original:
        lines += ["", "This report contains original text. Do not commit it or send it on."]
    lines += ["", "## Limits", ""]
    lines += ["- " + text for text in LIMITS]
    lines += ["", "## Per file", "",
              "| File | Characters | Items masked | Labels | Seconds |",
              "|---|---|---|---|---|"]
    for f in files:
        name = f["name"].replace("|", "\\|")
        if f["error"]:
            lines.append("| %s | not processed (%s) | | | |" % (name, f["error"]))
            continue
        labels = ", ".join("%s %d" % (k, v) for k, v in sorted(f["counts"].items())) or "none"
        lines.append("| %s | %d | %d | %s | %s |" % (
            name, f["characters"], f["total"], labels, f["seconds"]))
    lines += ["", "Totals: %d items masked in %s seconds. This is redaction time only; "
              "no model is involved." % (total_items, total_seconds)]
    if label_totals:
        lines += ["", "| Label | Items masked |", "|---|---|"]
        for label, n in sorted(label_totals.items()):
            lines.append("| %s | %d |" % (label, n))
    lines += ["", "## Excerpts", ""]
    for f in done:
        lines += ["### " + f["name"], "", "Masked:", "", _indent(f["masked_excerpt"]), ""]
        if show_original:
            lines += ["Original:", "", _indent(f["original_excerpt"]), ""]
    return "\n".join(lines) + "\n"


def remove_inputs(files: Sequence[Dict[str, Any]]) -> int:
    """Delete the input files, but only if every file was processed."""
    if any(f["error"] for f in files):
        return 0
    count = 0
    for f in files:
        f["path"].unlink()
        count += 1
    return count


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Mask a folder of .txt files and write a report.")
    parser.add_argument("input_dir")
    parser.add_argument("output_dir")
    parser.add_argument("--synthetic", action="store_true",
                        help="label the data as synthetic in the report")
    parser.add_argument("--show-original", action="store_true",
                        help="include original text excerpts in the report")
    parser.add_argument("--delete-inputs", action="store_true",
                        help="delete the input files after the output and report are written")
    parser.add_argument("--excerpt-chars", type=int, default=3000)
    args = parser.parse_args(argv)

    try:
        files = process_folder(args.input_dir, args.output_dir, args.excerpt_chars)
    except ValueError as error:
        print("error: " + str(error), file=sys.stderr)
        return 2
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    report = render_report(files, args.synthetic, args.show_original, generated)
    report_path = Path(args.output_dir) / "report.md"
    report_path.write_text(report, encoding="utf-8", newline="\n")
    failed = [f for f in files if f["error"]]
    print("wrote %s (%d processed, %d failed)" % (report_path, len(files) - len(failed), len(failed)))
    if args.delete_inputs:
        if failed:
            print("inputs NOT deleted: %d file(s) failed" % len(failed))
        else:
            print("deleted %d input file(s)" % remove_inputs(files))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
