from __future__ import annotations

import asyncio
from collections.abc import Collection, Mapping
import logging
from typing import Any

from miio import Device
from miio.exceptions import DeviceException

from .spec import MiotActionSpec, MiotPropertySpec

_LOGGER = logging.getLogger(__name__)

MAX_PROPERTIES_PER_REQUEST = 5
SUCCESS_CODES = frozenset({0, 1})
MALFORMED_RESPONSE_ERROR = "byte indices must be integers or slices, not"


class ViomiMiotCore:
    """Local MIoT transport for the Viomi microwave."""

    def __init__(
        self,
        hass,
        host: str,
        token: str,
        properties: Mapping[str, MiotPropertySpec],
        actions: Mapping[str, MiotActionSpec],
    ) -> None:
        self.hass = hass
        self.device = Device(host, token, lazy_discover=False)
        self.properties = properties
        self.actions = actions
        self._io_lock = asyncio.Lock()

    @staticmethod
    def _result_items(response: Any) -> list[dict[str, Any]]:
        """Normalize a raw MiIO result envelope to response items."""
        if isinstance(response, dict):
            items = response.get("result", response)
        else:
            items = response

        if isinstance(items, dict):
            return [items]
        if isinstance(items, list):
            return [item for item in items if isinstance(item, dict)]
        return []

    def _parse_read_response(
        self,
        response: Any,
        requested: Collection[MiotPropertySpec],
    ) -> dict[str, Any]:
        """Return successfully read values from one get_properties response."""
        requested_keys = {spec.key for spec in requested}
        requested_by_iid = {
            (spec.siid, spec.piid): spec.key for spec in requested
        }
        requested_by_did = {spec.did: spec.key for spec in requested}

        result: dict[str, Any] = {}
        for item in self._result_items(response):
            if item.get("code") != 0 or "value" not in item:
                _LOGGER.debug(
                    "Ignoring property response siid=%s piid=%s code=%s: %s",
                    item.get("siid"),
                    item.get("piid"),
                    item.get("code"),
                    item,
                )
                continue

            key = requested_by_iid.get((item.get("siid"), item.get("piid")))
            if key is None:
                key = requested_by_did.get(str(item.get("did", "")))
            if key in requested_keys:
                result[key] = item["value"]

        return result

    def _send(self, command: str, parameters: Any | None = None) -> Any:
        """Send one miIO command and normalize malformed device responses."""
        try:
            return self.device.send(command, parameters)
        except TypeError as err:
            if MALFORMED_RESPONSE_ERROR in str(err) and "str" in str(err):
                raise DeviceException(
                    f"MiIO returned a malformed response: {err}"
                ) from err
            raise

    def _read_batch_sync(self, batch: list[MiotPropertySpec]) -> dict[str, Any]:
        payload = [
            {"did": spec.did, "siid": spec.siid, "piid": spec.piid}
            for spec in batch
        ]
        response = self._send("get_properties", payload)
        _LOGGER.debug("get_properties %s -> %s", payload, response)
        return self._parse_read_response(response, batch)

    def _read_sync(self, required: Collection[str]) -> dict[str, Any]:
        properties = list(self.properties.values())
        required = set(required)
        result: dict[str, Any] = {}

        for start in range(0, len(properties), MAX_PROPERTIES_PER_REQUEST):
            batch = properties[start : start + MAX_PROPERTIES_PER_REQUEST]
            try:
                result.update(self._read_batch_sync(batch))
            except (DeviceException, OSError, TimeoutError) as err:
                _LOGGER.debug(
                    "get_properties batch failed for %s: %s",
                    [spec.key for spec in batch],
                    err,
                )

        missing_required = required - result.keys()
        if missing_required:
            raise DeviceException(
                "Required MIoT properties were not read: "
                + ", ".join(sorted(missing_required))
            )

        return result

    async def async_get_properties(
        self,
        required: Collection[str],
    ) -> dict[str, Any]:
        """Read all configured properties from the device."""
        async with self._io_lock:
            return await self.hass.async_add_executor_job(
                self._read_sync, required
            )

    @staticmethod
    def _is_code_less_write_ack(
        request: dict[str, Any], response: dict[str, Any]
    ) -> bool:
        if "code" in response or response.get("error") is not None:
            return False
        if response.get("siid") != request.get("siid"):
            return False
        if response.get("piid") != request.get("piid"):
            return False
        if "did" in response and response.get("did") != request.get("did"):
            return False
        if "value" in response and response.get("value") != request.get("value"):
            return False
        return True

    @staticmethod
    def _is_code_less_action_ack(
        request: dict[str, Any], response: dict[str, Any]
    ) -> bool:
        if "code" in response or response.get("error") is not None:
            return False
        if response.get("siid") != request.get("siid"):
            return False
        if response.get("aiid") != request.get("aiid"):
            return False
        if "did" in response and response.get("did") != request.get("did"):
            return False
        return True

    def _set_sync(self, values: Mapping[str, Any]) -> None:
        payload = []
        for name, value in values.items():
            try:
                spec = self.properties[name]
            except KeyError as err:
                raise ValueError(f"Unknown MIoT property: {name}") from err
            payload.append(
                {
                    "did": spec.did,
                    "siid": spec.siid,
                    "piid": spec.piid,
                    "value": value,
                }
            )

        response = self._send("set_properties", payload)
        _LOGGER.debug("set_properties %s -> %s", payload, response)

        items = self._result_items(response)
        if not items:
            raise DeviceException("MIoT property write returned no response")

        if len(payload) == 1:
            for item in items:
                code = item.get("code")
                if code is not None:
                    if code in SUCCESS_CODES:
                        return
                    raise DeviceException(
                        f"MIoT property write rejected (code={code}): {response}"
                    )
                if self._is_code_less_write_ack(payload[0], item):
                    return

            raise DeviceException(
                f"MIoT property write was not acknowledged: {response}"
            )

        pending = {
            (request["siid"], request["piid"]): request for request in payload
        }
        acknowledged = set()

        for item in items:
            key = (item.get("siid"), item.get("piid"))
            request = pending.get(key)
            if request is None:
                continue

            code = item.get("code")
            if code is not None:
                if code not in SUCCESS_CODES:
                    raise DeviceException(
                        "MIoT property write rejected "
                        f"(siid={request['siid']}, piid={request['piid']}, "
                        f"code={code}): {response}"
                    )
                acknowledged.add(key)
                continue

            if self._is_code_less_write_ack(request, item):
                acknowledged.add(key)

        if acknowledged != set(pending):
            missing = sorted(set(pending) - acknowledged)
            raise DeviceException(
                f"MIoT property write was not acknowledged for {missing}: {response}"
            )

    async def async_set_properties(self, values: Mapping[str, Any]) -> None:
        """Set multiple configured MIoT properties in one request."""
        if not values:
            return

        async with self._io_lock:
            await self.hass.async_add_executor_job(self._set_sync, values)

    async def async_set_property(self, name: str, value: Any) -> None:
        """Set one configured MIoT property."""
        await self.async_set_properties({name: value})

    def _action_sync(
        self,
        spec: MiotActionSpec,
        in_list: list[Any],
    ) -> None:
        payload = {
            "did": f"action-{spec.siid}-{spec.aiid}",
            "siid": spec.siid,
            "aiid": spec.aiid,
            "in": in_list,
        }
        response = self._send("action", payload)
        _LOGGER.debug("action %s.%s -> %s", spec.siid, spec.aiid, response)

        items = self._result_items(response)
        if not items:
            raise DeviceException("MIoT action returned no response")

        for item in items:
            code = item.get("code")
            if code is not None:
                if code in SUCCESS_CODES:
                    return
                raise DeviceException(
                    f"MIoT action rejected (code={code}): {response}"
                )
            if self._is_code_less_action_ack(payload, item):
                return

        raise DeviceException(f"MIoT action was not acknowledged: {response}")

    async def async_action(
        self,
        name: str,
        in_list: list[Any] | None = None,
    ) -> None:
        """Execute one configured MIoT action."""
        try:
            spec = self.actions[name]
        except KeyError as err:
            raise ValueError(f"Unknown MIoT action: {name}") from err

        params = list(in_list or [])
        async with self._io_lock:
            await self.hass.async_add_executor_job(
                self._action_sync, spec, params
            )
