# Privacy & Data Handling Note (`raeasy-core` v0.1.0)

## Architectural Controls
1. **Local Execution:** All masking, model inference (via local Ollama), and deterministic validation execute locally without sending transcripts to third-party cloud LLM APIs.
2. **Pre-Model Redaction:** Incoming text is passed through `raeasy.redact.redact_text` before prompt assembly. Structured identifiers (emails, phone numbers, spoken phone numbers, SSNs, UK National Insurance numbers, Luhn-verified cards, mod-97 IBANs, cue-prefixed dates of birth) and cue-matched person names are replaced with placeholders (`[EMAIL]`, `[PHONE]`, `[PERSON]`, etc.).
3. **Post-Model Review Gate:** Every model response is checked by `raeasy.review.evaluate_review`:
   - Outputs containing unmasked PII (`PII_LEAK`), unverified quotes (`UNSUPPORTED_QUOTE`), non-canonical budgets/currencies (`INVALID_BUDGET`), or malformed structure (`MALFORMED_OUTPUT` / `MISSING_FIELD`) are marked `NEEDS_REVIEW` and blocked from downstream CRM persistence.
4. **No Raw Text in Logs:** Metering logs (`MeterRecord`) store task IDs, token counts, duration, `Decimal` cost estimates, `review_status`, and `reason_codes`—never raw transcript text or extracted field values.

## Known Limits & Scope Boundaries
- Person names without cue phrases or external first-name lists (`RAEASY_FIRST_NAMES`) may survive redaction.
- All benchmark figures in `docs/evidence/` were measured on synthetic RevOps transcripts.
- This repository makes **no legal or regulatory compliance certification** (including GDPR, HIPAA, or KDPA). Operators must validate deployment controls against their own legal requirements.
