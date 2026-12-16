# Evidence: report tool on 10 synthetic files

Measured on synthetic data only. This is not a client result.

## Context

- Created (UTC): 2026-12-16 14:24
- Git commit: b94572b (clean)
- Python: 3.12.10
- Platform: Windows-11-10.0.26300-SP0
- Tool: python -m raeasy.report INPUT OUTPUT --synthetic
- Model: none. The report tool masks without a model.
- Hardware label: Intel i7-1185G7, 16 GB RAM, CPU only
- Dataset: data/synthetic/revops_calls_200_seed7.jsonl, first 10 of 200 calls written as .txt files
- Dataset sha256: d86c00664f4a3d4763610f980a9afcc3ace12996f7c585a758338cc12592045a
- Input manifest sha256: 97ffb199a7259d240afd0d01439df3a552c83658fab11a893dc0e2add26c3ddc

The manifest is the sha256 of the lines "file sha256" for each input file.

## Tests

```
107 passed, 1 warning, 34 subtests passed in 0.80s
```

## Run (measured on synthetic data)

- Files: 10 processed, 0 failed
- Items masked: 63
- Masking time: 0.0053 seconds in total. Redaction only, no model involved.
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
name                     30       9   30.0%  report only
first_name               30      10   33.3%  report only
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
name                    600     179   29.8%  report only
first_name              600     190   31.7%  report only
```

## Limits

- 10 files are too few to estimate a rate. Quote the all-calls table.
- Structured values come from this project's own generator. Zero survivors
  means the rules catch these formats, not that real-world formats are covered.
- Names are masked only after a cue phrase (ADR 1). Name rows are report only.
- The hardware label was supplied by the operator and is not in the report
  tool's own output.
