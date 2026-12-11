"""Event contract for raeasy-core.

Every message in the system travels as an Event. Standard library only.

Privacy rule: raw customer text may appear only in message.received.
Every later event carries scrubbed text or counts, never the raw original.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional

SCHEMA_VERSION = "1"


class EventType(str, Enum):
    MESSAGE_RECEIVED = "message.received"
    MESSAGE_SCRUBBED = "message.scrubbed"
    AGENT_RESPONDED = "agent.responded"
    METRIC_RECORDED = "metric.recorded"


@dataclass(frozen=True)
class Event:
    event_type: EventType
    tenant_id: str
    source: str
    payload: Dict[str, Any]
    event_id: str
    occurred_at: str
    schema_version: str = SCHEMA_VERSION

    def __post_init__(self) -> None:
        if not isinstance(self.event_type, EventType):
            raise ValueError("event_type must be an EventType")
        if not self.tenant_id.strip():
            raise ValueError("tenant_id must not be empty")
        if not self.source.strip():
            raise ValueError("source must not be empty")
        if not self.event_id.strip():
            raise ValueError("event_id must not be empty")
        if self.schema_version != SCHEMA_VERSION:
            raise ValueError("unsupported schema_version: " + repr(self.schema_version))
        if not isinstance(self.payload, dict):
            raise ValueError("payload must be a dictionary")
        try:
            json.dumps(self.payload)
        except (TypeError, ValueError):
            raise ValueError("payload must be JSON serializable")
        try:
            moment = datetime.fromisoformat(self.occurred_at)
        except ValueError:
            raise ValueError("occurred_at must be an ISO 8601 timestamp")
        if moment.tzinfo is None:
            raise ValueError("occurred_at must include a timezone")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "tenant_id": self.tenant_id,
            "source": self.source,
            "occurred_at": self.occurred_at,
            "payload": self.payload,
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Event":
        required = (
            "schema_version",
            "event_id",
            "event_type",
            "tenant_id",
            "source",
            "occurred_at",
            "payload",
        )
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError("missing fields: " + ", ".join(missing))
        try:
            event_type = EventType(data["event_type"])
        except ValueError:
            raise ValueError("unknown event_type: " + repr(data["event_type"]))
        return cls(
            event_type=event_type,
            tenant_id=data["tenant_id"],
            source=data["source"],
            payload=data["payload"],
            event_id=data["event_id"],
            occurred_at=data["occurred_at"],
            schema_version=data["schema_version"],
        )

    @classmethod
    def from_json(cls, text: str) -> "Event":
        return cls.from_dict(json.loads(text))


def new_event(
    event_type: EventType,
    tenant_id: str,
    source: str,
    payload: Dict[str, Any],
    event_id: Optional[str] = None,
    occurred_at: Optional[str] = None,
) -> Event:
    """Create an Event. Pass event_id and occurred_at to make tests repeatable."""
    return Event(
        event_type=event_type,
        tenant_id=tenant_id,
        source=source,
        payload=payload,
        event_id=event_id or str(uuid.uuid4()),
        occurred_at=occurred_at or datetime.now(timezone.utc).isoformat(),
    )
