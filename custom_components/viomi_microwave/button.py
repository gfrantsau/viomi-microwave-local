from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .spec import ACTION_SPECS


class MicrowaveButton(ViomiEntity, ButtonEntity):
    """MIoT action exposed as a Home Assistant button."""

    def __init__(self, coordinator, key: str, translation_key: str):
        super().__init__(coordinator, key)
        self._attr_translation_key = translation_key

    async def async_press(self) -> None:
        await self.coordinator.async_action(self._key)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        MicrowaveButton(coordinator, key, key) for key in ACTION_SPECS
    )
