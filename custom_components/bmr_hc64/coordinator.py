"""DataUpdateCoordinator for BMR HC64."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


class BmrHc64Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Class to manage fetching BMR HC64 data."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL),
        )
        self.entry = entry

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from the BMR HC64 device."""
        try:
            # TODO: Implement actual device communication
            return {"status": "ok"}
        except Exception as err:
            raise UpdateFailed(f"Error communicating with BMR HC64: {err}") from err
