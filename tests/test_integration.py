"""Setup, sensors and the config flow inside Home Assistant."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.deye_battery_ble.const import DOMAIN
from custom_components.deye_battery_ble.coordinator import MAX_MISSES
from custom_components.deye_battery_ble.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.deye_battery_ble.protocol import ProtocolError

from .fake import ADDRESS, NAME, FakeClient

BASE = "custom_components.deye_battery_ble"
FOLDER = Path(__file__).parent.parent / BASE.replace(".", "/")
INFO = SimpleNamespace(address=ADDRESS, name=NAME)


@pytest.fixture(autouse=True)
def battery(hass, enable_custom_integrations):
    """Put a fake battery in range, without a real Bluetooth adapter."""
    hass.config.components.update(
        {"bluetooth", "bluetooth_adapters", "frontend", "http"}
    )
    hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
    clients = []

    async def connect(*args, **kwargs):
        clients.append(FakeClient())
        return clients[-1]

    with (
        patch(f"{BASE}.coordinator.async_ble_device_from_address", return_value=INFO),
        patch(f"{BASE}.coordinator.establish_connection", connect),
        patch(f"{BASE}.config_flow.async_discovered_service_info", return_value=[INFO]),
        patch(f"{BASE}.add_extra_js_url") as add_card,
        patch("homeassistant.setup.async_process_deps_reqs"),
    ):
        yield SimpleNamespace(clients=clients, add_card=add_card)


async def _setup(hass):
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS, "name": NAME}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def test_sensors(hass, battery):
    entry = await _setup(hass)
    states = {s.name: s for s in hass.states.async_all("sensor")}
    assert len(states) == 30
    assert states["Deye Battery Charge"].state == "57.4"
    assert states["Deye Battery Power"].state == "-632"
    assert states["Deye Battery Cell 16"].state == "3.297"
    assert all(client.disconnected for client in battery.clients)
    report = json.dumps(await async_get_config_entry_diagnostics(hass, entry))
    assert NAME[3:] not in report
    assert ADDRESS not in report
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_card_is_served(hass, battery):
    await _setup(hass)
    (path,) = hass.http.async_register_static_paths.await_args.args[0]
    assert Path(path.path).is_file()
    version = json.loads((FOLDER / "manifest.json").read_text())["version"]
    battery.add_card.assert_called_once_with(hass, f"{path.url_path}?v={version}")


async def test_keeps_values_for_a_few_missed_polls(hass):
    coordinator = (await _setup(hass)).runtime_data
    with patch(f"{BASE}.coordinator.async_read", side_effect=ProtocolError("x")):
        for _ in range(MAX_MISSES - 1):
            await coordinator.async_refresh()
            assert coordinator.last_update_success
        await coordinator.async_refresh()
        assert not coordinator.last_update_success
    await coordinator.async_refresh()
    assert coordinator.last_update_success


@pytest.mark.parametrize("source", [SOURCE_USER, SOURCE_BLUETOOTH])
async def test_flow(hass, source):
    data = INFO if source == SOURCE_BLUETOOTH else None
    flow = hass.config_entries.flow
    result = await flow.async_init(DOMAIN, context={"source": source}, data=data)
    assert result["step_id"] == "user"
    choice = {"address": ADDRESS}
    with patch(f"{BASE}.config_flow.async_read", side_effect=ProtocolError("x")):
        result = await flow.async_configure(result["flow_id"], choice)
    assert result["errors"] == {"base": "cannot_connect"}
    result = await flow.async_configure(result["flow_id"], choice)
    assert result["type"] == "create_entry"
    assert result["data"] == {"address": ADDRESS, "name": NAME}
    await hass.async_block_till_done()


async def test_flow_rejects_other_devices(hass):
    other = SimpleNamespace(address=ADDRESS, name="BATHROOM")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=other
    )
    assert result["reason"] == "not_supported"


def test_translations_have_the_same_keys():
    def keys(node, path=""):
        if not isinstance(node, dict):
            return {path}
        return {k for name, sub in node.items() for k in keys(sub, f"{path}/{name}")}

    folder = FOLDER / "translations"
    en, uk = (json.loads((folder / f"{x}.json").read_text()) for x in ("en", "uk"))
    assert keys(en) == keys(uk)
