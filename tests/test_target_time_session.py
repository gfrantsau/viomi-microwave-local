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
