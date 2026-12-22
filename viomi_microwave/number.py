from __future__ import annotations

from dataclasses import dataclass
import math

from homeassistant.components.number import NumberEntity, NumberEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfMass, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .spec import (
    MODE_DEFROST_TIME,
    MODE_DEFROST_WEIGHT,
    MODE_MICROWAVE,
    MODE_RECIPE,
    MODE_ROAST,
    MODE_COMBO_1,
    MODE_COMBO_2,
)


@dataclass(frozen=True, kw_only=True)
class ViomiNumberDescription(NumberEntityDescription):
    active_modes: tuple[int, ...] | None = None


DESCRIPTIONS = [
    ViomiNumberDescription(
        key="target_time",
        translation_key="target_time",
        native_min_value=0,
        native_max_value=3600,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        active_modes=(
            MODE_MICROWAVE,
            MODE_ROAST,
            MODE_COMBO_1,
            MODE_COMBO_2,
            MODE_DEFROST_TIME,
        ),
    ),
    ViomiNumberDescription(
        key="cooking_weight",
        translation_key="cooking_weight",
        native_min_value=50,
        native_max_value=1500,
        native_step=50,
        native_unit_of_measurement=UnitOfMass.GRAMS,
        active_modes=(MODE_DEFROST_WEIGHT,),
    ),
    ViomiNumberDescription(
        key="target_cooking_measure",
        translation_key="target_cooking_measure",
        native_min_value=1,
        native_max_value=3,
        native_step=1,
        active_modes=(MODE_RECIPE,),
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        ViomiNumber(entry.runtime_data, description) for description in DESCRIPTIONS
    )


class ViomiNumber(ViomiEntity, NumberEntity):
    entity_description: ViomiNumberDescription

    def __init__(self, coordinator, description: ViomiNumberDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | None:
        value = self.coordinator.value(self.entity_description.key)
        return float(value) if value is not None else None

    async def async_set_native_value(self, value: float) -> None:
        if not math.isfinite(value):
            raise ServiceValidationError("Number value must be finite")

        description = self.entity_description
        if not (
            description.native_min_value
            <= value
            <= description.native_max_value
        ):
            raise ServiceValidationError(
                f"Number value must be between {description.native_min_value} "
                f"and {description.native_max_value}"
            )

        if description.native_step:
            position = (
                value - description.native_min_value
            ) / description.native_step
            if not math.isclose(position, round(position), rel_tol=0, abs_tol=1e-7):
                raise ServiceValidationError(
                    "Number value does not match the native step"
                )

        if description.active_modes is not None:
            mode = self.coordinator.value("cook_mode")
            if mode not in description.active_modes:
                raise ServiceValidationError(
                    f"{description.key} cannot be set in cook mode {mode}"
                )

        if not math.isclose(value, round(value), rel_tol=0, abs_tol=1e-9):
            raise ServiceValidationError("Number value must be an integer")

        await self.coordinator.async_set_property(
            description.key,
            int(round(value)),
        )
