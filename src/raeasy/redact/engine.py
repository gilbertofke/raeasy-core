"""Redaction engine. Standard library only.

The engine knows nothing about countries or formats. Recognizers do.
It collects matches, resolves overlaps, swaps in placeholders and keeps
only counts, never the original values.

Name propagation: when a label listed in `propagate` is found once, every
later mention of the same value, or of any word inside it, is masked too.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Protocol, Sequence

from raeasy.contracts import Event, EventType, new_event

_TITLES = {"dr", "mr", "mrs", "ms", "mx", "prof"}


@dataclass(frozen=True)
class Match:
    start: int
    end: int
    label: str


class Recognizer(Protocol):
    def find(self, text: str) -> Iterable[Match]: ...


class RegexRecognizer:
    """A regex plus an optional check that must pass before a match counts."""

    def __init__(
        self,
        label: str,
        pattern: str,
        group: int = 0,
        validator: Optional[Callable[[str], bool]] = None,
    ) -> None:
        self.label = label
        self._pattern = re.compile(pattern)
        self._group = group
        self._validator = validator

    def find(self, text: str) -> Iterable[Match]:
        for found in self._pattern.finditer(text):
            value = found.group(self._group)
            if value is None:
                continue
            if self._validator is not None and not self._validator(value):
                continue
            yield Match(found.start(self._group), found.end(self._group), self.label)


@dataclass(frozen=True)
class RedactionResult:
    text: str
    counts: Dict[str, int]


def _resolve(spans: List[Match]) -> List[Match]:
    # Earliest start first, longest first when two start together.
    # sort is stable, so earlier entries win exact ties.
    ordered = sorted(spans, key=lambda m: (m.start, -(m.end - m.start)))
    kept: List[Match] = []
    last_end = -1
    for span in ordered:
        if span.start >= last_end:
            kept.append(span)
            last_end = span.end
    return kept


class Engine:
    """Runs recognizers in order. When two matches tie, the earlier recognizer wins."""

    def __init__(
        self,
        recognizers: Sequence[Recognizer],
        propagate: Sequence[str] = ("PERSON",),
        alias_stop: Sequence[str] = (),
    ) -> None:
        self._recognizers = tuple(recognizers)
        self._propagate = frozenset(propagate)
        self._alias_stop = frozenset(w.lower() for w in alias_stop)

    def _aliases(self, text: str, kept: List[Match]) -> List[Match]:
        values = set()
        for span in kept:
            if span.label not in self._propagate:
                continue
            value = text[span.start:span.end].strip()
            if value:
                values.add((span.label, value))
            for token in value.split():
                word = token.strip(".,;:")
                if len(word) >= 3 and word.lower() not in _TITLES and word.lower() not in self._alias_stop:
                    values.add((span.label, word))
        extra: List[Match] = []
        for label, value in values:
            pattern = re.compile(r"(?<!\w)" + re.escape(value) + r"(?!\w)")
            for found in pattern.finditer(text):
                extra.append(Match(found.start(), found.end(), label))
        return extra

    def redact(self, text: str) -> RedactionResult:
        spans: List[Match] = []
        for recognizer in self._recognizers:
            spans.extend(recognizer.find(text))
        kept = _resolve(spans)

        extra = self._aliases(text, kept)
        if extra:
            kept = _resolve(kept + extra)

        counts: Dict[str, int] = {}
        parts: List[str] = []
        cursor = 0
        for span in kept:
            parts.append(text[cursor:span.start])
            parts.append("[" + span.label + "]")
            counts[span.label] = counts.get(span.label, 0) + 1
            cursor = span.end
        parts.append(text[cursor:])
        return RedactionResult(text="".join(parts), counts=counts)


def scrub_event(event: Event, engine: Optional[Engine] = None) -> Event:
    """Turn a message.received event into a message.scrubbed event."""
    if event.event_type is not EventType.MESSAGE_RECEIVED:
        raise ValueError("only message.received events can be scrubbed")
    raw = event.payload.get("text")
    if not isinstance(raw, str):
        raise ValueError("payload must contain a text string")
    if engine is None:
        from raeasy.redact import DEFAULT_ENGINE
        engine = DEFAULT_ENGINE
    result = engine.redact(raw)
    return new_event(
        EventType.MESSAGE_SCRUBBED,
        tenant_id=event.tenant_id,
        source="raeasy.redact",
        payload={
            "text": result.text,
            "redactions": result.counts,
            "source_event_id": event.event_id,
        },
    )
