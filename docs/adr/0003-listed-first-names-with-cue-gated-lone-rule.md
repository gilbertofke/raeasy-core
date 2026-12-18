# ADR 3: Listed first names, a cue-gated lone-name rule, and the list as a required input

Date: 2026-12-18
Status: Accepted. Partly supersedes ADR 1 (the name-masking design). ADR 1's
extraction figures and failure analysis still describe the engine without a list.

All figures were measured on synthetic data or on invented sentences. They are
not client results.

## Context

ADR 1 found that names introduced without a cue phrase were never masked, and
that 37 of the 39 failed extraction tasks involved such a name. This ADR records
the rules added to address that, what they measured, and what they do not cover.

## Decision

1. Add `ListedNameRecognizer`. A first name with 500 or more US births
   (1950 to 2025) followed by a capitalised word is masked as a pair. A listed
   name on its own needs 2,000 or more births and a cue after it: a speech verb,
   "from", "and I", or a comma plus a role.
2. Veto the pair when the second word is an organisation, role or date word
   (65 words: 37 organisation, 9 role, 19 day and month names), so "Marlow Media" and "Jordan Systems" are not people.
3. Leave "is" and "will" out of the cues on purpose. "Mark will review it" is a
   person, but "Will the team use it" is not, and the first version favours
   not masking ordinary words.
4. Add `alias_stop` to the engine so ambiguous words (can, will, seven, my, de,
   la, days, months) are not propagated as aliases after a name is masked.
5. The name list is a required input. It is read from the file named by
   `RAEASY_FIRST_NAMES`. With the variable unset or the file missing, the engine
   behaves exactly as in ADR 1. The list is not in the repository.
6. No public claim of name masking beyond the figures and limits below.

## Evidence

Names surviving redaction, before the list and after:

| Set | Kind | Before | After |
|---|---|---|---|
| Generator seed 7, 600 names | development data | 179 (29.8%) | 9 (1.5%) |
| Generator seed 11, 600 names | development data | 171 (28.5%) | 10 (1.7%) |
| 25 invented sentences, 23 names | held-out, now spent | 23 of 23 | 9 of 23 |
| 27 hand-written sentences | used to design the rules | 27 of 27 | 5 of 27 |

Protected phrases wrongly masked on the held-out sentences: 0 of 27. Audit of
the listed-name rules on the 400 generator calls: 1,160 masks, all words labelled
names, after the 14 company masks ("Marlow Media" and similar) were vetoed.
Structured identifiers: 0 survivors on every run. Suite: 168 tests, passing with
and without the list.

The held-out sentences were run twice against the same design, so they are spent.
Seeds 7 and 11 were audited and the organisation vetoes came from that audit, so
both are development data for these rules. ADR 1 called seed 7 untuned. That
no longer holds for this design.

## What still leaks

- All 19 remaining generator name leaks are one surname, "de la Cruz". A
  lowercase particle stops the pair rule. The held-out sentence "Joost van den
  Berg" fails the same way.
- Names absent from the US list leak completely (Joost, Hiroshi, Tunde and
  Thandiwe on the held-out sentences). The list is built from US births, so
  protection is uneven across name origins. Names common in East Africa are
  untested.
- Lone names without a listed cue: after "is" or "will", after an adverb, before
  a comma, or after a cue that precedes the name ("copy Beatriz").
- Lone names between 500 and 2,000 births. The generator cannot show whether the
  cutoff is right: it gave identical results at 500, 1,000 and 2,000.

These are recorded as tests that currently pass because the names leak, so fixing
one fails a test on purpose.

## What was not measured

- Extraction accuracy with the list loaded. ADR 1's 80.5% was measured without
  it. Whether decision_maker_role and competitor improve is the test that matters
  and has not been run.
- Any real call or real client data.
- Presidio, which ADR 1 asked to compare.

## Next

Write a fresh held-out set (names from a wider range of origins, particle
surnames, company traps) and record one baseline before changing any rule. Then
extend the pair rule to accept lowercase particles. Re-run the extraction
measurement with the list loaded before quoting any accuracy gain.

Evidence: docs/evidence/2026-12-18-1418-report-tool-10-files.md
