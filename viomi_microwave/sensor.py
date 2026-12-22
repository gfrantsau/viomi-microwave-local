from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .entity import ViomiEntity
from .spec import STATUS_BUSY, STATUS_COMPLETED, STATUS_IDLE, STATUS_PAUSED

STATUS = {
    STATUS_IDLE: "Idle",
    STATUS_BUSY: "Busy",
    STATUS_PAUSED: "Paused",
    STATUS_COMPLETED: "Completed",
}
DOOR = {1: "Open", 2: "Closed"}
TURN = {1: "No Need Turn Over", 2: "Need Turn Over"}

DESCRIPTIONS = [
    SensorEntityDescription(
        key="status",
        translation_key="status",
        device_class=SensorDeviceClass.ENUM,
    ),
    SensorEntityDescription(
        key="left_time",
        translation_key="time_left",
        native_unit_of_measurement=UnitOfTime.SECONDS,
    ),
    SensorEntityDescription(key="fault", translation_key="fault"),
    SensorEntityDescription(
        key="door_state",
        translation_key="door_state",
        device_class=SensorDeviceClass.ENUM,
    ),
    SensorEntityDescription(
        key="turn_reminder",
        translation_key="turn_reminder",
        device_class=SensorDeviceClass.ENUM,
    ),
]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities(
        ViomiSensor(entry.runtime_data, description)
        for description in DESCRIPTIONS
    )


class ViomiSensor(ViomiEntity, SensorEntity):
    entity_description: SensorEntityDescription

    def __init__(self, coordinator, description: SensorEntityDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

        if description.key == "status":
            self._attr_options = list(STATUS.values())
        elif description.key == "door_state":
            self._attr_options = list(DOOR.values())
        elif description.key == "turn_reminder":
            self._attr_options = list(TURN.values())

    @property
    def native_value(self) -> Any:
        value = self.coordinator.value(self.entity_description.key)
        if self.entity_description.key == "status":
            return STATUS.get(value)
        if self.entity_description.key == "door_state":
            return DOOR.get(value)
        if self.entity_description.key == "turn_reminder":
            return TURN.get(value)
        return value
