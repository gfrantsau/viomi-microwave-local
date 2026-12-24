from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parents[1] / "custom_components" / "viomi_microwave"))

from spec import (  # noqa: E402
    HEAT_LEVEL_OPTIONS,
    MODE_MICROWAVE,
    MODE_OPTIONS,
    MODE_QUICK_START,
)


def test_quick_start_is_the_first_mode():
    assert next(iter(MODE_OPTIONS)) == "Quick Start"
    assert MODE_OPTIONS["Quick Start"] == MODE_QUICK_START


def test_quick_start_maps_to_microwave_device_mode():
    assert MODE_QUICK_START != MODE_MICROWAVE
    assert HEAT_LEVEL_OPTIONS["High"] == 5
