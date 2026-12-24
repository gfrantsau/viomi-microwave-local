from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .spec import (
    ACTION_SPECS,
    STATUS_BUSY,
    STATUS_COMPLETED,
    STATUS_IDLE,
    STATUS_PAUSED,
)


class ExtendCookingButton(ViomiEntity, ButtonEntity):
    """Extend Quick Start cooking by 30 seconds."""

    def __init__(self, coordinator):
        super().__init__(coordinator, "extend_cooking")
        self._attr_translation_key = "extend_cooking"

    @property
    def available(self) -> bool:
        return (
            super().available
            and self.coordinator.is_quick_start()
            and self.coordinator.value("status") == STATUS_BUSY
        )

    async def async_press(self) -> None:
        await self.coordinator.async_extend_cooking()


class MicrowaveButton(ViomiEntity, ButtonEntity):
    """MIoT action exposed as a Home Assistant button."""

    def __init__(self, coordinator, key: str, translation_key: str):
        super().__init__(coordinator, key)
        self._attr_translation_key = translation_key

    @property
    def available(self) -> bool:
        if not super().available:
            return False

        if not self.coordinator.is_quick_start():
            return True

        status = self.coordinator.value("status")
        if self._key == "start_cook":
            return status in (STATUS_IDLE, STATUS_PAUSED, STATUS_COMPLETED)
        if self._key == "pause":
            return status == STATUS_BUSY
        if self._key == "resume_cook":
            return False
        if self._key == "cancel_cooking":
            return status in (STATUS_BUSY, STATUS_PAUSED)

        return True

    async def async_press(self) -> None:
        action = self._key
        if (
            self._key == "start_cook"
            and self.coordinator.is_quick_start()
            and self.coordinator.value("status") == STATUS_PAUSED
        ):
            action = "resume_cook"
        await self.coordinator.async_action(action)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [
            *(MicrowaveButton(coordinator, key, key) for key in ACTION_SPECS),
            ExtendCookingButton(coordinator),
        ]
    )
