from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "viomi_microwave"))

from target_time_session import TargetTimeSession  # noqa: E402


def test_begin_captures_the_target_time() -> None:
    session = TargetTimeSession()

    session.begin(30)

    assert session.value == 30


def test_new_session_replaces_the_previous_baseline() -> None:
    session = TargetTimeSession()
    session.begin(30)

    session.begin(90)

    assert session.value == 90


def test_invalid_target_time_clears_the_baseline() -> None:
    session = TargetTimeSession()
    session.begin(30)

    session.begin(0)

    assert session.value is None


def test_clear_ends_the_session() -> None:
    session = TargetTimeSession()
    session.begin(30)

    session.clear()

    assert session.value is None


def test_pause_or_stop_can_end_the_session_without_reusing_the_baseline() -> None:
    session = TargetTimeSession()
    session.begin(30)

    session.clear()

    assert session.value is None
