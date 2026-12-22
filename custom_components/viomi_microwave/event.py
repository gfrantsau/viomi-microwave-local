from __future__ import annotations

from typing import override

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .spec import STATUS_COMPLETED


class CookingFinishedEvent(ViomiEntity, EventEntity):
    """Emit an event when the microwave enters the completed state."""

    _attr_translation_key = "cooking_finished"
    _attr_event_types = ["cooking-finished"]

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "cooking_finished")
        self._last_status = coordinator.value("status")

    @property
    def available(self) -> bool:
        """Keep the last-event entity available after initialization.

        This entity represents the most recent event, not a live device value.
        A temporary polling failure must not erase or rewrite the last event.
        """
        return self._last_status is not None

    @callback
    @override
    def _handle_coordinator_update(self) -> None:
        status = self.coordinator.value("status")
        if status == STATUS_COMPLETED and self._last_status != STATUS_COMPLETED:
            self._trigger_event(event_type="cooking-finished")
            self.async_write_ha_state()

        if status is not None:
            self._last_status = status


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([CookingFinishedEvent(entry.runtime_data)])
