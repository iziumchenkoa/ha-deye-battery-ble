"""Deye SE-F16-C protocol. Only read requests exist here, on purpose."""

import asyncio
import hashlib
import secrets

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.padding import PKCS7

CHAR = "0000fff2-0000-1000-8000-00805f9b34fb"
IV = b"0" * 16
CMD_MAIN, CMD_TEMP, CMD_CELLS = 0x01, 0x03, 0x04


class ProtocolError(Exception):
    """The battery answered something unexpected, or nothing."""


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return crc.to_bytes(2, "little")


def make_key(name, nonce):
    return hashlib.sha256((name + nonce).encode()).hexdigest()[:16].encode()


def encrypt(key, data):
    pad = PKCS7(128).padder()
    enc = Cipher(algorithms.AES(key), modes.CBC(IV)).encryptor()
    return enc.update(pad.update(data) + pad.finalize()) + enc.finalize()


def decrypt(key, data):
    dec = Cipher(algorithms.AES(key), modes.CBC(IV)).decryptor()
    unpad = PKCS7(128).unpadder()
    return unpad.update(dec.update(data) + dec.finalize()) + unpad.finalize()


def tagged(tag, payload):
    body = b"\x01\xff" + tag + payload
    return body + crc16(body)


def request(key, command):
    body = bytes([command, 0])
    frame = b"\xaa\x55\x01" + body + crc16(body) + b"\r\n"
    return encrypt(key, frame.hex().encode())


def parse(key, wire, command):
    """Return the data of a complete valid answer, or None."""
    if not wire or len(wire) % 16:
        return None
    try:
        frame = decrypt(key, wire)
    except ValueError:
        return None
    if len(frame) < 9 or frame[:2] != b"\xaa\x55" or frame[3] != command:
        return None
    end = 5 + frame[4]
    if frame[end : end + 2] != crc16(frame[3:end]):
        return None
    return frame[5:end]


def decode(main, temp, cells):
    def u16(data, pos):
        return int.from_bytes(data[pos : pos + 2], "big")

    if len(main) < 60 or len(temp) < 5 or len(cells) < 40:
        raise ProtocolError("answer is too short")
    current = (u16(main, 21) - 30000) / 10  # 30000 is zero, plus is charging
    voltage = u16(main, 19) / 10
    out = {
        "soc": u16(main, 23) / 10,
        "soh": u16(main, 4) / 10,
        "voltage": voltage,
        "current": current,
        "power": round(voltage * current),
        "cycles": u16(main, 9),
        "mos_temperature": main[6] - 40,
        "charge_limit": u16(main, 12) / 10,
        "discharge_limit": u16(main, 14) / 10,
        "cell_temperature_max": temp[0] - 40,
        "cell_temperature_min": temp[2] - 40,
        "cell_voltage_max": u16(cells, 0) / 1000,
        "cell_voltage_min": u16(cells, 3) / 1000,
        "cell_voltage_delta": u16(cells, 6),
        "sw": main[30:46].decode("ascii", "ignore").strip("\x00 "),
        "hw": main[46:60].decode("ascii", "ignore").strip("\x00 "),
    }
    for i in range(16):
        out[f"cell_{i + 1:02d}"] = u16(cells, 8 + 2 * i) / 1000
    return out


async def read_battery(client, name, timeout=6):
    """Handshake, three read requests. The caller connects and disconnects."""
    buf = bytearray()
    event = asyncio.Event()

    def on_notify(_, data):
        buf.extend(data)
        event.set()

    async def ask(message, check):
        buf.clear()
        event.clear()
        await client.write_gatt_char(CHAR, message, response=False)
        try:
            async with asyncio.timeout(timeout):
                while (result := check(bytes(buf))) is None:
                    await event.wait()
                    event.clear()
        except TimeoutError as err:
            raise ProtocolError(f"no valid answer, got {len(buf)} bytes") from err
        return result

    await client.start_notify(CHAR, on_notify)
    nonce = secrets.token_hex(8).upper()
    key = make_key(name, nonce)
    proof = encrypt(key, nonce.encode())[:16]
    head = b"\x01\xffcipher"
    answer = await ask(
        tagged(b"random", nonce.encode()),
        lambda b: b[8:24] if b.startswith(head) and len(b) >= 24 else None,
    )
    if answer != proof:
        raise ProtocolError("key check failed")
    await client.write_gatt_char(CHAR, tagged(b"result", b"\x01"), response=False)
    await asyncio.sleep(0.3)
    raw = []
    for cmd in (CMD_MAIN, CMD_TEMP, CMD_CELLS):
        raw.append(await ask(request(key, cmd), lambda b, c=cmd: parse(key, b, c)))
    return decode(*raw), raw
