from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "viomi_microwave"))

from const import UPDATE_INTERVAL_SECONDS  # noqa: E402
from spec import REQUIRED_PROPERTIES  # noqa: E402
from target_time_session import (  # noqa: E402
    DEFAULT_TARGET_TIME,
    TargetTimeSession,
    normalize_target_time,
    resolve_target_time,
    should_reset_target_time,
    target_time_matches,
)


def test_normalize_missing_target_time_uses_default() -> None:
    assert normalize_target_time(None) == DEFAULT_TARGET_TIME
    assert normalize_target_time(0) == DEFAULT_TARGET_TIME


def test_normalize_valid_target_time() -> None:
    assert normalize_target_time(30) == 30
    assert normalize_target_time(90) == 90
    assert normalize_target_time(3600) == 3600


def test_normalize_invalid_target_time_uses_default() -> None:
    assert normalize_target_time(5) == DEFAULT_TARGET_TIME
    assert normalize_target_time(3601) == DEFAULT_TARGET_TIME
    assert normalize_target_time(float("nan")) == DEFAULT_TARGET_TIME


def test_raw_target_time_match_requires_a_valid_device_value() -> None:
    assert target_time_matches(30, 30)
    assert target_time_matches("30", 30)
    assert not target_time_matches(0, 30)
    assert not target_time_matches(None, 30)
    assert not target_time_matches(90, 30)


def test_start_captures_a_valid_baseline() -> None:
    session = TargetTimeSession()

    assert session.begin(30) == 30
    assert session.value == 30
    assert session.active


def test_start_defaults_when_integration_state_is_empty() -> None:
    session = TargetTimeSession()

    assert session.begin(None) == 30
    assert session.value == 30

    session.clear()
    assert session.begin(0) == 30


def test_new_start_replaces_the_previous_baseline() -> None:
    session = TargetTimeSession()
    session.begin(30)

    assert session.begin(90) == 90
    assert session.value == 90


def test_restore_keeps_the_expected_value_pending_until_confirmed() -> None:
    session = TargetTimeSession()
    session.begin(30)

    assert session.request_restore() == 30
    assert not session.active
    assert session.pending_restore == 30

    assert not session.confirm_restore(90)
    assert session.pending_restore == 30

    assert session.confirm_restore(30)
    assert session.pending_restore is None


def test_new_start_clears_an_old_pending_restore() -> None:
    session = TargetTimeSession()
    session.begin(30)
    session.request_restore()

    assert session.begin(90) == 90
    assert session.pending_restore is None
    assert session.value == 90


def test_clear_clears_baseline_and_pending_restore() -> None:
    session = TargetTimeSession()
    session.begin(30)
    session.request_restore()

    session.clear()

    assert session.value is None
    assert session.pending_restore is None
    assert not session.active


def test_reset_pending_holds_default_against_stale_device_target_time() -> None:
    assert resolve_target_time(True, 45) == DEFAULT_TARGET_TIME
    assert resolve_target_time(True, 90) == DEFAULT_TARGET_TIME


def test_resolved_target_time_uses_device_value_without_reset_pending() -> None:
    assert resolve_target_time(False, 45) == 45
    assert resolve_target_time(False, 90) == 90


def test_reset_after_completed_or_door_open() -> None:
    assert should_reset_target_time(3, 2)
    assert should_reset_target_time(1, 1)
    assert not should_reset_target_time(1, 2)
    assert not should_reset_target_time(0, 2)


def test_polling_contract_tracks_time_left_and_door_state() -> None:
    assert UPDATE_INTERVAL_SECONDS <= 1
    assert "left_time" in REQUIRED_PROPERTIES
    assert "door_state" in REQUIRED_PROPERTIES

from pending_state import (  # noqa: E402
    PendingPropertyState,
    PENDING_WRITE_TIMEOUT_SECONDS,
)
from spec import (  # noqa: E402
    DEFAULT_MODE_TARGET_TIME,
    DEFAULT_MODE_TARGET_TIMES,
    MODE_COMBO_1,
    MODE_COMBO_2,
    MODE_DEFROST_TIME,
    MODE_MICROWAVE,
    MODE_ROAST,
)


def test_pending_write_holds_stale_device_value() -> None:
    pending = PendingPropertyState()
    pending.set("target_time", 10, now=100.0)

    assert pending.resolve({"target_time": 30}, now=100.5)["target_time"] == 10
    assert pending.has_pending("target_time")


def test_pending_write_clears_after_device_confirmation() -> None:
    pending = PendingPropertyState()
    pending.set("target_time", 10, now=100.0)

    resolved = pending.resolve({"target_time": 10}, now=100.5)

    assert resolved["target_time"] == 10
    assert not pending.has_pending("target_time")


def test_pending_write_expires_after_timeout() -> None:
    pending = PendingPropertyState()
    pending.set("target_time", 10, now=100.0)

    resolved = pending.resolve(
        {"target_time": 30},
        now=100.0 + PENDING_WRITE_TIMEOUT_SECONDS,
    )

    assert resolved["target_time"] == 30
    assert not pending.has_pending("target_time")


def test_pending_write_can_be_replaced_before_confirmation() -> None:
    pending = PendingPropertyState()
    pending.set("target_time", 10, now=100.0)
    pending.set("target_time", 20, now=101.0)

    assert pending.resolve({"target_time": 30}, now=101.5)["target_time"] == 20


def test_default_target_time_is_three_minutes_for_timed_programs() -> None:
    assert DEFAULT_MODE_TARGET_TIME == 180
    assert DEFAULT_MODE_TARGET_TIMES == {
        MODE_ROAST: 180,
        MODE_COMBO_1: 180,
        MODE_COMBO_2: 180,
        MODE_DEFROST_TIME: 180,
    }
    assert MODE_MICROWAVE not in DEFAULT_MODE_TARGET_TIMES
