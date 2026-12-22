"""Deterministic review gate for structured model output."""

from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass
from typing import Any

from .currency_codes import SUPPORTED_CURRENCIES
from .redact import redact_text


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
INVALID_BUDGET = "INVALID_BUDGET"
PII_LEAK = "PII_LEAK"


@dataclass(frozen=True)
class ReviewResult:
    status: str
    reason_codes: tuple[str, ...]


def evaluate_review(raw_output: str, transcript: str) -> ReviewResult:
    """Validate output structure, evidence quotes, and budget fields."""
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

    amount = data["budget_amount"]
    currency = data["budget_currency"]

    if (amount is None) != (currency is None):
        return ReviewResult(NEEDS_REVIEW, (INVALID_BUDGET,))

    if amount is not None:
        if currency not in SUPPORTED_CURRENCIES:
            return ReviewResult(NEEDS_REVIEW, (INVALID_BUDGET,))

        if re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", amount) is None:
            return ReviewResult(NEEDS_REVIEW, (INVALID_BUDGET,))

        try:
            parsed_amount = Decimal(amount)
        except InvalidOperation:
            return ReviewResult(NEEDS_REVIEW, (INVALID_BUDGET,))

        if not parsed_amount.is_finite() or parsed_amount <= Decimal("0"):
            return ReviewResult(NEEDS_REVIEW, (INVALID_BUDGET,))

    for field in REQUIRED_FIELDS:
        for candidate in (data[field], evidence[field]):
            if candidate is not None and any(redact_text(candidate).counts.values()):
                return ReviewResult(NEEDS_REVIEW, (PII_LEAK,))

    return ReviewResult(READY, ())
