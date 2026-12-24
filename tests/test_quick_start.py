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
    options = list(MODE_OPTIONS.items())

    assert options[0] == ("Quick Start", MODE_QUICK_START)
    assert options[1] == ("Microwave", MODE_MICROWAVE)
    assert options[2] == ("Recipe", 0)


def test_quick_start_maps_to_microwave_device_mode():
    assert MODE_QUICK_START != MODE_MICROWAVE
    assert HEAT_LEVEL_OPTIONS["High"] == 5


def test_quick_start_selection_is_virtual_and_action_only():
    coordinator_source = (
        Path(__file__).parents[1]
        / "custom_components"
        / "viomi_microwave"
        / "coordinator.py"
    ).read_text(encoding="utf-8")

    quick_start_branch_start = coordinator_source.index(
        'if name == "cook_mode" and value == MODE_QUICK_START:'
    )
    quick_start_branch_end = coordinator_source.index(
        "if name == "target_time":",
        quick_start_branch_start,
    )
    quick_start_branch = coordinator_source[
        quick_start_branch_start:quick_start_branch_end
    ]

    assert 'await self.async_action("cancel_cooking")' in quick_start_branch
    assert "async_set_property" not in quick_start_branch
    assert "async_set_properties" not in quick_start_branch
    assert "heat_level" not in quick_start_branch
    assert "target_time" not in quick_start_branch


def test_quick_start_heat_level_is_virtual_high():
    select_source = (
        Path(__file__).parents[1]
        / "custom_components"
        / "viomi_microwave"
        / "select.py"
    ).read_text(encoding="utf-8")

    assert 'if self.entity_description.key == "heat_level" and self.coordinator.is_quick_start()' in select_source
    assert "value = 5" in select_source
