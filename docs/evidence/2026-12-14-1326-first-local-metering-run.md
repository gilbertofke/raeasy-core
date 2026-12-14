# Evidence: first local metering run

Measured on synthetic data only. This is not a client result.

## Context

- Created (UTC): 2026-12-14 13:26
- Git commit: d4e7e79 (clean)
- Python: 3.12.10
- Ollama version: 0.40.22-rc1
- Model: llama3.2:3b
- Backend: cpu
- Hardware label: Intel i7-1185G7, 16 GB RAM, CPU only
- Hourly rate used for cost: 0.50
- Dataset: data\synthetic\revops_calls.jsonl, 50 calls
- Dataset sha256: fcdbbd2a158c0ad943eb9ee0d589d78d4c434416eb71d5c037a6ea347e35d4de
- Metering log sha256: 4c06cd9211513ea7c8b92d6e6904cbf8dbbaeee5ef861bbe8dae5a8780d61417

## Tests

```
75 passed, 30 subtests passed in 0.60s
```

## Leak check (personal values surviving redaction)

```
label                 total  leaked  rate
email                    50       0    0.0%  must be 0
phone                    24       0    0.0%  must be 0
phone_spoken              6       0    0.0%  must be 0
ssn                       7       0    0.0%  must be 0
national_insurance        7       0    0.0%  must be 0
card                      3       0    0.0%  must be 0
iban                      9       0    0.0%  must be 0
date_of_birth             7       0    0.0%  must be 0
name                    150      42   28.0%  report only
first_name              150      44   29.3%  report only
```

## Redaction sample (first synthetic call, invented people)

Before:

```
Rep: Hi, this is Henrik Moreau, thanks for making time today.
Prospect: Hi Henrik, I'm Sarah Novak, VP of Sales at Larkspur Software.
Rep: Great to meet you, Sarah. What made you reply?
Prospect: Honestly, managers cannot see why deals slip because the notes are patchy.
Rep: Are you using anything for call notes today?
Prospect: We tried CallPilot but it did not stick.
Prospect: We have set aside about $35,000 for this.
Prospect: Rohan Brennan signs off on anything like this, so Rohan should join the next call.
Prospect: You can email me at sarah.novak@larkspursoftware.example.
Prospect: My direct line is +1 415 555 0138.
Rep: Let's book a demo on Thursday.
```

After:

```
Rep: Hi, this is [PERSON], thanks for making time today.
Prospect: Hi [PERSON], I'm [PERSON], VP of Sales at Larkspur Software.
Rep: Great to meet you, [PERSON]. What made you reply?
Prospect: Honestly, managers cannot see why deals slip because the notes are patchy.
Rep: Are you using anything for call notes today?
Prospect: We tried CallPilot but it did not stick.
Prospect: We have set aside about $35,000 for this.
Prospect: Rohan Brennan signs off on anything like this, so Rohan should join the next call.
Prospect: You can email me at [EMAIL].
Prospect: My direct line is [PHONE].
Rep: Let's book a demo on Thursday.
```

## Metering summary

```
tasks                         10
completed                     10
failed                        0
total_cost                    0.006562
cost_per_completed_task       0.000656
seconds_per_task              4.73
end_to_end_tokens_per_second  12.95
```

Cost uses the hourly rate shown above. Treat that rate as an assumption unless it is described as measured.
