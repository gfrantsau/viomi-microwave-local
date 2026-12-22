from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity


class PhysicalControlsLocked(ViomiEntity, SwitchEntity):
    """Physical control lock state and command."""

    _attr_translation_key = "physical_controls_locked"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "physical_controls_locked")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.value("physical_controls_locked"))

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_set_property(
            "physical_controls_locked", True
        )

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_set_property(
            "physical_controls_locked", False
        )


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([PhysicalControlsLocked(entry.runtime_data)])
