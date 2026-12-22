# Review Gate & Metering Proof Run (10 Synthetic Calls)

- **Date:** 2026-12-22
- **Git commit:** `f6b5136`
- **Dataset:** `data/synthetic/revops_calls_200_seed7.jsonl` (first 10 records)
- **Dataset sha256:** `d86c00664f4a3d4763610f980a9afcc3ace12996f7c585a758338cc12592045a`
- **Model:** `llama3.2:3b` (temperature=0, seed=42)
- **Hardware label:** `local-dev`
- **Operator rate:** `$0.50/hr` (configured via `RAEASY_HOURLY_RATE=0.50`)
- **Test suite:** `260 passed, 88 subtests passed`

## Measured Results

| Metric | Value |
| :--- | :--- |
| Tasks executed | 10 |
| JSON-valid completions | 10 (100%) |
| `READY` | 0 |
| `NEEDS_REVIEW` | 10 (100% blocked from CRM write) |
| Total cost (estimated) | `$0.021326` |
| Cost per completed task | `$0.002133` |
| Mean seconds per task | `15.36 s` |
| End-to-end tokens/sec | `10.09 tok/s` |

## Review Gate Reason Breakdown
- `UNSUPPORTED_QUOTE`: 4
- `MALFORMED_OUTPUT`: 3
- `INVALID_BUDGET`: 3

## Takeaway
10 of 10 responses from `llama3.2:3b` under the 7-field contract were syntactically valid JSON, yet all 10 failed deterministic evidence, schema, or budget checks and were blocked from downstream CRM persistence.
