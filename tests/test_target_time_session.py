from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "viomi_microwave"))

from target_time_session import (  # noqa: E402
    DEFAULT_TARGET_TIME,
    TargetTimeSession,
    normalize_target_time,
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


def test_finish_returns_and_clears_the_baseline() -> None:
    session = TargetTimeSession()
    session.begin(30)

    assert session.finish() == 30
    assert session.value is None
    assert not session.active


def test_pause_stop_and_completed_can_all_end_the_session() -> None:
    for _ in range(3):
        session = TargetTimeSession()
        session.begin(30)
        assert session.finish() == 30
        assert session.value is None
