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


def test_non_null_value_requires_evidence():
    output = structurally_valid_output()
    output["evidence"]["pain"] = None

    result = evaluate_review(
        json.dumps(output),
        "The customer needs to reduce seat costs.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "UNSUPPORTED_QUOTE" in result.reason_codes


def test_null_value_requires_null_evidence():
    output = structurally_valid_output()
    output["pain"] = None
    output["evidence"]["pain"] = "The customer needs to reduce seat costs."

    result = evaluate_review(
        json.dumps(output),
        "The customer needs to reduce seat costs.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "UNSUPPORTED_QUOTE" in result.reason_codes


def test_evidence_quote_must_appear_verbatim_in_transcript():
    output = structurally_valid_output()
    output["pain"] = "seat_cost"
    output["evidence"]["pain"] = "We need to reduce operating costs."

    result = evaluate_review(
        json.dumps(output),
        "The customer needs to reduce seat costs.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "UNSUPPORTED_QUOTE" in result.reason_codes


def test_evidence_quote_must_not_match_only_by_case():
    output = structurally_valid_output()
    output["pain"] = "seat_cost"
    output["evidence"]["pain"] = "THE CUSTOMER NEEDS TO REDUCE SEAT COSTS."

    result = evaluate_review(
        json.dumps(output),
        "The customer needs to reduce seat costs.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "UNSUPPORTED_QUOTE" in result.reason_codes


def test_exact_evidence_quotes_allow_ready_result():
    output = structurally_valid_output()
    transcript = (
        "The customer needs to reduce seat costs. "
        "They have set aside about $50,000 for this."
    )

    output["pain"] = "seat_cost"
    output["competitor"] = None
    output["decision_maker_role"] = None
    output["next_step"] = None

    output["evidence"] = {
        "pain": "The customer needs to reduce seat costs.",
        "competitor": None,
        "decision_maker_role": None,
        "budget_amount": "They have set aside about $50,000 for this.",
        "budget_currency": "They have set aside about $50,000 for this.",
        "next_step": None,
    }

    result = evaluate_review(json.dumps(output), transcript)

    assert result.status == "READY"
    assert result.reason_codes == ()


@pytest.mark.parametrize("quote", ["", "   ", "\t"])
def test_empty_or_whitespace_evidence_requires_review(quote):
    output = structurally_valid_output()
    output["pain"] = "seat_cost"
    output["competitor"] = None
    output["decision_maker_role"] = None
    output["budget_amount"] = None
    output["budget_currency"] = None
    output["next_step"] = None

    output["evidence"] = {
        field: None for field in FIELDS
    }
    output["evidence"]["pain"] = quote

    result = evaluate_review(
        json.dumps(output),
        f"The customer needs to reduce seat costs.{quote}END",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "UNSUPPORTED_QUOTE" in result.reason_codes


def make_budget_test_output():
    output = structurally_valid_output()

    for field in ("pain", "competitor", "decision_maker_role", "next_step"):
        output[field] = None
        output["evidence"][field] = None

    return output


@pytest.mark.parametrize(
    "amount",
    ["0", "-1", "-500.25", "NaN", "Infinity", "-Infinity", "abc", ""],
)
def test_invalid_budget_amount_requires_review(amount):
    output = make_budget_test_output()
    output["budget_amount"] = amount

    result = evaluate_review(
        json.dumps(output),
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "INVALID_BUDGET" in result.reason_codes


@pytest.mark.parametrize("amount", ["1", "50000", "50000.25", "0.01"])
def test_positive_finite_budget_amount_is_valid(amount):
    output = make_budget_test_output()
    output["budget_amount"] = amount

    result = evaluate_review(
        json.dumps(output),
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "READY"
    assert result.reason_codes == ()


@pytest.mark.parametrize(
    ("amount", "currency"),
    [
        ("50000", None),
        (None, "USD"),
    ],
)
def test_incomplete_budget_pair_requires_review(amount, currency):
    output = make_budget_test_output()
    output["budget_amount"] = amount
    output["budget_currency"] = currency
    output["evidence"]["budget_amount"] = (
        "We have set aside about $50,000 for this."
        if amount is not None
        else None
    )
    output["evidence"]["budget_currency"] = (
        "We have set aside about $50,000 for this."
        if currency is not None
        else None
    )

    result = evaluate_review(
        json.dumps(output),
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "INVALID_BUDGET" in result.reason_codes


@pytest.mark.parametrize(
    "amount",
    [" 50000", "50000 ", "50_000", "50,000", "5e4", "+50000", ".50", "50000."],
)
def test_noncanonical_budget_amount_requires_review(amount):
    output = make_budget_test_output()
    output["budget_amount"] = amount

    result = evaluate_review(
        json.dumps(output),
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "INVALID_BUDGET" in result.reason_codes


@pytest.mark.parametrize(
    "currency",
    [
        "KES", "USD", "EUR", "GBP", "AUD", "JPY",
        "XAF", "XCD", "XCG", "XOF", "XPF", "ZWG",
    ],
)
def test_supported_transaction_currency_is_valid(currency):
    output = make_budget_test_output()
    output["budget_currency"] = currency

    result = evaluate_review(
        json.dumps(output),
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "READY"
    assert result.reason_codes == ()


@pytest.mark.parametrize(
    "currency",
    [
        "BOV", "CHE", "CHW", "CLF", "COU", "MXV",
        "USN", "UYI", "UYW", "XAD",
        "XAG", "XAU", "XPD", "XPT",
        "XBA", "XBB", "XBC", "XBD",
        "XDR", "XSU", "XUA", "XTS", "XXX",
        "BGN", "ABC", "usd", " USD ", "",
    ],
)
def test_unsupported_transaction_currency_requires_review(currency):
    output = make_budget_test_output()
    output["budget_currency"] = currency

    result = evaluate_review(
        json.dumps(output),
        "We have set aside about $50,000 for this.",
    )

    assert result.status == "NEEDS_REVIEW"
    assert "INVALID_BUDGET" in result.reason_codes


@pytest.mark.parametrize(
    "pii_sample",
    [
        "alice@example.com",
        "+254712345678",
        "GB82WEST12345698765432",
        "Hi, this is Jane Doe",
    ],
)
def test_unmasked_pii_in_extracted_value_requires_review(pii_sample):
    output = make_budget_test_output()
    output["next_step"] = f"Follow up with {pii_sample}"
    output["evidence"]["next_step"] = f"Let's follow up with {pii_sample}."
    transcript = (
        "We have set aside about $50,000 for this. "
        f"Let's follow up with {pii_sample}."
    )

    result = evaluate_review(json.dumps(output), transcript)

    assert result.status == "NEEDS_REVIEW"
    assert "PII_LEAK" in result.reason_codes


def test_masked_placeholders_pass_pii_review():
    output = make_budget_test_output()
    output["next_step"] = "Email [EMAIL] by Friday"
    output["evidence"]["next_step"] = "You can email [EMAIL] by Friday."
    transcript = (
        "We have set aside about $50,000 for this. "
        "You can email [EMAIL] by Friday."
    )

    result = evaluate_review(json.dumps(output), transcript)

    assert result.status == "READY"
    assert result.reason_codes == ()
