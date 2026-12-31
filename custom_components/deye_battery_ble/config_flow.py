"""Setup: pick a battery that Home Assistant hears over Bluetooth."""

import logging
from typing import Any

import voluptuous as vol
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN, NAME_PATTERN
from .coordinator import READ_ERRORS, async_read

_LOGGER = logging.getLogger(__name__)


class DeyeBatteryFlow(ConfigFlow, domain=DOMAIN):
    """Adds one battery."""

    VERSION = 1

    def __init__(self) -> None:
        """Start with no batteries found."""
        self._found: dict[str, str] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """Handle a battery that Home Assistant discovered."""
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        if not NAME_PATTERN.fullmatch(discovery_info.name or ""):
            return self.async_abort(reason="not_supported")
        self._found = {discovery_info.address: discovery_info.name}
        self.context["title_placeholders"] = {"name": discovery_info.name}
        return await self.async_step_user()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Choose a battery and check that it answers."""
        errors: dict[str, str] = {}
        if user_input is not None:
            address = user_input["address"]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            name = self._found[address]
            try:
                await async_read(self.hass, address, name)
            except READ_ERRORS as err:
                _LOGGER.warning("Could not read %s: %s", name, err)
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=name, data={"address": address, "name": name}
                )
        if not self._found:
            configured = self._async_current_ids()
            self._found = {
                info.address: info.name
                for info in async_discovered_service_info(self.hass, connectable=True)
                if info.address not in configured
                and NAME_PATTERN.fullmatch(info.name or "")
            }
        if not self._found:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("address", default=next(iter(self._found))): vol.In(
                        self._found
                    )
                }
            ),
            errors=errors,
        )
