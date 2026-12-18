import json

import pytest

from raeasy.review import evaluate_review


FIELDS = (
    "pain",
    "competitor",
    "decision_maker_role",
    "budget_amount",
    "budget_currency",
    "next_step",
)


def structurally_valid_output():
    fields = {
        "pain": "seat_cost",
        "competitor": "Orbitly",
        "decision_maker_role": "CFO",
        "budget_amount": "50000",
        "budget_currency": "USD",
        "next_step": "demo",
    }

    return {
        **fields,
        "evidence": {
            field: "We have set aside about $50,000 for this."
            if field in ("budget_amount", "budget_currency")
            else None
            for field in FIELDS
        },
    }


@pytest.mark.parametrize(
    "raw_output",
    [
        '{"pain": "seat_cost"',
        "this is not JSON",
        "",
    ],
)
def test_invalid_json_requires_review(raw_output):
    result = evaluate_review(
        raw_output,
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes


def test_json_array_requires_review():
    result = evaluate_review(
        json.dumps(["pain", "competitor"]),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes


def test_missing_extraction_field_requires_review():
    output = structurally_valid_output()
    del output["competitor"]

    result = evaluate_review(
        json.dumps(output),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MISSING_FIELD" in result.reason_codes


def test_missing_evidence_mapping_requires_review():
    output = structurally_valid_output()
    del output["evidence"]

    result = evaluate_review(
        json.dumps(output),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes


def test_evidence_must_contain_all_six_entries():
    output = structurally_valid_output()
    del output["evidence"]["pain"]

    result = evaluate_review(
        json.dumps(output),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes


def test_unexpected_top_level_key_requires_review():
    output = structurally_valid_output()
    output["confidence"] = 0.85

    result = evaluate_review(
        json.dumps(output),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes


def test_non_string_evidence_requires_review():
    output = structurally_valid_output()
    output["evidence"]["pain"] = 123

    result = evaluate_review(
        json.dumps(output),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes


def test_non_string_extraction_value_requires_review():
    output = structurally_valid_output()
    output["pain"] = ["seat_cost"]

    result = evaluate_review(
        json.dumps(output),
        "A redacted transcript.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "MALFORMED_OUTPUT" in result.reason_codes
