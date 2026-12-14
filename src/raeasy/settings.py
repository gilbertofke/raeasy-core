"""Runtime settings for raeasy-core.

Standard library only. Every value has a safe default and can be
overridden with an environment variable that starts with RAEASY_.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Mapping, Optional

_LOG_LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}
_BACKENDS = {"cpu", "gpu"}


@dataclass(frozen=True)
class Settings:
    ollama_host: str = "http://127.0.0.1:11434"
    model: str = "llama3.2:3b"
    data_dir: Path = Path("data/synthetic")
    seed: int = 42
    log_level: str = "INFO"
    model_backend: str = "cpu"
    hardware_label: str = "unlabelled"
    hourly_rate: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        if not self.ollama_host.startswith(("http://", "https://")):
            raise ValueError("RAEASY_OLLAMA_HOST must start with http:// or https://")
        if not self.model.strip():
            raise ValueError("RAEASY_MODEL must not be empty")
        if self.seed < 0:
            raise ValueError("RAEASY_SEED must be zero or greater")
        if self.log_level not in _LOG_LEVELS:
            allowed = ", ".join(sorted(_LOG_LEVELS))
            raise ValueError("RAEASY_LOG_LEVEL must be one of: " + allowed)
        if self.model_backend not in _BACKENDS:
            raise ValueError("RAEASY_MODEL_BACKEND must be one of: cpu, gpu")
        if not self.hardware_label.strip():
            raise ValueError("RAEASY_HARDWARE_LABEL must not be empty")
        if not isinstance(self.hourly_rate, Decimal):
            raise ValueError("hourly_rate must be a Decimal")
        if not self.hourly_rate.is_finite() or self.hourly_rate < 0:
            raise ValueError("RAEASY_HOURLY_RATE must be a finite number, zero or greater")


def load_settings(env: Optional[Mapping[str, str]] = None) -> Settings:
    """Build Settings from environment variables.

    Pass a dictionary as env to test without touching the real environment.
    """
    source = os.environ if env is None else env
    defaults = Settings()

    raw_seed = source.get("RAEASY_SEED", str(defaults.seed))
    try:
        seed = int(raw_seed)
    except ValueError:
        raise ValueError("RAEASY_SEED must be an integer, got: " + repr(raw_seed))

    raw_rate = source.get("RAEASY_HOURLY_RATE", str(defaults.hourly_rate))
    try:
        hourly_rate = Decimal(raw_rate.strip())
    except InvalidOperation:
        raise ValueError("RAEASY_HOURLY_RATE must be a number, got: " + repr(raw_rate))

    return Settings(
        ollama_host=source.get("RAEASY_OLLAMA_HOST", defaults.ollama_host).rstrip("/"),
        model=source.get("RAEASY_MODEL", defaults.model).strip(),
        data_dir=Path(source.get("RAEASY_DATA_DIR", str(defaults.data_dir))),
        seed=seed,
        log_level=source.get("RAEASY_LOG_LEVEL", defaults.log_level).upper(),
        model_backend=source.get("RAEASY_MODEL_BACKEND", defaults.model_backend).strip().lower(),
        hardware_label=source.get("RAEASY_HARDWARE_LABEL", defaults.hardware_label).strip(),
        hourly_rate=hourly_rate,
    )
