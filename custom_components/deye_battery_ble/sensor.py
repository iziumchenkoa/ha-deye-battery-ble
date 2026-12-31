"""Sensors of the battery."""

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import DeyeBatteryConfigEntry, DeyeBatteryCoordinator

PARALLEL_UPDATES = 0


def _sensor(
    key: str,
    device_class: SensorDeviceClass | None,
    unit: str | None,
    digits: int,
    *,
    diagnostic: bool = False,
) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        translation_key="cell" if key[5:].isdigit() else key,
        device_class=device_class,
        native_unit_of_measurement=unit,
        suggested_display_precision=digits,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC if diagnostic else None,
    )


VOLT = (SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.VOLT)
AMP = (SensorDeviceClass.CURRENT, UnitOfElectricCurrent.AMPERE)
TEMP = (SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS)

SENSORS = (
    _sensor("soc", SensorDeviceClass.BATTERY, PERCENTAGE, 1),
    _sensor("voltage", *VOLT, 1),
    _sensor("current", *AMP, 1),
    _sensor("power", SensorDeviceClass.POWER, UnitOfPower.WATT, 0),
    _sensor("soh", None, PERCENTAGE, 1),
    _sensor("cycles", None, None, 0),
    _sensor("cell_temperature_max", *TEMP, 0),
    _sensor("cell_temperature_min", *TEMP, 0),
    _sensor("mos_temperature", *TEMP, 0, diagnostic=True),
    _sensor("charge_limit", *AMP, 0, diagnostic=True),
    _sensor("discharge_limit", *AMP, 0, diagnostic=True),
    _sensor("cell_voltage_max", *VOLT, 3),
    _sensor("cell_voltage_min", *VOLT, 3),
    _sensor(
        "cell_voltage_delta",
        SensorDeviceClass.VOLTAGE,
        UnitOfElectricPotential.MILLIVOLT,
        0,
    ),
    *(_sensor(f"cell_{n:02d}", *VOLT, 3, diagnostic=True) for n in range(1, 17)),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: DeyeBatteryConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the sensors of one battery."""
    async_add_entities(
        DeyeBatterySensor(entry.runtime_data, description) for description in SENSORS
    )


class DeyeBatterySensor(CoordinatorEntity[DeyeBatteryCoordinator], SensorEntity):
    """One value of the battery."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: DeyeBatteryCoordinator, description: SensorEntityDescription
    ) -> None:
        """Describe the sensor and its device."""
        super().__init__(coordinator)
        self.entity_description = description
        serial = coordinator.ble_name.removeprefix("BAT")
        self._attr_unique_id = f"{serial}_{description.key}"
        if description.translation_key == "cell":
            number = str(int(description.key[5:]))
            self._attr_translation_placeholders = {"number": number}
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, serial)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer="Deye",
            model="SE-F16-C",
            name="Deye Battery",
            serial_number=serial,
            sw_version=coordinator.data["sw"],
            hw_version=coordinator.data["hw"],
        )

    @property
    def native_value(self) -> float | int:
        """Return the last value read."""
        return self.coordinator.data[self.entity_description.key]
