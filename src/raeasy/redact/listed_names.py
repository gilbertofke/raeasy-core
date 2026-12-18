"""Listed-name rules: pair rule and cue-gated lone-name rule.

The recognizer needs the words around a name, which a RegexRecognizer
validator cannot see, so it is its own small class. The engine only needs
a `label` attribute and a `find(text)` method.
"""
import re
from typing import Dict, Iterable

from .engine import Match

_WORD = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:['’-][^\W\d_]+)*"
_TOKEN = re.compile(r"(?<![\w'’-])" + _WORD + r"(?![\w'’-])")

_ORG_WORDS = {
    "logistics", "systems", "solutions", "technologies", "partners", "group",
    "labs", "corp", "inc", "ltd", "llc", "limited", "consulting", "holdings",
    "industries", "services", "software",
    "media", "health", "healthcare", "energy", "capital", "bank", "financial",
    "networks", "digital", "analytics", "ventures", "global", "motors", "foods",
    "pharma", "insurance", "airlines", "entertainment", "robotics",
    "therapeutics",
}
_ROLE_WORDS = {
    "director", "manager", "officer", "head", "vp", "lead", "president",
    "chief", "founder",
}
_DATE_WORDS = {
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
    "sunday", "january", "february", "march", "april", "may", "june", "july",
    "august", "september", "october", "november", "december",
}
_VETO = _ORG_WORDS | _ROLE_WORDS | _DATE_WORDS

# Ordinary words that are also listed names (from the transcripts), plus
# the date words. Blocked as lone names only. "is" is deliberately not a cue.
_LONE_GUARD = {"can", "will", "seven", "my", "de", "la"} | _DATE_WORDS

_CUE = re.compile(
    r"\s+(?:from|and I|said|says|replied|asked|called|mentioned|confirmed"
    r"|emailed|joined|wrote|agreed)\b"
    r"|,\s+(?:the |our |their |my )?(?:director|manager|officer|head|vp"
    r"|lead|president|chief|founder|cto|ceo|cfo)\b",
    re.IGNORECASE,
)


class ListedNameRecognizer:
    """Masks listed names: 'First Last' pairs, and cue-gated lone names."""

    label = "PERSON"

    def __init__(self, counts: Dict[str, int], min_count: int = 500,
                 lone_min_count: int = 2000) -> None:
        self._pair = {n for n, c in counts.items() if c >= min_count}
        self._lone = {n for n, c in counts.items()
                      if c >= lone_min_count and n not in _LONE_GUARD}

    def find(self, text: str) -> Iterable[Match]:
        tokens = list(_TOKEN.finditer(text))
        i = 0
        while i < len(tokens):
            first = tokens[i]
            low = first.group().lower()
            if i + 1 < len(tokens):
                second = tokens[i + 1]
                if (text[first.end():second.start()] == " "
                        and low in self._pair
                        and second.group().lower() not in _VETO):
                    yield Match(first.start(), second.end(), self.label)
                    i += 2
                    continue
            if low in self._lone and _CUE.match(text, first.end()):
                yield Match(first.start(), first.end(), self.label)
            i += 1


# Public name for the alias stop list used when the pack is wired.
AMBIGUOUS_WORDS = frozenset(_LONE_GUARD)


def load_counts(path: str) -> Dict[str, int]:
    """Read a 'name<TAB>count' file. Malformed lines are skipped."""
    counts: Dict[str, int] = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\r\n").split("\t")
            if len(parts) != 2:
                continue
            try:
                counts[parts[0].strip().lower()] = int(parts[1])
            except ValueError:
                continue
    return counts
