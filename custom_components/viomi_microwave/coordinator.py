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
from .pending_state import PendingPropertyState
from .spec import (
    ACTION_SPECS,
    DEFAULT_MODE_TARGET_TIMES,
    MODE_MICROWAVE,
    MODE_QUICK_START,
    PROPERTY_SPECS,
    REQUIRED_PROPERTIES,
    STATUS_BUSY,
    STATUS_COMPLETED,
    STATUS_IDLE,
    TIME_MAX_SECONDS,
)
from .target_time_session import (
    DEFAULT_TARGET_TIME,
    resolve_target_time,
    should_reset_target_time,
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
        self._pending_properties = PendingPropertyState()
        self._selected_cook_mode = MODE_QUICK_START
        self._quick_start_after_cancel = False
        self._target_time_reset_pending = False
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

        raw_cook_mode = values.get("cook_mode")
        if self._quick_start_after_cancel:
            self._selected_cook_mode = MODE_QUICK_START
            data["cook_mode"] = MODE_MICROWAVE
        elif raw_cook_mode != MODE_MICROWAVE:
            self._selected_cook_mode = raw_cook_mode
        elif self._selected_cook_mode not in (MODE_QUICK_START, MODE_MICROWAVE):
            self._selected_cook_mode = MODE_MICROWAVE

        status = values.get("status")
        door_state = values.get("door_state")

        if should_reset_target_time(status, door_state):
            self._target_time_reset_pending = True
            self._pending_properties.clear("target_time")

        data["target_time"] = resolve_target_time(
            self._target_time_reset_pending,
            values.get("target_time"),
        )
        if (
            status in (STATUS_IDLE, STATUS_COMPLETED)
            and self._target_time_migration_pending
        ):
            await self._migrate_legacy_target_time(data, values.get("target_time"))

        return self._pending_properties.resolve(data)

    def value(self, name: str) -> Any:
        return self.data_or_none.get(name) if self.data_or_none else None

    def cook_mode_option(self) -> int | None:
        """Return the user-facing cook mode selection."""
        return self._selected_cook_mode

    def is_quick_start(self) -> bool:
        return self._selected_cook_mode == MODE_QUICK_START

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

        published = {name: value}

        if name == "cook_mode":
            self._quick_start_after_cancel = False
            self._selected_cook_mode = value

        if name == "target_time" and self._target_time_migration_pending:
            self._target_time_migration_pending = False
            self.hass.config_entries.async_update_entry(
                self._entry,
                data={
                    **self._entry.data,
                    CONF_TARGET_TIME_MIGRATION: TARGET_TIME_STATE_VERSION,
                },
            )

        if name == "cook_mode" and value == MODE_QUICK_START:
            await self.core.async_set_properties(
                {
                    "cook_mode": MODE_MICROWAVE,
                    "heat_level": 5,
                    "target_time": DEFAULT_TARGET_TIME,
                }
            )
            published = {
                "cook_mode": MODE_MICROWAVE,
                "heat_level": 5,
                "target_time": DEFAULT_TARGET_TIME,
            }
            self._target_time_reset_pending = False
            self._target_time_migration_pending = False
            self.hass.config_entries.async_update_entry(
                self._entry,
                data={
                    **self._entry.data,
                    CONF_TARGET_TIME_MIGRATION: TARGET_TIME_STATE_VERSION,
                },
            )
        else:
            await self.core.async_set_property(name, value)

            if name == "cook_mode":
                default_target_time = DEFAULT_MODE_TARGET_TIMES.get(value)
                if default_target_time is not None:
                    self._target_time_reset_pending = False
                    self._target_time_migration_pending = False
                    published["target_time"] = default_target_time
                    self.hass.config_entries.async_update_entry(
                        self._entry,
                        data={
                            **self._entry.data,
                            CONF_TARGET_TIME_MIGRATION: TARGET_TIME_STATE_VERSION,
                        },
                    )

        for property_name, property_value in published.items():
            self._pending_properties.set(property_name, property_value)

        data = dict(self.data or {})
        data.update(published)
        self.async_set_updated_data(data)
        await self.async_request_refresh()

    async def async_extend_cooking(self) -> None:
        if not self.is_quick_start():
            raise ValueError("Extend cooking is only available in Quick Start")

        if self.value("status") != STATUS_BUSY:
            raise ValueError("Extend cooking is only available while cooking")

        target_time = self.value("target_time")
        if target_time is None:
            raise ValueError("Target time is unavailable")

        current_target = int(target_time)
        new_target_time = min(current_target + 30, TIME_MAX_SECONDS)
        if new_target_time == current_target:
            return

        await self.core.async_set_property("target_time", new_target_time)
        self._target_time_reset_pending = False
        self._pending_properties.set("target_time", new_target_time)

        data = dict(self.data or {})
        data["target_time"] = new_target_time
        self.async_set_updated_data(data)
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
            self._quick_start_after_cancel = True
            self._selected_cook_mode = MODE_QUICK_START
            self._target_time_reset_pending = True
            self._pending_properties.clear("target_time")
            data = dict(self.data or {})
            data["cook_mode"] = MODE_MICROWAVE
            data["target_time"] = DEFAULT_TARGET_TIME
            self.async_set_updated_data(data)
        await self.async_request_refresh()
