"""Pair rule: a listed first name followed by a capitalised word is a PERSON.

The recognizer needs the word after the name, which a RegexRecognizer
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


class ListedNameRecognizer:
    """Masks 'First Last' when First is a listed name with enough births."""

    label = "PERSON"

    def __init__(self, counts: Dict[str, int], min_count: int = 500) -> None:
        self._names = {n for n, c in counts.items() if c >= min_count}

    def find(self, text: str) -> Iterable[Match]:
        tokens = list(_TOKEN.finditer(text))
        i = 0
        while i + 1 < len(tokens):
            first, second = tokens[i], tokens[i + 1]
            adjacent = text[first.end():second.start()] == " "
            if (
                adjacent
                and first.group().lower() in self._names
                and second.group().lower() not in _VETO
            ):
                yield Match(first.start(), second.end(), self.label)
                i += 2
            else:
                i += 1
