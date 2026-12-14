"""Hilfsfunktionen."""
from __future__ import annotations

from typing import Any

from .const import MAX_DELAY, MIN_DELAY


def duration_to_seconds(value: Any, default: int) -> int:
    """Wandelt einen DurationSelector-Wert (dict) oder eine Zahl in Sekunden um."""
    if value is None:
        return default
    if isinstance(value, (int, float)):
        seconds = int(value)
    elif isinstance(value, dict):
        seconds = (
            int(value.get("hours", 0)) * 3600
            + int(value.get("minutes", 0)) * 60
            + int(value.get("seconds", 0))
        )
    else:
        return default
    return max(MIN_DELAY, min(MAX_DELAY, seconds))


def seconds_to_duration(seconds: int) -> dict[str, int]:
    """Sekunden als dict für den DurationSelector."""
    seconds = max(0, int(seconds))
    return {
        "hours": seconds // 3600,
        "minutes": (seconds % 3600) // 60,
        "seconds": seconds % 60,
    }
