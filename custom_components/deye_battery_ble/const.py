"""Constants for Deye Battery BLE."""

import re

DOMAIN = "deye_battery_ble"

# The battery advertises "BAT" followed by the serial number from its sticker.
NAME_PATTERN = re.compile(r"BAT[0-9A-Z]{14,20}")

CARD_URL = f"/{DOMAIN}/deye-battery-card.js"
