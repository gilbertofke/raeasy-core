"""HTTP endpoint for raeasy-core. Accepts one message.received event.

Privacy rule from contracts.py: raw text exists only in the incoming event.
It is redacted first. Nothing raw goes to the model, the mock CRM file,
the meter log or the response. Synthetic data only.
"""

import json
import time
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from fastapi import Body, FastAPI, HTTPException

from raeasy.accuracy import build_prompt
from raeasy.contracts import Event, EventType, new_event
from raeasy.meter import (
    MeterRecord,
    append_record,
    compute_cost,
    generate,
    ollama_version,
    parse_fields,
)
from raeasy.redact import redact_text
from raeasy.review import NEEDS_REVIEW, READY, ReviewResult, evaluate_review
from raeasy.settings import Settings, load_settings

# Same lists the measured accuracy runs built from the dataset (sorted).
PAINS = ["data_privacy", "deal_visibility", "manual_crm_entry", "seat_cost"]
STEPS = ["demo", "involve_finance", "quote", "sample_run"]

_MILLI = Decimal("0.001")
_CURRENCY = "USD"
_MAX_REDACT_CHARS = 100000


def _append_line(path: Path, data: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(data, sort_keys=True) + "\n")


def create_app(
    settings: Optional[Settings] = None,
    generate_fn: Callable[..., Dict[str, Any]] = generate,
    version_fn: Callable[[Settings], str] = ollama_version,
    crm_path: Path = Path("data/crm/mock_crm.jsonl"),
    meter_path: Path = Path("data/metering/api_log.jsonl"),
    timeout: int = 300,
) -> FastAPI:
    config = settings or load_settings()
    app = FastAPI(title="raeasy-core")

    @app.post("/redact")
    def redact(body: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        """Mask structured identifiers in one text. No model, nothing stored.

        Limit: person names are masked only after a cue phrase such as
        "this is" or "I am". Other mentions of a name can pass through.
        """
        text = body.get("text")
        if not isinstance(text, str) or not text.strip():
            raise HTTPException(status_code=422, detail="text must be a non-empty string")
        if len(text) > _MAX_REDACT_CHARS:
            raise HTTPException(status_code=422, detail="text is too long")
        begin = time.perf_counter()
        result = redact_text(text)
        seconds = Decimal(str(time.perf_counter() - begin)).quantize(
            Decimal("0.0001"), ROUND_HALF_UP)
        return {"text": result.text, "counts": dict(result.counts), "seconds": str(seconds)}

    @app.post("/events")
    def receive(body: Dict[str, Any] = Body(...)) -> Dict[str, Any]:
        try:
            event = Event.from_dict(body)
        except (ValueError, TypeError, AttributeError) as error:
            raise HTTPException(status_code=422, detail=str(error))
        if event.event_type != EventType.MESSAGE_RECEIVED:
            raise HTTPException(status_code=422, detail="only message.received is accepted")
        raw = event.payload.get("text")
        if not isinstance(raw, str) or not raw.strip():
            raise HTTPException(status_code=422, detail="payload.text must be a non-empty string")

        redacted = redact_text(raw).text
        scrubbed = new_event(
            EventType.MESSAGE_SCRUBBED, event.tenant_id, "raeasy-core", {"text": redacted}
        )

        try:
            version = version_fn(config)
        except (OSError, ValueError):
            version = "unknown"
        started = datetime.now(timezone.utc).isoformat()
        begin = time.perf_counter()
        prompt_tokens = 0
        completion_tokens = 0
        seconds: Optional[Decimal] = None
        fields: Optional[Dict[str, Any]] = None
        raw_output: Optional[str] = None
        try:
            response = generate_fn(config, build_prompt(PAINS, STEPS) + redacted, timeout)
            prompt_tokens = int(response.get("prompt_eval_count", 0))
            completion_tokens = int(response.get("eval_count", 0))
            total_ns = response.get("total_duration")
            if total_ns:
                seconds = (Decimal(int(total_ns)) / Decimal(10 ** 9)).quantize(_MILLI, ROUND_HALF_UP)
            raw_output = response.get("response", "")
            fields = parse_fields(raw_output)
        except (OSError, ValueError):
            fields = None
            raw_output = None
        if seconds is None:
            seconds = Decimal(str(round(time.perf_counter() - begin, 3)))

        review = (
            evaluate_review(raw_output, redacted)
            if raw_output is not None
            else ReviewResult(NEEDS_REVIEW, ("MODEL_ERROR",))
        )

        record = MeterRecord(
            task_id=event.event_id,
            tenant_id=event.tenant_id,
            started_at=started,
            model=config.model,
            backend=config.model_backend,
            hardware_label=config.hardware_label,
            ollama_version=version,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            seconds=seconds,
            cost=compute_cost(seconds, config.hourly_rate),
            currency=_CURRENCY,
            completed=fields is not None,
            review_status=review.status,
            reason_codes=review.reason_codes,
        )
        meter_path.parent.mkdir(parents=True, exist_ok=True)
        append_record(meter_path, record)

        if fields is None:
            raise HTTPException(status_code=502, detail="model did not return usable fields")

        review_payload = {"status": review.status, "reason_codes": list(review.reason_codes)}
        if review.status == READY:
            _append_line(
                crm_path,
                {
                    "source_event_id": event.event_id,
                    "tenant_id": event.tenant_id,
                    "fields": fields,
                    "review": review_payload,
                },
            )
        responded = new_event(
            EventType.AGENT_RESPONDED,
            event.tenant_id,
            "raeasy-core",
            {"fields": fields, "review": review_payload},
        )
        metric = new_event(
            EventType.METRIC_RECORDED,
            event.tenant_id,
            "raeasy-core",
            {
                "seconds": str(record.seconds),
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "cost": str(record.cost),
                "currency": _CURRENCY,
            },
        )
        return {"events": [scrubbed.to_dict(), responded.to_dict(), metric.to_dict()]}

    return app
