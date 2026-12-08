"""Sensor platform for BMR HC64."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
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
    """Set up BMR HC64 sensors based on a config entry."""
    coordinator: BmrHc64Coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BmrHc64StatusSensor(coordinator, entry)])


class BmrHc64StatusSensor(CoordinatorEntity[BmrHc64Coordinator], SensorEntity):
    """Representation of a BMR HC64 status sensor."""

    _attr_has_entity_name = True
    _attr_name = "Status"

    def __init__(
        self, coordinator: BmrHc64Coordinator, entry: ConfigEntry
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        host = entry.data[CONF_HOST]
        self._attr_unique_id = f"{host}_status"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, host)},
            name=f"BMR HC64 ({host})",
            manufacturer="BMR",
            model="HC64",
        )

    @property
    def native_value(self) -> str | None:
        """Return the state of the sensor."""
        return self.coordinator.data.get("status")
