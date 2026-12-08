"""Number platform for BMR HC64 sensor calibration."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, EntityCategory, UnitOfTemperature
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
    """Set up BMR HC64 calibration number entities."""
    coordinator: BmrHc64Coordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        BmrHc64CalibrationNumber(coordinator, entry, circuit)
        for circuit in range(1, coordinator.circuits_count + 1)
    ]
    async_add_entities(entities)


class BmrHc64CalibrationNumber(
    CoordinatorEntity[BmrHc64Coordinator], NumberEntity
):
    """Sensor calibration offset for a BMR HC64 circuit."""

    _attr_has_entity_name = True
    _attr_name = "Sensor Calibration"
    _attr_entity_category = EntityCategory.CONFIG
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = -12.8
    _attr_native_max_value = 12.7
    _attr_native_step = 0.1
    _attr_mode = NumberMode.BOX

    def __init__(
        self, coordinator: BmrHc64Coordinator, entry: ConfigEntry, circuit: int
    ) -> None:
        """Initialize the calibration number entity."""
        super().__init__(coordinator)
        self._circuit = circuit
        host = entry.data[CONF_HOST]
        self._attr_unique_id = f"{host}_circuit_{circuit}_calibration"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}_circuit_{circuit}")},
            name=f"BMR HC64 Circuit {circuit}",
            manufacturer="BMR",
            model="HC64",
            via_device=(DOMAIN, host),
        )

    @property
    def native_value(self) -> float | None:
        """Return the current calibration offset."""
        return (
            self.coordinator.data.get("circuits", {})
            .get(self._circuit, {})
            .get("calibration")
        )

    async def async_set_native_value(self, value: float) -> None:
        """Set a new calibration offset."""
        await self.coordinator.async_set_calibration(self._circuit, value)
