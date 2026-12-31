"""Protocol tests without Home Assistant."""

import pytest

from custom_components.deye_battery_ble import protocol as p

from .fake import ANSWERS, NAME, FakeClient


def test_crc16_modbus_check_value():
    assert p.crc16(b"123456789") == (0x4B37).to_bytes(2, "little")


@pytest.mark.parametrize("chunk", [20, 244])
async def test_reads_a_real_answer(chunk):
    client = FakeClient(chunk=chunk)
    data, raw = await p.read_battery(client, NAME)
    assert client.commands == [p.CMD_MAIN, p.CMD_TEMP, p.CMD_CELLS]
    assert raw == list(ANSWERS.values())
    assert (data["soc"], data["soh"], data["voltage"]) == (57.4, 100.0, 52.7)
    assert (data["current"], data["power"]) == (-12.0, -632)
    assert (data["charge_limit"], data["discharge_limit"]) == (160.0, 172.7)
    assert (data["cell_temperature_max"], data["cell_temperature_min"]) == (18, 16)
    assert (data["sw"], data["hw"]) == ("LVESS1526722N02", "LVESS15MOSV1.4")
    cells = [data[f"cell_{n:02d}"] for n in range(1, 17)]
    assert sum(cells) == pytest.approx(data["voltage"], abs=0.1)
    assert (max(cells), min(cells)) == (
        data["cell_voltage_max"],
        data["cell_voltage_min"],
    )


def test_current_is_positive_while_charging():
    main = bytearray(ANSWERS[p.CMD_MAIN])
    main[21:23] = (30375).to_bytes(2, "big")
    data = p.decode(bytes(main), ANSWERS[p.CMD_TEMP], ANSWERS[p.CMD_CELLS])
    assert data["current"] == 37.5
    assert data["power"] > 0


async def test_wrong_key_is_rejected():
    with pytest.raises(p.ProtocolError, match="key check"):
        await p.read_battery(FakeClient(name="BAT00000000000002"), NAME)


async def test_silent_battery_times_out():
    with pytest.raises(p.ProtocolError, match="no valid answer"):
        await p.read_battery(FakeClient(silent=True), NAME, timeout=0.05)


def test_damaged_answer_is_ignored():
    key = p.make_key(NAME, "0" * 16)
    body = bytes([p.CMD_TEMP, 2, 1, 2])
    good = b"\xaa\x55\x01" + body + p.crc16(body) + b"\r\n"
    bad = good[:6] + b"\x09" + good[7:]
    assert p.parse(key, p.encrypt(key, good), p.CMD_TEMP) == b"\x01\x02"
    assert p.parse(key, p.encrypt(key, bad), p.CMD_TEMP) is None
    assert p.parse(key, p.encrypt(key, good)[:-1], p.CMD_TEMP) is None
    assert p.parse(key, p.encrypt(key, good), p.CMD_MAIN) is None
