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

    if (
        not math.isfinite(numeric)
        or numeric < MIN_TARGET_TIME
        or numeric > MAX_TARGET_TIME
    ):
        return DEFAULT_TARGET_TIME

    return int(round(numeric))


def should_reset_target_time(status: int | None, door_state: int | None) -> bool:
    """Return whether the integration target time must reset to the default."""
    return status == 3 or door_state == 1


def resolve_target_time(
    reset_pending: bool,
    device_target_time: int | float | None,
) -> int:
    """Resolve the integration target time after a cooking session reset."""
    if reset_pending:
        return DEFAULT_TARGET_TIME

    return normalize_target_time(device_target_time)


def target_time_matches(value: int | float | None, expected: int) -> bool:
    """Return whether a raw device value exactly represents the expected time."""
    if value is None or isinstance(value, bool):
        return False

    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return False

    return (
        math.isfinite(numeric)
        and MIN_TARGET_TIME <= numeric <= MAX_TARGET_TIME
        and int(round(numeric)) == expected
    )


@dataclass(slots=True)
class TargetTimeSession:
    """Own target-time state across one cooking session."""

    _baseline: int | None = None
    _pending_restore: int | None = None

    @property
    def value(self) -> int | None:
        return self._baseline

    @property
    def active(self) -> bool:
        return self._baseline is not None

    @property
    def pending_restore(self) -> int | None:
        return self._pending_restore

    def begin(self, value: int | float | None) -> int:
        self._baseline = normalize_target_time(value)
        self._pending_restore = None
        return self._baseline

    def request_restore(self) -> int | None:
        baseline = self._baseline
        if baseline is not None:
            self._pending_restore = baseline
            self._baseline = None
        return baseline

    def confirm_restore(self, value: int | float | None) -> bool:
        if self._pending_restore is None:
            return False

        if not target_time_matches(value, self._pending_restore):
            return False

        self._pending_restore = None
        return True

    def cancel_pending_restore(self) -> None:
        self._pending_restore = None

    def clear(self) -> None:
        self._baseline = None
        self._pending_restore = None
