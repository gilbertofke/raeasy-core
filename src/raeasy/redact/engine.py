"""Redaction engine. Standard library only.

The engine knows nothing about countries or formats. Recognizers do.
It collects matches, resolves overlaps, swaps in placeholders and keeps
only counts, never the original values.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Dict, Iterable, List, Optional, Protocol, Sequence

from raeasy.contracts import Event, EventType, new_event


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


class Engine:
    """Runs recognizers in order. When two matches tie, the earlier recognizer wins."""

    def __init__(self, recognizers: Sequence[Recognizer]) -> None:
        self._recognizers = tuple(recognizers)

    def redact(self, text: str) -> RedactionResult:
        spans: List[Match] = []
        for recognizer in self._recognizers:
            spans.extend(recognizer.find(text))
        # Earliest start first, longest first when two start together.
        # sort is stable, so recognizer order breaks exact ties.
        spans.sort(key=lambda m: (m.start, -(m.end - m.start)))

        kept: List[Match] = []
        last_end = -1
        for span in spans:
            if span.start >= last_end:
                kept.append(span)
                last_end = span.end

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
