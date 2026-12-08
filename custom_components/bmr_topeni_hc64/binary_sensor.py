"""Binary sensor platform for BMR HC64."""

from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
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
    """Set up BMR HC64 binary sensors."""
    coordinator: BmrHc64Coordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[BinarySensorEntity] = [
        BmrHc64SystemBinarySensor(coordinator, entry, "hdo", "HDO Signal"),
        BmrHc64SystemBinarySensor(
            coordinator, entry, "modbus_mode", "Modbus Control Mode"
        ),
    ]
    for circuit in range(1, coordinator.circuits_count + 1):
        entities.append(BmrHc64WindowSensor(coordinator, entry, circuit))
    async_add_entities(entities)


class BmrHc64SystemBinarySensor(
    CoordinatorEntity[BmrHc64Coordinator], BinarySensorEntity
):
    """System-level binary sensor for BMR HC64."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BmrHc64Coordinator,
        entry: ConfigEntry,
        key: str,
        name: str,
    ) -> None:
        """Initialize the system binary sensor."""
        super().__init__(coordinator)
        self._key = key
        host = entry.data[CONF_HOST]
        self._attr_name = name
        self._attr_unique_id = f"{host}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, host)},
            name=f"BMR HC64 ({host})",
            manufacturer="BMR",
            model="HC64",
        )

    @property
    def is_on(self) -> bool | None:
        """Return true if the binary sensor is on."""
        return self.coordinator.data.get(self._key)


class BmrHc64WindowSensor(
    CoordinatorEntity[BmrHc64Coordinator], BinarySensorEntity
):
    """Window open binary sensor for a BMR HC64 circuit."""

    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.WINDOW
    _attr_name = "Window"

    def __init__(
        self, coordinator: BmrHc64Coordinator, entry: ConfigEntry, circuit: int
    ) -> None:
        """Initialize the window binary sensor."""
        super().__init__(coordinator)
        self._circuit = circuit
        host = entry.data[CONF_HOST]
        self._attr_unique_id = f"{host}_circuit_{circuit}_window"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}_circuit_{circuit}")},
            name=f"BMR HC64 Circuit {circuit}",
            manufacturer="BMR",
            model="HC64",
            via_device=(DOMAIN, host),
        )

    @property
    def is_on(self) -> bool | None:
        """Return true if the window is open."""
        return (
            self.coordinator.data.get("circuits", {})
            .get(self._circuit, {})
            .get("window_open")
        )
