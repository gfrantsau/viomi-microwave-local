from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from homeassistant.components.select import SelectEntity, SelectEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .spec import (
    MODE_COMBO_1,
    MODE_COMBO_2,
    MODE_DEFROST_TIME,
    MODE_DEFROST_WEIGHT,
    MODE_MICROWAVE,
    MODE_RECIPE,
    MODE_ROAST,
)


@dataclass(frozen=True, kw_only=True)
class ViomiSelectDescription(SelectEntityDescription):
    value_map: Mapping[str, int]
    active_modes: tuple[int, ...] | None = None


DESCRIPTIONS = [
    ViomiSelectDescription(
        key="cook_mode",
        translation_key="cook_mode",
        options=[
            "Recipe",
            "Microwave",
            "Roast",
            "Combo 1",
            "Combo 2",
            "Defrost By Time",
            "Defrost By Weight",
        ],
        value_map={
            "Recipe": MODE_RECIPE,
            "Microwave": MODE_MICROWAVE,
            "Roast": MODE_ROAST,
            "Combo 1": MODE_COMBO_1,
            "Combo 2": MODE_COMBO_2,
            "Defrost By Time": MODE_DEFROST_TIME,
            "Defrost By Weight": MODE_DEFROST_WEIGHT,
        },
    ),
    ViomiSelectDescription(
        key="heat_level",
        translation_key="heat_level",
        options=["Low", "Medium Low", "Medium", "Medium High", "High"],
        value_map={
            "Low": 1,
            "Medium Low": 2,
            "Medium": 3,
            "Medium High": 4,
            "High": 5,
        },
        active_modes=(MODE_MICROWAVE, MODE_COMBO_1, MODE_COMBO_2),
    ),
    ViomiSelectDescription(
        key="menu_order",
        translation_key="menu_order",
        options=[
            "Potato",
            "Dough",
            "Pizza",
            "Popcorn",
            "Vegetable",
            "Beverage",
            "Meat",
            "Fish",
        ],
        value_map={
            "Potato": 1,
            "Dough": 2,
            "Pizza": 3,
            "Popcorn": 4,
            "Vegetable": 5,
            "Beverage": 6,
            "Meat": 7,
            "Fish": 8,
        },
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
    entity_description: ViomiSelectDescription

    def __init__(self, coordinator, description: ViomiSelectDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def current_option(self) -> str | None:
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

        if description.active_modes is not None:
            mode = self.coordinator.value("cook_mode")
            if mode not in description.active_modes:
                raise ServiceValidationError(
                    f"{description.key} cannot be set in cook mode {mode}"
                )

        await self.coordinator.async_set_property(
            description.key,
            description.value_map[option],
        )
