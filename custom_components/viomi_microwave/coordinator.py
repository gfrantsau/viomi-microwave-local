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

from .const import (
    CONF_TARGET_TIME_MIGRATION,
    CONF_TOKEN,
    TARGET_TIME_STATE_VERSION,
    UPDATE_INTERVAL_SECONDS,
)
from .miot_core import ViomiMiotCore
from .spec import (
    ACTION_SPECS,
    PROPERTY_SPECS,
    REQUIRED_PROPERTIES,
    STATUS_COMPLETED,
    STATUS_IDLE,
)
from .target_time_session import (
    DEFAULT_TARGET_TIME,
    normalize_target_time,
    target_time_matches,
)

_LOGGER = logging.getLogger(__name__)

POLL_FAILURE_THRESHOLD = 3


class ViomiMicrowaveCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinate all state updates for one Viomi microwave."""

    def __init__(self, hass, entry: ConfigEntry) -> None:
        self.host = entry.data[CONF_HOST]
        self.token = entry.data[CONF_TOKEN]
        self.unique_id = entry.unique_id or self.host
        self._entry = entry
        self.core = ViomiMiotCore(
            hass,
            self.host,
            self.token,
            PROPERTY_SPECS,
            ACTION_SPECS,
        )
        self._consecutive_failures = 0
        self._target_time_reset_pending = False
        self._target_time_reset_ready = False
        self._target_time_migration_pending = (
            entry.data.get(CONF_TARGET_TIME_MIGRATION) != TARGET_TIME_STATE_VERSION
        )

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

        status = values.get("status")
        device_target_time = normalize_target_time(values.get("target_time"))

        if self._target_time_reset_pending:
            if status in (STATUS_IDLE, STATUS_COMPLETED):
                self._target_time_reset_ready = True
                data["target_time"] = DEFAULT_TARGET_TIME
            elif device_target_time == DEFAULT_TARGET_TIME:
                data["target_time"] = DEFAULT_TARGET_TIME
                self._target_time_reset_pending = False
                self._target_time_reset_ready = False
            elif self._target_time_reset_ready:
                data["target_time"] = device_target_time
                self._target_time_reset_pending = False
                self._target_time_reset_ready = False
            else:
                data["target_time"] = DEFAULT_TARGET_TIME
        else:
            data["target_time"] = device_target_time
        if (
            status in (STATUS_IDLE, STATUS_COMPLETED)
            and self._target_time_migration_pending
        ):
            await self._migrate_legacy_target_time(data, values.get("target_time"))
        return data

    def value(self, name: str) -> Any:
        return self.data_or_none.get(name) if self.data_or_none else None

    async def _migrate_legacy_target_time(
        self,
        data: dict[str, Any],
        raw_target_time: Any,
    ) -> bool:
        data["target_time"] = DEFAULT_TARGET_TIME

        if target_time_matches(raw_target_time, DEFAULT_TARGET_TIME):
            self._target_time_migration_pending = False
            self.hass.config_entries.async_update_entry(
                self._entry,
                data={
                    **self._entry.data,
                    CONF_TARGET_TIME_MIGRATION: TARGET_TIME_STATE_VERSION,
                },
            )
            return True

        try:
            await self.core.async_set_property("target_time", DEFAULT_TARGET_TIME)
        except (DeviceException, OSError, TimeoutError) as err:
            _LOGGER.debug(
                "Unable to migrate Viomi Microwave target time to %s seconds: %s",
                DEFAULT_TARGET_TIME,
                err,
            )
            return False

        _LOGGER.debug(
            "Requested Viomi Microwave target time migration to %s seconds",
            DEFAULT_TARGET_TIME,
        )
        return False

    async def async_set_property(self, name: str, value: Any) -> None:
        if name not in PROPERTY_SPECS:
            raise ValueError(f"Unknown MIoT property: {name}")

        if name == "target_time":
            self._target_time_reset_pending = False
            self._target_time_reset_ready = False

        if name == "target_time" and self._target_time_migration_pending:
            self._target_time_migration_pending = False
            self.hass.config_entries.async_update_entry(
                self._entry,
                data={
                    **self._entry.data,
                    CONF_TARGET_TIME_MIGRATION: TARGET_TIME_STATE_VERSION,
                },
            )

        await self.core.async_set_property(name, value)
        await self.async_request_refresh()

    async def async_action(
        self,
        name: str,
        in_list: list[Any] | None = None,
    ) -> None:
        if name not in ACTION_SPECS:
            raise ValueError(f"Unknown MIoT action: {name}")

        await self.core.async_action(name, in_list)
        if name == "cancel_cooking":
            self._target_time_reset_pending = True
            self._target_time_reset_ready = False
        await self.async_request_refresh()
