"""Polls the battery: connect, read, disconnect."""

import asyncio
import logging
from datetime import timedelta
from typing import Any

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection
from homeassistant.components.bluetooth import async_ble_device_from_address
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .protocol import ProtocolError, read_battery

_LOGGER = logging.getLogger(__name__)
READ_ERRORS = (BleakError, ProtocolError, TimeoutError)
POLL_INTERVAL = timedelta(seconds=30)
POLL_TIMEOUT = 50
# One failed Bluetooth connection is normal: keep the last values for this many polls.
MAX_MISSES = 4

type DeyeBatteryConfigEntry = ConfigEntry[DeyeBatteryCoordinator]


async def async_read(hass: HomeAssistant, address: str, name: str) -> dict[str, Any]:
    """Connect once, read everything and free the battery for the Deye app."""
    device = async_ble_device_from_address(hass, address, connectable=True)
    if device is None:
        raise ProtocolError("battery is out of Bluetooth range")
    async with asyncio.timeout(POLL_TIMEOUT):
        client = await establish_connection(
            BleakClientWithServiceCache, device, name, max_attempts=2
        )
        try:
            data, raw = await read_battery(client, name)
        finally:
            await client.disconnect()
    _LOGGER.debug("raw %s", [part.hex() for part in raw])
    return data


class DeyeBatteryCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Reads one battery."""

    config_entry: DeyeBatteryConfigEntry

    def __init__(self, hass: HomeAssistant, entry: DeyeBatteryConfigEntry) -> None:
        """Remember which battery to read."""
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name="Deye Battery BLE",
            update_interval=POLL_INTERVAL,
        )
        self.address: str = entry.data["address"]
        self.ble_name: str = entry.data["name"]
        self._misses = 0

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            data = await async_read(self.hass, self.address, self.ble_name)
        except READ_ERRORS as err:
            self._misses += 1
            if self.data and self._misses < MAX_MISSES:
                _LOGGER.debug("missed poll %s: %s", self._misses, err)
                return self.data
            raise UpdateFailed(f"{type(err).__name__}: {err}") from err
        self._misses = 0
        return data
