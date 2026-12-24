from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .recipes import RECIPES
from .spec import (
    HEAT_LEVEL_OPTIONS,
    MODE_DEFROST_TIME,
    MODE_DEFROST_WEIGHT,
    MODE_MICROWAVE,
    MODE_OPTIONS,
    MODE_QUICK_START,
    MODE_RECIPE,
)


@dataclass(frozen=True, kw_only=True)
class ViomiSelectDescription(SelectEntityDescription):
    value_map: Mapping[str, int]
    active_modes: tuple[int, ...] | None = None


RECIPE_OPTIONS = {recipe.name: recipe.order for recipe in RECIPES}

DESCRIPTIONS = [
    ViomiSelectDescription(
        key="cook_mode",
        translation_key="cook_mode",
        options=list(MODE_OPTIONS),
        value_map=MODE_OPTIONS,
    ),
    ViomiSelectDescription(
        key="heat_level",
        translation_key="heat_level",
        options=list(HEAT_LEVEL_OPTIONS),
        value_map=HEAT_LEVEL_OPTIONS,
        active_modes=(MODE_MICROWAVE,),
    ),
    ViomiSelectDescription(
        key="menu_order",
        translation_key="menu_order",
        options=list(RECIPE_OPTIONS),
        value_map=RECIPE_OPTIONS,
        active_modes=(MODE_RECIPE,),
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        ViomiSelect(entry.runtime_data, description)
        for description in DESCRIPTIONS
    )


class ViomiSelect(ViomiEntity, SelectEntity):
    """MIoT enum property exposed as a Home Assistant select."""

    entity_description: ViomiSelectDescription

    def __init__(self, coordinator, description: ViomiSelectDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        if not super().available:
            return False

        if (
            self.entity_description.key == "heat_level"
            and self.coordinator.is_quick_start()
        ):
            return False

        active_modes = self.entity_description.active_modes
        if active_modes is None:
            return True

        if self.entity_description.key == "cook_mode":
            return True

        return self.coordinator.value("cook_mode") in active_modes

    @property
    def current_option(self) -> str | None:
        if self.entity_description.key == "cook_mode":
            value = self.coordinator.cook_mode_option()
        elif self.entity_description.key == "heat_level" and self.coordinator.is_quick_start():
            value = 5
        else:
            value = self.coordinator.value(self.entity_description.key)
        return next(
            (
                option
                for option, raw_value in self.entity_description.value_map.items()
                if raw_value == value
            ),
            None,
        )

    async def async_select_option(self, option: str) -> None:
        description = self.entity_description
        if option not in description.value_map:
            raise ServiceValidationError(f"Unsupported option: {option}")

        if description.key == "heat_level" and self.coordinator.is_quick_start():
            raise ServiceValidationError("Power level cannot be changed in Quick Start")

        if description.key == "cook_mode" and description.value_map[option] == MODE_QUICK_START:
            await self.coordinator.async_action("cancel_cooking")
            return

        active_modes = description.active_modes
        if active_modes is not None:
            mode = self.coordinator.value("cook_mode")
            if mode not in active_modes:
                raise ServiceValidationError(
                    f"{description.key} cannot be set in cook mode {mode}"
                )

        await self.coordinator.async_set_property(
            description.key,
            description.value_map[option],
        )
