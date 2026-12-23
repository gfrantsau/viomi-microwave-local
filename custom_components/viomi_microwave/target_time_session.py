from __future__ import annotations

from dataclasses import dataclass
import math


MIN_TARGET_TIME = 10
MAX_TARGET_TIME = 3600


@dataclass(slots=True)
class TargetTimeSession:
    """Store the target time that was active when a cooking session started."""

    _baseline: int | None = None

    @property
    def value(self) -> int | None:
        return self._baseline

    def begin(self, value: int | float | None) -> None:
        if value is None:
            self._baseline = None
            return

        try:
            numeric = float(value)
        except (TypeError, ValueError):
            self._baseline = None
            return

        if not math.isfinite(numeric):
            self._baseline = None
            return

        normalized = int(round(numeric))
        if not MIN_TARGET_TIME <= normalized <= MAX_TARGET_TIME:
            self._baseline = None
            return

        self._baseline = normalized

    def clear(self) -> None:
        self._baseline = None
