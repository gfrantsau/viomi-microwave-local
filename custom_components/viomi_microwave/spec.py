from __future__ import annotations

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class MiotPropertySpec:
    key: str
    siid: int
    piid: int

    @property
    def did(self) -> str:
        return f"{self.siid}-{self.piid}"


@dataclass(frozen=True, slots=True)
class MiotActionSpec:
    key: str
    siid: int
    aiid: int


PROPERTY_SPECS: Final = {
    "status": MiotPropertySpec("status", 2, 1),
    "fault": MiotPropertySpec("fault", 2, 2),
    "cook_mode": MiotPropertySpec("cook_mode", 2, 3),
    "heat_level": MiotPropertySpec("heat_level", 2, 4),
    "target_time": MiotPropertySpec("target_time", 2, 5),
    "left_time": MiotPropertySpec("left_time", 2, 6),
    "menu_order": MiotPropertySpec("menu_order", 2, 7),
    "cooking_weight": MiotPropertySpec("cooking_weight", 2, 8),
    "target_cooking_measure": MiotPropertySpec("target_cooking_measure", 2, 9),
    "door_state": MiotPropertySpec("door_state", 3, 1),
    "turn_reminder": MiotPropertySpec("turn_reminder", 3, 2),
    "physical_controls_locked": MiotPropertySpec("physical_controls_locked", 4, 1),
}

ACTION_SPECS: Final = {
    "start_cook": MiotActionSpec("start_cook", 2, 1),
    "cancel_cooking": MiotActionSpec("cancel_cooking", 2, 2),
    "pause": MiotActionSpec("pause", 2, 3),
    "resume_cook": MiotActionSpec("resume_cook", 2, 4),
}

REQUIRED_PROPERTIES: Final = frozenset({"status", "cook_mode"})

STATUS_IDLE: Final = 0
STATUS_BUSY: Final = 1
STATUS_PAUSED: Final = 2
STATUS_COMPLETED: Final = 3

MODE_RECIPE: Final = 0
MODE_MICROWAVE: Final = 1
MODE_ROAST: Final = 2
MODE_COMBO_1: Final = 3
MODE_COMBO_2: Final = 4
MODE_DEFROST_TIME: Final = 5
MODE_DEFROST_WEIGHT: Final = 6
