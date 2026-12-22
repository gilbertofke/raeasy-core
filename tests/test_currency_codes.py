from raeasy.currency_codes import (
    EXCLUDED_CODES,
    POLICY_VERSION,
    SOURCE_PUBLISHED,
    SOURCE_URL,
    SUPPORTED_CURRENCIES,
)


def test_currency_catalogue_has_expected_provenance():
    assert SOURCE_URL.endswith("/list-one.xml")
    assert SOURCE_PUBLISHED == "2026-09-17"
    assert POLICY_VERSION == "1"


def test_currency_catalogue_has_expected_policy_size():
    assert len(SUPPORTED_CURRENCIES) == 155
    assert len(EXCLUDED_CODES) == 23
    assert SUPPORTED_CURRENCIES.isdisjoint(EXCLUDED_CODES)


def test_supported_currency_codes_are_canonical():
    assert all(
        len(code) == 3 and code.isascii() and code.isupper()
        for code in SUPPORTED_CURRENCIES
    )


def test_excluded_currency_codes_are_canonical():
    assert all(
        len(code) == 3 and code.isascii() and code.isupper()
        for code in EXCLUDED_CODES
    )


def test_key_transaction_currencies_are_supported():
    assert {"KES", "USD", "EUR", "GBP", "AUD", "JPY"} <= SUPPORTED_CURRENCIES


def test_special_purpose_codes_are_excluded():
    assert {"XAG", "XAU", "XPD", "XPT", "XDR", "XXX"} <= EXCLUDED_CODES
