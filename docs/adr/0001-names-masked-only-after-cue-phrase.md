# ADR 1: Names are masked only after a cue phrase, and name masking is not claimed

Date: 2026-12-14
Status: Accepted. The name-masking design is partly superseded by ADR 3. The Presidio comparison below is still to be run.

All figures were measured on synthetic, template-based data. They are not
client results.

## Context

The redaction engine masks structured identifiers with pattern rules: emails,
phone numbers, SSNs, UK National Insurance numbers, cards (Luhn checked),
IBANs and dates of birth given with a cue. Person names are different. A name
has no fixed pattern, so the engine masks a name only after a cue phrase such
as "this is" or "I am", and then masks later mentions of the same name.

A colleague mentioned without a cue phrase is never masked.

## Decision

1. Keep the rule-based engine. Do not claim name masking in any public
   material until a measured comparison supports it.
2. Describe structured masking only as "0 survivors across N synthetic
   examples", with N shown. Zero survivors is not a zero rate.
3. Quote 80.5% as the field extraction figure, not 90%.
4. Compare against Presidio, time-boxed, using the misses below as the target.

## Evidence

Name survival after redaction:

| Set | Names surviving | First names surviving |
|---|---|---|
| 50 calls (used while building the rules) | 28.0% | 29.3% |
| 200 calls, seed 7 (rules never tuned on it) | 179 of 600 (29.8%) | 190 of 600 (31.7%) |

The rate is stable across both sets.

Field extraction on the 200-call held-out set, local model llama3.2:3b with
category definitions in the prompt:

| Field | Correct |
|---|---|
| pain | 200 of 200 (100.0%) |
| competitor | 194 of 200 (97.0%) |
| decision_maker_role | 168 of 200 (84.0%) |
| budget_amount | 196 of 200 (98.0%) |
| budget_currency | 200 of 200 (100.0%) |
| next_step | 200 of 200 (100.0%) |
| all six correct | 161 of 200 (80.5%) |

The category definitions were written after reading misses on the 50-call
set, where the same prompt scored 90.0% (45 of 50). That 90% is a development
result. The 80.5% is the figure to quote. Pain and next step stayed at 100%
on fresh data, so the definitions generalized.

## What caused the failures

All 39 failing tasks were re-run through the same prompt. None passed on
re-run, so the original results reproduced.

- 37 of the 39 failing tasks include a wrong answer that is a person's name
  from the same call. That is 32 wrong answers on decision_maker_role and 6
  on competitor (task 3 has both). These are colleague names introduced
  without a cue phrase, so the engine never masked them and the model
  returned them as the answer.
- The other 2 failing tasks (128 and 197) failed on budget_amount only.
- 4 tasks in total have a wrong budget_amount (128, 150, 158, 197). Two of
  them (150, 158) also have a name miss. The budget misses are model
  misreads, for example 78000 returned as 24600. The redacted transcript
  showed the full amount, and the scorer compares numbers, so neither is the
  cause. They are spread across currencies and amount sizes, and the cause is
  unknown. This was not enough cases to look for a pattern.

A "person name" wrong answer means the answer matched a name listed for that
call in the dataset labels. That match is strict, so it cannot overcount.

## Limits

- The data is synthetic and template-based. Real calls will have different
  name patterns, so the 29.8% survival rate may be higher or lower there.
- The accuracy log stores only pass or fail per field, not the model's
  answers. The cause analysis above needed a re-run of each failing task.
- Projection, not a measurement: if names were masked and nothing else
  changed, the ceiling on this set would be 196 of 200 (98.0%). Masking
  changes the text, so the model could answer differently.
- The 37-of-39 figure is computed by scripts/classify_misses.py from the logged
  wrong answers of the run (docs/evidence/heldout-200-rerun-console.txt), with no
  model involved. Its output is docs/evidence/name-miss-classification-heldout-200.txt.
- A full second run of the 200 calls reproduced the first exactly: 161 of 200 all
  six correct, with 0 tasks changing result and 0 field results differing. The
  log is data/metering/accuracy_heldout_rerun.jsonl.

## Consequences

- Structured identifiers can be described with the measured zero-survivor
  counts. Names cannot be described as masked.
- Field extraction should not be offered as an accurate service without
  either a name fix or a human review step.
- Next: run the Presidio comparison
  against the 38 wrong answers (32 role, 6 competitor) and report whether it
  closes the gap. Install it inside the project virtual environment only.
