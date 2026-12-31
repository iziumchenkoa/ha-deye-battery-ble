"""A battery that speaks the real protocol. The answers are from a real SE-F16-C."""

from custom_components.deye_battery_ble import protocol as p

NAME = "BAT00000000000001"
ADDRESS = "AA:BB:CC:DD:EE:01"
ANSWERS = {
    p.CMD_MAIN: bytes.fromhex(
        "0000023e03e83e0000000000064006bf000109020f74b8023e032af60610"
        "4c56455353313532363732324e3032004c5645535331354d4f5356312e34"
        "0201000000"
    ),
    p.CMD_TEMP: bytes.fromhex("3a063802023a383938393a0000000000000000000000"),
    p.CMD_CELLS: bytes.fromhex(
        "0ce30f0ce00400030ce10ce10ce10ce00ce10ce10ce20ce20ce20ce10ce20ce1"
        "0ce20ce20ce30ce1"
    ),
}


class FakeClient:
    """Stands in for BleakClient."""

    def __init__(self, name=NAME, chunk=244, silent=False):
        self.name, self.chunk, self.silent = name, chunk, silent
        self.commands = []
        self.disconnected = False

    async def start_notify(self, char, callback):
        self.notify = callback

    async def disconnect(self):
        self.disconnected = True

    async def write_gatt_char(self, char, data, response):
        assert char == p.CHAR
        assert response is False
        if self.silent:
            return
        if data[2:8] == b"random":
            assert data == p.tagged(b"random", data[8:24])
            self.key = p.make_key(self.name, data[8:24].decode())
            answer = p.tagged(b"cipher", p.encrypt(self.key, data[8:24]))
        elif data[2:8] == b"result":
            return
        else:
            frame = bytes.fromhex(p.decrypt(self.key, data).decode())
            self.commands.append(frame[3])
            assert frame[4] == 0, "a read request carries no data"
            body = bytes([frame[3], len(ANSWERS[frame[3]])]) + ANSWERS[frame[3]]
            plain = b"\xaa\x55\x01" + body + p.crc16(body) + b"\r\n"
            answer = p.encrypt(self.key, plain)
        for i in range(0, len(answer), self.chunk):
            self.notify(0, answer[i : i + self.chunk])
