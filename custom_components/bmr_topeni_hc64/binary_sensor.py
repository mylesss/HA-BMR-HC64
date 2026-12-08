"""Binary sensor platform for BMR HC64."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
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
