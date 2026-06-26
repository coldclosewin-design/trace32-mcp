"""Configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

_TRUE = {"1", "true", "yes", "on", "y"}


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in _TRUE


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Immutable view of the server configuration."""

    node: str = "localhost"
    port: int = 20000
    protocol: str = "TCP"
    packlen: int = 1024
    timeout: float = 10.0
    allow_write: bool = False
    allow_flash: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            node=os.environ.get("T32_NODE", "localhost"),
            port=_env_int("T32_PORT", 20000),
            protocol=os.environ.get("T32_PROTOCOL", "TCP").upper(),
            packlen=_env_int("T32_PACKLEN", 1024),
            timeout=_env_float("T32_TIMEOUT", 10.0),
            allow_write=_env_bool("T32_ALLOW_WRITE", False),
            allow_flash=_env_bool("T32_ALLOW_FLASH", False),
        )
