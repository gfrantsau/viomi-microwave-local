from __future__ import annotations

from dataclasses import dataclass
import math

from homeassistant.components.number import NumberEntity, NumberEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .recipes import (
    RECIPE_PARAMETER_QUANTITY,
    RECIPE_PARAMETER_WEIGHT,
    get_recipe,
    is_recipe_value_valid,
)
from .spec import (
    DEFROST_WEIGHT_MAX_G,
    DEFROST_WEIGHT_MIN_G,
    DEFROST_WEIGHT_STEP_G,
    MODE_COMBO_1,
    MODE_COMBO_2,
    MODE_DEFROST_TIME,
    MODE_DEFROST_WEIGHT,
    MODE_MICROWAVE,
    MODE_QUICK_START,
    MODE_RECIPE,
    MODE_ROAST,
    STATUS_BUSY,
    STATUS_PAUSED,
        TIME_MAX_SECONDS,
    TIME_MIN_SECONDS,
    TIME_STEP_SECONDS,
)


@dataclass(frozen=True, kw_only=True)
class ViomiNumberDescription(NumberEntityDescription):
    active_modes: tuple[int, ...] | None = None


DESCRIPTIONS = [
    ViomiNumberDescription(
        key="target_time",
        translation_key="target_time",
        native_min_value=TIME_MIN_SECONDS,
        native_max_value=TIME_MAX_SECONDS,
        native_step=TIME_STEP_SECONDS,
        active_modes=(
            MODE_QUICK_START,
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
        active_modes=(MODE_RECIPE, MODE_DEFROST_WEIGHT),
    ),
    ViomiNumberDescription(
        key="target_cooking_measure",
        translation_key="target_cooking_measure",
        native_min_value=1,
        native_max_value=3,
        native_step=1,
        native_unit_of_measurement="cups",
        active_modes=(MODE_RECIPE,),
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        ViomiNumber(entry.runtime_data, description)
        for description in DESCRIPTIONS
    )


class ViomiNumber(ViomiEntity, NumberEntity):
    """MIoT numeric property with mode-aware capabilities."""

    entity_description: ViomiNumberDescription

    def __init__(self, coordinator, description: ViomiNumberDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        if not super().available:
            return False

        mode = self.coordinator.value("cook_mode")
        if self.entity_description.key == "target_time":
            status = self.coordinator.value("status")
            if self.coordinator.is_quick_start():
                return status in (STATUS_BUSY, STATUS_PAUSED)
            if status in (STATUS_BUSY, STATUS_PAUSED):
                return True

        if self.entity_description.key == "target_cooking_measure":
            recipe = get_recipe(self.coordinator.value("menu_order"))
            return mode == MODE_RECIPE and recipe is not None and (
                recipe.parameter == RECIPE_PARAMETER_QUANTITY
            )

        if self.entity_description.key == "cooking_weight":
            if mode == MODE_DEFROST_WEIGHT:
                return True
            recipe = get_recipe(self.coordinator.value("menu_order"))
            return mode == MODE_RECIPE and recipe is not None and (
                recipe.parameter == RECIPE_PARAMETER_WEIGHT
            )

        active_modes = self.entity_description.active_modes
        return active_modes is None or mode in active_modes

    def _limits(self) -> tuple[float, float, float]:
        key = self.entity_description.key
        mode = self.coordinator.value("cook_mode")

        if key == "target_time":
            return TIME_MIN_SECONDS, TIME_MAX_SECONDS, TIME_STEP_SECONDS

        if key == "target_cooking_measure":
            return 1, 3, 1

        if key == "cooking_weight":
            if mode == MODE_DEFROST_WEIGHT:
                return (
                    DEFROST_WEIGHT_MIN_G,
                    DEFROST_WEIGHT_MAX_G,
                    DEFROST_WEIGHT_STEP_G,
                )

            recipe = get_recipe(self.coordinator.value("menu_order"))
            if recipe and recipe.parameter == RECIPE_PARAMETER_WEIGHT:
                values = recipe.values
                if len(values) == 1:
                    return float(values[0]), float(values[0]), 1
                return float(values[0]), float(values[-1]), float(
                    values[1] - values[0]
                )

        description = self.entity_description
        return (
            description.native_min_value,
            description.native_max_value,
            description.native_step,
        )

    @property
    def native_min_value(self) -> float:
        return self._limits()[0]

    @property
    def native_max_value(self) -> float:
        return self._limits()[1]

    @property
    def native_step(self) -> float:
        return self._limits()[2]

    @property
    def native_value(self) -> float | None:
        value = self.coordinator.value(self.entity_description.key)
        if value is None:
            return None

        if self.entity_description.key == "target_time" and int(value) == 0:
            return None

        return float(value)

    async def async_set_native_value(self, value: float) -> None:
        if not math.isfinite(value):
            raise ServiceValidationError("Number value must be finite")

        description = self.entity_description
        if not self.available:
            raise ServiceValidationError(
                f"{description.key} is not available in the current cook mode"
            )

        minimum, maximum, step = self._limits()
        if not minimum <= value <= maximum:
            raise ServiceValidationError(
                f"Number value must be between {minimum} and {maximum}"
            )

        if not math.isclose(value, round(value), rel_tol=0, abs_tol=1e-9):
            raise ServiceValidationError("Number value must be an integer")

        integer_value = int(round(value))
        if not math.isclose(
            (integer_value - int(minimum)) / step,
            round((integer_value - int(minimum)) / step),
            rel_tol=0,
            abs_tol=1e-9,
        ):
            raise ServiceValidationError(
                f"Number value does not match the native step of {step:g}"
            )

        if description.key == "cooking_weight":
            mode = self.coordinator.value("cook_mode")
            if mode == MODE_DEFROST_WEIGHT:
                if integer_value < DEFROST_WEIGHT_MIN_G:
                    raise ServiceValidationError(
                        f"Defrost weight must be at least {DEFROST_WEIGHT_MIN_G} g"
                    )
            elif mode == MODE_RECIPE and not is_recipe_value_valid(
                self.coordinator.value("menu_order"), integer_value
            ):
                raise ServiceValidationError(
                    "Cooking weight is not supported by the selected recipe"
                )

        if (
            description.key == "target_cooking_measure"
            and integer_value not in (1, 2, 3)
        ):
            raise ServiceValidationError("Beverage quantity must be 1, 2, or 3 cups")

        await self.coordinator.async_set_property(
            description.key,
            integer_value,
        )
