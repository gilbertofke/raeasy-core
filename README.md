# raeasy-core

[![Version](https://img.shields.io/badge/version-0.1.0-blue.svg)](CHANGELOG.md) [![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml) [![License](https://img.shields.io/badge/license-Apache--2.0-green.svg)](LICENSE)

Deterministic controls around local AI extraction: pre-model PII masking, verbatim quote verification, Review Gate validation, and Decimal cost metering.
any model sees it, and recording what each AI call costs.

**Release `v0.1.0` (Alpha):** Core extraction, deterministic redaction, Review Gate, and metering are implemented and verified (`260 passed, 88 subtests passed`).

All figures below were measured on synthetic data. They are not client results.

## Architecture

![raeasy-core v0.1.0 architecture](docs/assets/architecture.jpeg)

## What it does

- Masks structured identifiers (emails, phone numbers, national ID numbers,
  cards, IBANs, dates of birth given with a cue) before any model runs.
- Extracts six business fields plus verbatim `evidence` quotes from a sales call transcript with a local model.
- Evaluates every model output through a deterministic Review Gate (`READY` vs. `NEEDS_REVIEW`) before writing to the mock CRM file.
- Records tokens and seconds per task in a JSONL log, with Decimal arithmetic.
- Exposes this as one HTTP endpoint that writes to a mock CRM file.

## Install

Python 3.10 or newer. From the repo root, in a virtual environment:

    pip install -e ".[api,dev]"

The core uses only the standard library. The `api` extra adds FastAPI and
uvicorn. The `dev` extra adds httpx, which the endpoint tests need.

## Run the tests

    python -m pytest -q

## Run the endpoint

Start Ollama first (`ollama serve`) with the model in `RAEASY_MODEL`
(default `llama3.2:3b`). Then, bound to localhost only:

    python -c "import uvicorn; from raeasy.api import create_app; uvicorn.run(create_app(), host='127.0.0.1', port=8000)"

`POST /events` takes one `message.received` event whose `payload.text` is the
transcript. The text is redacted first. Only the redacted text reaches the
model. The response holds `message.scrubbed`, `agent.responded` and
`metric.recorded` events. The extracted fields go to `data/crm/mock_crm.jsonl`
and the timing record to `data/metering/api_log.jsonl`. Both are git-ignored.

Set `RAEASY_HARDWARE_LABEL` before any run whose timings you intend to quote.
`RAEASY_HOURLY_RATE` defaults to 0, so cost is recorded as 0 until you set a
rate.

## Redact a folder of files

Masks every .txt file in a folder, writes the masked copies to an output folder,
and writes report.md there:

    python -m raeasy.report INPUT_DIR OUTPUT_DIR --synthetic

Pass --synthetic only when the files are synthetic. The report lists the limits,
a per-file table (items masked per label and redaction seconds) and the masked
text of each file (the first 3000 characters by default), so you can check what
was removed and what was not. Original text stays out of the report unless you
pass --show-original. The flag --delete-inputs removes the input files after the
output and report are written, and removes nothing if any file failed. See
docs/handling-input-files.md.

## Redaction API

POST /redact takes {"text": "..."} and returns the masked text, the items
masked per label and the redaction seconds. It calls no model and stores nothing.
Person names are masked only after a cue phrase such as "this is" or "I am".

## Evidence

Dated reports are in `docs/evidence/`. Each records the git commit, dataset
hash, hardware label and test results behind its numbers.

## Measured results and limits

- Structured identifiers: on a held-out set of 200 synthetic calls, no
  structured label survived redaction (0 survivors across 200 emails, 99
  phone numbers, 21 spoken phone numbers, 27 SSNs, 27 National Insurance
  numbers, 13 cards, 39 IBANs and 27 dates of birth). Zero survivors is not a
  zero rate: with 13 cards, the true rate could still be up to about 20%.
- Field extraction: 161 of 200 calls had all six fields correct (80.5%) on
  that held-out set. The prompt was tuned on a separate 50-call set, where it
  scored 90%, so 80.5% is the figure to use.
- Names are not reliably masked. They are caught only after a cue phrase such
  as "this is" or "I am". On the held-out set, 29.8% of names survived. Most
  wrong extractions in that run were a colleague's name returned as the
  answer.
- A second full run of the 200 calls reproduced 161 of 200 exactly, with no task
  changing result.
- The data is template-based and synthetic. Real calls will differ.
- No compliance claim is made, including for GDPR or HIPAA.

## Run via Docker

```bash
docker build -t raeasy-core:0.1.0 .
docker run --rm -p 127.0.0.1:8000:8000 \
  -e RAEASY_OLLAMA_HOST=http://host.docker.internal:11434 \
  -e RAEASY_HARDWARE_LABEL=docker-host \
  -e RAEASY_HOURLY_RATE=0.50 \
  raeasy-core:0.1.0
```

## Documentation & Governance

- [Operator Runbook](docs/runbook.md) — WSL2 memory limits, local/Docker startup, and `NEEDS_REVIEW` handling
- [Privacy & Data Handling Note](docs/privacy-note.md) — pre-model masking, Review Gate guarantees, and logging boundaries
- [Dated Benchmark Evidence](docs/evidence/) — reproducible test and metering logs
- [Changelog](CHANGELOG.md) — version history (`v0.1.0`)
- [Contributing Guide](CONTRIBUTING.md) — TDD workflow, standard-library-first rule, and commit standards
- [Security Policy](SECURITY.md) — supported versions and vulnerability reporting
- [License](LICENSE) — Apache License 2.0
