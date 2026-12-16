"""Fail if marketplace or sales-process wording enters the public tree.

This repository describes the tool, not how it is sold or delivered.
That material belongs in the private repository. The terms are built from
fragments so this file does not match its own search.
"""
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SELF = Path(__file__).resolve()

TERMS = [
    "fiver" + "r",
    "up" + "work",
    "free" + "lancer",
    r"\bgi" + r"gs?\b",
    "delivery" + "-checklist",
]
PATTERN = re.compile("|".join(TERMS), re.IGNORECASE)


def _tracked_files():
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=ROOT, capture_output=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return [ROOT / p for p in out.decode("utf-8").split("\0") if p]


def test_no_marketplace_terms_in_tracked_files():
    hits = []
    for path in _tracked_files():
        if path.resolve() == SELF or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue
        text = data.decode("utf-8", errors="ignore")
        for n, line in enumerate(text.splitlines(), 1):
            if PATTERN.search(line):
                hits.append(f"{path.relative_to(ROOT)}:{n}")
    assert not hits, "marketplace or gig wording in the public tree: " + ", ".join(hits)
