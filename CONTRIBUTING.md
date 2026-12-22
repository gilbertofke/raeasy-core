# Contributing to `raeasy-core`

Thank you for your interest in contributing to `raeasy-core`.

## Engineering Standards
1. **Standard-Library-First Core:** Keep `src/raeasy/` free of unnecessary third-party dependencies. FastAPI and Uvicorn belong only in the `[api]` optional extra.
2. **Strict TDD:** Write failing `pytest` cases before changing behavior. Every pull request must pass `python -m pytest -q` and `git diff --check`.
3. **Deterministic Controls:** Do not introduce uncalibrated LLM confidence scores or allow unverified outputs to reach CRM persistence.
4. **No Real Customer Data:** Never commit real transcripts, personal identifiers, or API secrets. Use synthetic fixtures only.
5. **Atomic Commits:** Keep commits small, focused, and written in Conventional Commits style (`feat(review): ...`, `fix(redact): ...`, `docs(ops): ...`).

## Local Setup
```bash
python -m venv .venv
source .venv/bin/activate  # Windows Git Bash: source .venv/Scripts/activate
pip install -e ".[api,dev]"
python -m pytest -q
```
