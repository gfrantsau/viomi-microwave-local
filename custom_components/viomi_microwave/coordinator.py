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
    STATUS_PAUSED,
)
from .target_time_session import (
    DEFAULT_TARGET_TIME,
    TargetTimeSession,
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
        self._target_time_session = TargetTimeSession()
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
        data["target_time"] = normalize_target_time(values.get("target_time"))

        status = values.get("status")
        if (
            status in (STATUS_IDLE, STATUS_COMPLETED)
            and self._target_time_migration_pending
        ):
            await self._migrate_legacy_target_time(data, values.get("target_time"))
        elif self._target_time_session.pending_restore is not None:
            await self._maintain_pending_restore(data, values.get("target_time"))
        elif status in (STATUS_PAUSED, STATUS_IDLE, STATUS_COMPLETED):
            await self._restore_target_time_session(data)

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

    async def _maintain_pending_restore(
        self,
        data: dict[str, Any],
        raw_target_time: Any,
    ) -> bool:
        target_time = self._target_time_session.pending_restore
        if target_time is None:
            return False

        data["target_time"] = target_time
        if target_time_matches(raw_target_time, target_time):
            self._target_time_session.confirm_restore(raw_target_time)
            return True

        try:
            await self.core.async_set_property("target_time", target_time)
        except (DeviceException, OSError, TimeoutError) as err:
            _LOGGER.debug(
                "Unable to restore Viomi Microwave target time to %s seconds: %s",
                target_time,
                err,
            )
            return False

        return False

    async def _restore_target_time_session(
        self,
        data: dict[str, Any] | None = None,
    ) -> bool:
        target_time = self._target_time_session.request_restore()
        if target_time is None:
            return False

        if data is not None:
            data["target_time"] = target_time

        try:
            await self.core.async_set_property("target_time", target_time)
        except (DeviceException, OSError, TimeoutError) as err:
            _LOGGER.debug(
                "Unable to restore Viomi Microwave target time to %s seconds: %s",
                target_time,
                err,
            )
            return False

        return True

    async def async_set_property(self, name: str, value: Any) -> None:
        if name not in PROPERTY_SPECS:
            raise ValueError(f"Unknown MIoT property: {name}")

        if name == "target_time":
            self._target_time_session.cancel_pending_restore()
            if (
                self._target_time_migration_pending
                and target_time_matches(value, DEFAULT_TARGET_TIME)
            ):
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

        if name in ("start_cook", "resume_cook"):
            baseline = self._target_time_session.begin(self.value("target_time"))
            try:
                await self.core.async_set_property("target_time", baseline)
                await self.core.async_action(name, in_list)
            except Exception:
                self._target_time_session.clear()
                raise
            await self.async_request_refresh()
            return

        await self.core.async_action(name, in_list)

        if name in ("pause", "cancel_cooking"):
            await self._restore_target_time_session()

        await self.async_request_refresh()
