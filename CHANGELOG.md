# Changelog

All notable changes to `raeasy-core` are documented in this file.

## - 2026-12-22

### Added
- Deterministic pre-model PII redaction engine (`raeasy.redact`) covering emails, phone numbers, spoken digits, SSNs, UK National Insurance numbers, Luhn-checked cards, mod-97 IBANs, cue-prefixed dates of birth, and cue-gated person names.
- Seven-field extraction contract (`pain`, `competitor`, `decision_maker_role`, `budget_amount`, `budget_currency`, `next_step`, `evidence`) with verbatim transcript quote verification.
- Deterministic Review Gate (`raeasy.review.evaluate_review`) enforcing schema integrity, exact evidence substring checks, canonical `Decimal` budget amounts, ISO 4217 transaction currencies, and post-model PII leak checks.
- FastAPI endpoint (`POST /events`, `POST /redact`) with CRM write protection that blocks `NEEDS_REVIEW` records from downstream persistence.
- `Decimal`-based cost and latency metering (`raeasy.meter`) persisting `review_status` and `reason_codes` without logging raw text.
- Clean-machine `Dockerfile`, operator runbook (`docs/runbook.md`), privacy note (`docs/privacy-note.md`), and dated benchmark evidence (`docs/evidence/`).
