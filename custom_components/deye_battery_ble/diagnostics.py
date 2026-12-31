"""Diagnostics without the serial number and the Bluetooth address."""

from typing import Any

from homeassistant.core import HomeAssistant

from .coordinator import DeyeBatteryConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: DeyeBatteryConfigEntry
) -> dict[str, Any]:
    """Return the last values and whether the last poll worked."""
    coordinator = entry.runtime_data
    return {
        "last_update_success": coordinator.last_update_success,
        "data": coordinator.data,
    }
