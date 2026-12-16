# ADR 2: Money and time use Decimal, and the model does no arithmetic

Date: 2026-12-16
Status: Proposed

## Context

The metering code records seconds and cost for each task and summarizes cost
per completed task. The cost of a local task is seconds / 3600 * hourly rate.
The hourly rate is set by the operator and defaults to 0, so the cost is an
estimate of machine time, not a bill.

## Decision

1. Money, time and percentage maths uses Decimal, not floats.
2. The model never does arithmetic. Totals, costs and percentages are computed
   in code from the logged values.
3. Seconds come from the server's total_duration (nanoseconds), converted to
   seconds and rounded half-up to 3 decimal places. If the server gives no
   duration, wall-clock time is used.
4. Cost is seconds * hourly rate / 3600, rounded half-up to 6 decimal places.
   The per-task cost average and the total cost use the same precision.
5. Per-task seconds and tokens per second are rounded half-up to 2 decimal
   places.
6. Accuracy percentages are rounded half-up to 1 decimal place.
7. Run log records store seconds and cost as strings and read them back
   through Decimal, so a log round-trips with no float drift.
8. "Completed" means the model returned valid JSON with every required field.
   It does not mean the values are correct. Accuracy is scored separately.
9. A quoted timing or cost carries its hardware label. With an hourly rate of
   0 the cost is recorded as 0, and the tool prints a note when the rate or
   the hardware label is not set.

## Rationale

Binary floats cannot represent most decimal fractions exactly, so sums of
small costs can drift and a logged number can differ from the one recomputed
later. Decimal with explicit rounding keeps every figure reproducible from
the log.

## Evidence

- Introduced in commit 7cec43b, with tests in tests/test_meter.py.
- First local metering run, 2026-12-14: 50 synthetic calls, llama3.2:3b,
  CPU only, hourly rate 0.50, with the hardware label and checksums recorded
  in docs/evidence.

## Limits

- The cost is rate times time. It is only as good as the rate the operator sets.
- Precision differs by measurement. Model timings use 3 decimal places and the
  report tool's wall-clock timings use 4, because masking takes milliseconds.
- One fallback path in the accuracy runner rounds a float with round() before
  converting it to Decimal. The other paths quantize. This is a known
  inconsistency, not a decision.
- The report tool measures masking time only. It records no cost and no
  hardware label.

## Consequences

- A cost figure can be recomputed from the log and matched exactly.
- Any new money or time field must use Decimal and be stored as a string.
- Quoted timings must state the hardware and whether a model was involved.
