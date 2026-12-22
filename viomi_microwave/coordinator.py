from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from miio.exceptions import DeviceException
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
    UpdateFailedUnreachable,
)

from .const import CONF_TOKEN, UPDATE_INTERVAL_SECONDS
from .miot_core import ViomiMiotCore
from .spec import ACTION_SPECS, PROPERTY_SPECS, REQUIRED_PROPERTIES

_LOGGER = logging.getLogger(__name__)

POLL_FAILURE_THRESHOLD = 3


class ViomiMicrowaveCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate all state updates for one Viomi microwave."""

    def __init__(self, hass, entry: ConfigEntry) -> None:
        self.host = entry.data[CONF_HOST]
        self.token = entry.data[CONF_TOKEN]
        self.unique_id = entry.unique_id or self.host
        self.core = ViomiMiotCore(
            hass,
            self.host,
            self.token,
            PROPERTY_SPECS,
            ACTION_SPECS,
        )
        self._consecutive_failures = 0

        super().__init__(
            hass,
            _LOGGER,
            name="Viomi Microwave",
            update_interval=timedelta(seconds=UPDATE_INTERVAL_SECONDS),
            config_entry=entry,
            always_update=False,
        )

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            values = await self.core.async_get_properties(REQUIRED_PROPERTIES)
        except (DeviceException, OSError, TimeoutError) as err:
            self._consecutive_failures += 1
            if self.data and self._consecutive_failures < POLL_FAILURE_THRESHOLD:
                _LOGGER.debug(
                    "Viomi Microwave refresh failed (%s/%s): %s",
                    self._consecutive_failures,
                    POLL_FAILURE_THRESHOLD,
                    err,
                )
                return dict(self.data)
            raise UpdateFailedUnreachable(
                f"Viomi Microwave is unreachable: {err}"
            ) from err
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(
                f"Error communicating with Viomi Microwave: {err}"
            ) from err

        self._consecutive_failures = 0

        data = dict(self.data or {})
        data.update(values)
        return data

    def value(self, name: str) -> Any:
        return self.data_or_none.get(name) if self.data_or_none else None

    async def async_set_property(self, name: str, value: Any) -> None:
        if name not in PROPERTY_SPECS:
            raise ValueError(f"Unknown MIoT property: {name}")

        await self.core.async_set_property(name, value)
        # Do not optimistically change coordinator.data. The device may accept
        # the command but normalize, delay, or ignore the requested value.
        await self.async_request_refresh()

    async def async_action(self, name: str, in_list: list[Any] | None = None) -> None:
        if name not in ACTION_SPECS:
            raise ValueError(f"Unknown MIoT action: {name}")

        await self.core.async_action(name, in_list)
        await self.async_request_refresh()
