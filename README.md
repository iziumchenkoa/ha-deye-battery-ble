# Deye Battery BLE for Home Assistant

[Українською](README.uk.md)

Reads a **Deye SE-F16-C** battery directly over Bluetooth. No cloud, no Deye
account, no wiring, and the inverter is not involved.

It is **read only**: the integration has no code that changes a setting of the battery.

> [!WARNING]
> This is an unofficial project, not made or supported by Deye. The protocol was
> reverse-engineered by the community. Use it at your own risk, and do not rely on
> these values to protect the battery: that is the job of its own BMS.

## What you get

Every 30 seconds:

- charge, voltage, current, power, state of health and cycles
- the voltage of each of the 16 cells, plus the highest, the lowest and the difference
- the highest and lowest cell temperature, and the MOSFET temperature
- the charge and discharge current that the BMS allows

Current and power are **positive while charging** and negative while discharging.

## Dashboard card

<img src="docs/card-en.png" width="390" alt="Battery card with the charge, the power and the voltage of 16 cells">

The card comes with the integration, there is nothing else to install. Edit a dashboard,
select **Add card** and pick **Deye Battery Card**. In YAML:

```yaml
type: custom:deye-battery-card
name: My battery # optional
device_id: 0123456789abcdef # optional, only needed with several batteries
animation: false # optional, turns the movement off
```

- The highest cell is blue and the lowest is orange.
- The difference between the cells is green below 50 mV, orange from 50 mV and red from
  150 mV. These limits are only a visual hint, not a rule from Deye.
- While charging, light runs along the cable into the battery. While discharging it runs
  out. It moves faster from 1 kW and again from 3 kW, and stops if your device asks for
  reduced motion.
- Select a cell or a value to see its history.

If the card is missing right after an update, reload the page.

## Supported batteries

| Battery | Status |
|---|---|
| SE-F16-C, one battery | Works (BMS firmware `LVESS1526722N02`) |
| Several batteries in parallel | Untested. Voltage and current may describe the whole bank |
| Other Deye batteries named `BAT…` | Untested. Setup checks if the battery answers |

If you try another model, please
[open an issue](https://github.com/iziumchenkoa/ha-deye-battery-ble/issues) and say
how it went. The diagnostics file leaves out the serial number and the Bluetooth address.

## What you need

- Home Assistant 2026.3 or newer
- A Bluetooth adapter in range of the battery, or an
  [ESPHome Bluetooth proxy](https://esphome.io/components/bluetooth_proxy.html) with
  active connections (the proxy is untested)

## Installation

1. In HACS, open the three-dot menu and choose **Custom repositories**.
2. Add `https://github.com/iziumchenkoa/ha-deye-battery-ble` with the type **Integration**.
3. Download **Deye Battery BLE** and restart Home Assistant.
4. Open **Settings > Devices & services**. The battery appears as discovered: select
   **Add**. If it does not, select **Add integration > Deye Battery BLE**.

The battery's name is `BAT` followed by the serial number on its sticker.

## Good to know

- Each poll connects for about 3 seconds and then disconnects, so the Deye app can
  still connect. If the app fails to connect, try again.
- After a failed poll the last values stay. After four in a row the sensors become
  unavailable.
- The battery uses no Bluetooth pairing or password. Anyone in range can connect to
  it, with or without this integration.

## If it does not work

- **The battery is not found.** Check that Home Assistant hears it in
  **Settings > Devices & services > Bluetooth > Advertisement monitor**.
- **The battery does not answer.** Close the Deye app on phones nearby and bring the
  adapter closer.
- **The values look wrong.** Turn on debug logging for the integration and attach the
  `raw` lines to an issue. They hold no serial number.

## Credits

The protocol was documented by
[SoCoxx/Deye-Battery-BLE](https://github.com/SoCoxx/Deye-Battery-BLE). This integration
is a separate implementation. It adds the zero point of the current: the raw value
`30000` means 0 A.

## License

[MIT](LICENSE)
