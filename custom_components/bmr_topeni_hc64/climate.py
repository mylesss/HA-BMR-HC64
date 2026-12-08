"""Climate platform for BMR HC64 heating circuits."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, CONF_HOST, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MAX_TEMP, MIN_TEMP
from .coordinator import BmrHc64Coordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up BMR HC64 climate entities."""
    coordinator: BmrHc64Coordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        BmrHc64Climate(coordinator, entry, circuit)
        for circuit in range(1, coordinator.circuits_count + 1)
    ]
    async_add_entities(entities)


class BmrHc64Climate(CoordinatorEntity[BmrHc64Coordinator], ClimateEntity):
    """Representation of a BMR HC64 heating circuit."""

    _attr_has_entity_name = True
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.HEAT]
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
    _attr_target_temperature_step = 1.0
    _attr_min_temp = MIN_TEMP
    _attr_max_temp = MAX_TEMP

    def __init__(
        self, coordinator: BmrHc64Coordinator, entry: ConfigEntry, circuit: int
    ) -> None:
        """Initialize the climate entity."""
        super().__init__(coordinator)
        self._circuit = circuit
        host = entry.data[CONF_HOST]
        self._attr_name = f"Circuit {circuit}"
        self._attr_unique_id = f"{host}_circuit_{circuit}_climate"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, f"{host}_circuit_{circuit}")},
            name=f"BMR HC64 Circuit {circuit}",
            manufacturer="BMR",
            model="HC64",
            via_device=(DOMAIN, host),
        )

    @property
    def _circuit_data(self) -> dict[str, Any]:
        """Return data for this circuit."""
        return self.coordinator.data.get("circuits", {}).get(self._circuit, {})

    @property
    def hvac_mode(self) -> HVACMode:
        """Return current HVAC mode."""
        return HVACMode.HEAT

    @property
    def hvac_action(self) -> HVACAction:
        """Return current HVAC action."""
        if self._circuit_data.get("heating"):
            return HVACAction.HEATING
        return HVACAction.IDLE

    @property
    def current_temperature(self) -> float | None:
        """Return the current temperature."""
        return self._circuit_data.get("current_temp")

    @property
    def target_temperature(self) -> float | None:
        """Return the target temperature."""
        return self._circuit_data.get("target_temp")

    @property
    def current_humidity(self) -> int | None:
        """Return the current humidity."""
        return self._circuit_data.get("humidity")

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is None:
            return
        await self.coordinator.async_set_temperature(self._circuit, float(temperature))

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set HVAC mode (only HEAT is supported)."""
        return
