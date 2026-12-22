from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MODEL


class ViomiEntity(CoordinatorEntity):
    """Base entity backed by the shared Viomi coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        uid = coordinator.unique_id
        self._attr_unique_id = f"{uid}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, uid)},
            name="Viomi Microwave",
            manufacturer="Viomi",
            model=MODEL,
        )
