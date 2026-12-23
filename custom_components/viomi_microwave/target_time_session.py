from __future__ import annotations

from dataclasses import dataclass
import math


DEFAULT_TARGET_TIME = 30
MIN_TARGET_TIME = 10
MAX_TARGET_TIME = 3600


def normalize_target_time(value: int | float | None) -> int:
    """Normalize a device target time to a valid integration value."""
    if value is None or isinstance(value, bool):
        return DEFAULT_TARGET_TIME

    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return DEFAULT_TARGET_TIME

    if not math.isfinite(numeric) or numeric < MIN_TARGET_TIME or numeric > MAX_TARGET_TIME:
        return DEFAULT_TARGET_TIME

    return int(round(numeric))


@dataclass(slots=True)
class TargetTimeSession:
    """Own the baseline target time for one cooking session."""

    _baseline: int | None = None

    @property
    def value(self) -> int | None:
        return self._baseline

    @property
    def active(self) -> bool:
        return self._baseline is not None

    def begin(self, value: int | float | None) -> int:
        self._baseline = normalize_target_time(value)
        return self._baseline

    def finish(self) -> int | None:
        baseline = self._baseline
        self._baseline = None
        return baseline

    def clear(self) -> None:
        self._baseline = None
