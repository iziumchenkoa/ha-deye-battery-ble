"""Deye SE-F16-C battery over Bluetooth, read only."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import DeyeBatteryConfigEntry, DeyeBatteryCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: DeyeBatteryConfigEntry) -> bool:
    """Set up one battery."""
    coordinator = DeyeBatteryCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(
    hass: HomeAssistant, entry: DeyeBatteryConfigEntry
) -> bool:
    """Unload one battery."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
