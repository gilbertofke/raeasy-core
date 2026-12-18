# Evidence: report tool on 10 synthetic files

Measured on synthetic data only. This is not a client result.

## Context

- Created (UTC): 2026-12-18 14:18
- Git commit: b8a3e5a (clean)
- Python: 3.12.10
- Platform: Windows-11-10.0.26300-SP0
- Tool: python -m raeasy.report INPUT OUTPUT --synthetic
- Model: none. The report tool masks without a model.
- Hardware label: Intel i7-1185G7, 16 GB RAM, CPU only
- Name list: loaded via RAEASY_FIRST_NAMES (US first names by births, 1950 to 2025, 16,613 names, kept outside the repo). Lone names need 2,000 or more births, pairs 500 or more. The 16 Dec report ran without a list.
- Dataset: data/synthetic/revops_calls_200_seed7.jsonl, first 10 of 200 calls written as .txt files
- Dataset sha256: d86c00664f4a3d4763610f980a9afcc3ace12996f7c585a758338cc12592045a
- Input manifest sha256: 97ffb199a7259d240afd0d01439df3a552c83658fab11a893dc0e2add26c3ddc

The manifest is the sha256 of the lines "file sha256" for each input file.

## Tests

```
168 passed, 1 warning, 88 subtests passed in 0.93s
```

## Run (measured on synthetic data)

- Files: 10 processed, 0 failed
- Items masked: 80
- Masking time: 0.0083 seconds in total. Redaction only, no model involved.
- Cost: not recorded. The report tool measures masking time only.

## Leak check, these 10 files (measured on synthetic data)

```
label                 total  leaked    rate
email                    10       0    0.0%  must be 0
phone                     5       0    0.0%  must be 0
phone_spoken              1       0    0.0%  must be 0
ssn                       1       0    0.0%  must be 0
national_insurance        2       0    0.0%  must be 0
card                      1       0    0.0%  must be 0
date_of_birth             2       0    0.0%  must be 0
name                     30       1    3.3%  report only
first_name               30       1    3.3%  report only
```

## Leak check, all 200 calls (measured on synthetic data)

```
label                 total  leaked    rate
email                   200       0    0.0%  must be 0
phone                    99       0    0.0%  must be 0
phone_spoken             21       0    0.0%  must be 0
ssn                      27       0    0.0%  must be 0
national_insurance       27       0    0.0%  must be 0
card                     13       0    0.0%  must be 0
iban                     39       0    0.0%  must be 0
date_of_birth            27       0    0.0%  must be 0
name                    600       9    1.5%  report only
first_name              600      11    1.8%  report only
```

## Limits

- 10 files are too few to estimate a rate. Quote the all-calls table.
- Structured values come from this project's own generator. Zero survivors
  means the rules catch these formats, not that real-world formats are covered.
- Names are masked by three rules: the earlier cue rules, a pair rule for a listed
  first name plus a capitalised word, and a lone-name rule that needs a cue.
  Name rows are report only. The list is a required input: without it the
  engine behaves as on 16 Dec (name leaks 179 of 600 on this dataset).
- The 1.5% name leak is development data, not an estimate for real calls. The
  generator draws common US names, and all 9 name leaks here are one surname,
  "de la Cruz": a lowercase particle stops the pair rule. The same surname
  accounts for all 10 on seed 11.
- On 25 invented held-out sentences, 9 of 23 names still leak, including names
  absent from the US list. Names common in East Africa are untested.
- The hardware label was supplied by the operator and is not in the report
  tool's own output.
