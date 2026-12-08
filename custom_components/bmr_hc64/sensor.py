"""Sensor platform for BMR HC64."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, PERCENTAGE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BmrHc64Coordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up BMR HC64 sensors based on a config entry."""
    coordinator: BmrHc64Coordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = []
    for circuit in range(1, coordinator.circuits_count + 1):
        entities.append(BmrHc64HumiditySensor(coordinator, entry, circuit))
        entities.append(BmrHc64ProgramTempSensor(coordinator, entry, circuit))
    async_add_entities(entities)


class BmrHc64HumiditySensor(CoordinatorEntity[BmrHc64Coordinator], SensorEntity):
    """Humidity sensor for a BMR HC64 circuit."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.HUMIDITY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_name = "Humidity"

    def __init__(
        self, coordinator: BmrHc64Coordinator, entry: ConfigEntry, circuit: int
    ) -> None:
        """Initialize the humidity sensor."""
        super().__init__(coordinator)
        self._circuit = circuit
        host = entry.data[CONF_HOST]
        self._attr_unique_id = f"{host}_circuit_{circuit}_humidity"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}_circuit_{circuit}")},
            name=f"BMR HC64 Circuit {circuit}",
            manufacturer="BMR",
            model="HC64",
            via_device=(DOMAIN, host),
        )

    @property
    def native_value(self) -> int | None:
        """Return the humidity."""
        return (
            self.coordinator.data.get("circuits", {})
            .get(self._circuit, {})
            .get("humidity")
        )


class BmrHc64ProgramTempSensor(CoordinatorEntity[BmrHc64Coordinator], SensorEntity):
    """Program target temperature sensor for a BMR HC64 circuit."""

    _attr_has_entity_name = True
    _attr_device_class = SensorDeviceClass.TEMPERATURE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_name = "Program Target Temperature"

    def __init__(
        self, coordinator: BmrHc64Coordinator, entry: ConfigEntry, circuit: int
    ) -> None:
        """Initialize the program target temperature sensor."""
        super().__init__(coordinator)
        self._circuit = circuit
        host = entry.data[CONF_HOST]
        self._attr_unique_id = f"{host}_circuit_{circuit}_program_temp"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}_circuit_{circuit}")},
            name=f"BMR HC64 Circuit {circuit}",
            manufacturer="BMR",
            model="HC64",
            via_device=(DOMAIN, host),
        )

    @property
    def native_value(self) -> float | None:
        """Return the program target temperature."""
        return (
            self.coordinator.data.get("circuits", {})
            .get(self._circuit, {})
            .get("target_temp_rj")
        )
