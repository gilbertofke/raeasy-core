"""Redaction for raeasy-core. Standard library only."""

from raeasy.redact.engine import (
    Engine,
    Match,
    RedactionResult,
    RegexRecognizer,
    scrub_event,
)
from raeasy.redact.packs.global_pack import global_pack

DEFAULT_ENGINE = Engine(global_pack())


def redact_text(text: str) -> RedactionResult:
    """Redact with the default global pack."""
    return DEFAULT_ENGINE.redact(text)


__all__ = [
    "DEFAULT_ENGINE",
    "Engine",
    "Match",
    "RedactionResult",
    "RegexRecognizer",
    "global_pack",
    "redact_text",
    "scrub_event",
]
