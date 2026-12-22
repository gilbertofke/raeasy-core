"""Deterministic review gate for structured model output."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


REQUIRED_FIELDS = (
    "pain",
    "competitor",
    "decision_maker_role",
    "budget_amount",
    "budget_currency",
    "next_step",
)

REQUIRED_KEYS = frozenset((*REQUIRED_FIELDS, "evidence"))

READY = "READY"
NEEDS_REVIEW = "NEEDS_REVIEW"

MALFORMED_OUTPUT = "MALFORMED_OUTPUT"
MISSING_FIELD = "MISSING_FIELD"
UNSUPPORTED_QUOTE = "UNSUPPORTED_QUOTE"


@dataclass(frozen=True)
class ReviewResult:
    status: str
    reason_codes: tuple[str, ...]


def evaluate_review(raw_output: str, transcript: str) -> ReviewResult:
    """Validate the JSON structure of a model response.

    This initial implementation checks structure only. Value validation,
    evidence matching and PII detection are separate review stages.
    """
    try:
        data: Any = json.loads(raw_output)
    except (TypeError, ValueError):
        return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

    if not isinstance(data, dict):
        return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

    if any(field not in data for field in REQUIRED_FIELDS):
        return ReviewResult(NEEDS_REVIEW, (MISSING_FIELD,))

    if set(data) != REQUIRED_KEYS:
        return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

    evidence = data["evidence"]

    if not isinstance(evidence, dict):
        return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

    if set(evidence) != set(REQUIRED_FIELDS):
        return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

    for field in REQUIRED_FIELDS:
        value = data[field]
        quote = evidence[field]

        if value is not None and not isinstance(value, str):
            return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

        if quote is not None and not isinstance(quote, str):
            return ReviewResult(NEEDS_REVIEW, (MALFORMED_OUTPUT,))

        if (value is None) != (quote is None):
            return ReviewResult(NEEDS_REVIEW, (UNSUPPORTED_QUOTE,))

        if quote is not None and not quote.strip():
            return ReviewResult(NEEDS_REVIEW, (UNSUPPORTED_QUOTE,))

        if quote is not None and quote not in transcript:
            return ReviewResult(NEEDS_REVIEW, (UNSUPPORTED_QUOTE,))

    return ReviewResult(READY, ())
