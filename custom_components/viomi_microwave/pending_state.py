from __future__ import annotations

from dataclasses import dataclass
import math
import time
from typing import Any, Mapping


PENDING_WRITE_TIMEOUT_SECONDS = 10.0


def _values_equal(expected: Any, actual: Any) -> bool:
    """Compare device and requested values without numeric type noise."""
    if isinstance(expected, bool) or isinstance(actual, bool):
        return expected is actual

    if isinstance(expected, (int, float)) and isinstance(actual, (int, float)):
        return math.isclose(
            float(expected),
            float(actual),
            rel_tol=0.0,
            abs_tol=1e-9,
        )

    return expected == actual


@dataclass(slots=True)
class _PendingWrite:
    value: Any
    deadline: float


class PendingPropertyState:
    """Hold acknowledged writes until the device reports them back."""

    def __init__(self) -> None:
        self._pending: dict[str, _PendingWrite] = {}

    def set(self, name: str, value: Any, now: float | None = None) -> None:
        if now is None:
            now = time.monotonic()

        self._pending[name] = _PendingWrite(
            value=value,
            deadline=now + PENDING_WRITE_TIMEOUT_SECONDS,
        )

    def clear(self, name: str) -> None:
        self._pending.pop(name, None)

    def resolve(
        self,
        values: Mapping[str, Any],
        now: float | None = None,
    ) -> dict[str, Any]:
        """Merge pending values over stale device state until confirmed or expired."""
        if now is None:
            now = time.monotonic()

        resolved = dict(values)

        for name, pending in list(self._pending.items()):
            actual = values.get(name)
            if name in values and _values_equal(pending.value, actual):
                self._pending.pop(name, None)
                continue

            if now >= pending.deadline:
                self._pending.pop(name, None)
                continue

            resolved[name] = pending.value

        return resolved

    def pending_value(self, name: str) -> Any:
        pending = self._pending.get(name)
        return None if pending is None else pending.value

    def has_pending(self, name: str) -> bool:
        return name in self._pending
