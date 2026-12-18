"""Redaction for raeasy-core. Standard library only."""

import os
from typing import Dict, Mapping, Optional

from raeasy.redact.engine import (
    Engine,
    Match,
    RedactionResult,
    RegexRecognizer,
    scrub_event,
)
from raeasy.redact.listed_names import (
    AMBIGUOUS_WORDS,
    ListedNameRecognizer,
    load_counts,
)
from raeasy.redact.packs.global_pack import global_pack

# Path to a 'name<TAB>count' file. When unset or missing, no name list is used.
NAMES_ENV = "RAEASY_FIRST_NAMES"


def build_engine(counts: Optional[Dict[str, int]] = None) -> Engine:
    """The global pack, plus the listed-name rules when a name list is given.

    The listed-name recognizer goes last, so the earlier PERSON rules win ties.
    """
    recognizers = list(global_pack())
    if not counts:
        return Engine(recognizers)
    recognizers.append(ListedNameRecognizer(counts))
    return Engine(recognizers, alias_stop=AMBIGUOUS_WORDS)


def counts_from_env(environ: Optional[Mapping[str, str]] = None) -> Optional[Dict[str, int]]:
    path = (os.environ if environ is None else environ).get(NAMES_ENV)
    if not path or not os.path.isfile(path):
        return None
    return load_counts(path) or None


DEFAULT_ENGINE = build_engine(counts_from_env())


def redact_text(text: str) -> RedactionResult:
    """Redact with the default global pack."""
    return DEFAULT_ENGINE.redact(text)


__all__ = [
    "DEFAULT_ENGINE",
    "Engine",
    "Match",
    "RedactionResult",
    "RegexRecognizer",
    "build_engine",
    "counts_from_env",
    "global_pack",
    "redact_text",
    "scrub_event",
]
