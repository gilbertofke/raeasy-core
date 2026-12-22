# Operator Runbook (`raeasy-core` v0.1.0)

## 1. Local Prerequisites & WSL2 Memory Cap
- Install Python 3.10+ (3.12 recommended) and [Ollama](https://ollama.com).
- Pull the local model: `ollama pull llama3.2:3b`.
- On Windows with WSL2, cap WSL memory in `%UserProfile%\.wslconfig` so local model inference does not exhaust host RAM:

```ini
[wsl2]
memory=6GB
swap=2GB
```

Run `wsl --shutdown` from PowerShell after saving `.wslconfig`.

## 2. Running the API Locally
1. Start Ollama bound to localhost: `ollama serve`.
2. Configure environment variables:
   - `RAEASY_MODEL=llama3.2:3b`
   - `RAEASY_HARDWARE_LABEL=<your-machine-label>`
   - `RAEASY_HOURLY_RATE=<operator-machine-hourly-rate>`
   - `RAEASY_FIRST_NAMES=<optional-path-to-first-names-tsv>`
3. Start FastAPI on localhost only:
   ```bash
   python -c "import uvicorn; from raeasy.api import create_app; uvicorn.run(create_app(), host='127.0.0.1', port=8000)"
   ```

## 3. Running in Docker (Clean-Machine Container)
```bash
docker build -t raeasy-core:0.1.0 .
docker run --rm -p 127.0.0.1:8000:8000 \
  -e RAEASY_OLLAMA_HOST=http://host.docker.internal:11434 \
  -e RAEASY_HARDWARE_LABEL=docker-host \
  -e RAEASY_HOURLY_RATE=0.50 \
  raeasy-core:0.1.0
```

## 4. Handling `READY` vs. `NEEDS_REVIEW` Outcomes
- `POST /events` masks `payload.text` first, runs local extraction, and evaluates the output through `raeasy.review.evaluate_review()`.
- **READY:** Written to `data/crm/mock_crm.jsonl` and recorded in `data/metering/api_log.jsonl`.
- **NEEDS_REVIEW:** Blocked from writing to `data/crm/mock_crm.jsonl`. Inspect `reason_codes` (`MALFORMED_OUTPUT`, `MISSING_FIELD`, `UNSUPPORTED_QUOTE`, `INVALID_BUDGET`, `PII_LEAK`, `MODEL_ERROR`) in the `agent.responded` payload or metering log before manual promotion.
