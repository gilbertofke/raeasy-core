# Evidence: held-out accuracy 200 calls

Measured on synthetic data only. This is not a client result.

## Context

- Created (UTC): 2026-12-14 14:36
- Git commit: ca36155 (clean)
- Python: 3.12.10
- Ollama version: 0.40.22-rc1
- Model: llama3.2:3b
- Backend: cpu
- Hardware label: Intel i7-1185G7, 16 GB RAM, CPU only
- Hourly rate used for cost: 0.50
- Dataset: data\synthetic\revops_calls_200_seed7.jsonl, 200 calls
- Dataset sha256: d86c00664f4a3d4763610f980a9afcc3ace12996f7c585a758338cc12592045a
- Accuracy log: data\metering\accuracy_heldout.jsonl
- Accuracy log sha256: 29cfc121884945ab17ff77a13cbe42a785a6400e59a3ea68d5024039410ca216

## Tests

```
90 passed, 34 subtests passed in 0.18s
```

## Leak check (personal values surviving redaction)

```
label                 total  leaked  rate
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

## Redaction sample (first synthetic call, invented people)

Before:

```
Rep: Hi, this is Fatima Hughes, thanks for making time today.
Prospect: Hi Fatima, I'm Yuki Schneider, Head of Revenue Operations at Tidewater Logistics.
Rep: Great to meet you, Yuki. What made you reply?
Prospect: Honestly, our reps spend hours retyping call notes into the CRM.
Rep: Are you using anything for call notes today?
Prospect: We tried CallPilot but it did not stick.
Prospect: We have set aside about $119,000 for this.
Prospect: Priya Larsen signs off on anything like this, so Priya should join the next call.
Prospect: You can email me at yuki.schneider@tidewaterlogistics.example.
Prospect: My direct line is +1 415 555 0131.
Rep: Let's send a written quote by Friday.
```

After:

```
Rep: Hi, this is [PERSON], thanks for making time today.
Prospect: Hi [PERSON], I'm [PERSON], Head of Revenue Operations at Tidewater Logistics.
Rep: Great to meet you, [PERSON]. What made you reply?
Prospect: Honestly, our reps spend hours retyping call notes into the CRM.
Rep: Are you using anything for call notes today?
Prospect: We tried CallPilot but it did not stick.
Prospect: We have set aside about $119,000 for this.
Prospect: Priya Larsen signs off on anything like this, so Priya should join the next call.
Prospect: You can email me at [EMAIL].
Prospect: My direct line is [PHONE].
Rep: Let's send a written quote by Friday.
```

## Metering summary

No metering log found at the time of this report.

## Field accuracy (model answers compared with expected values)

```
tasks                   200
pain                    200 of 200 (100.0%)
competitor              194 of 200 (97.0%)
decision_maker_role     168 of 200 (84.0%)
budget_amount           196 of 200 (98.0%)
budget_currency         200 of 200 (100.0%)
next_step               200 of 200 (100.0%)
all_six_correct         161 of 200 (80.5%)
```

Data is synthetic and template based. The log stores pass or fail per field, not the model answers, so a list of misses is not part of this report.
