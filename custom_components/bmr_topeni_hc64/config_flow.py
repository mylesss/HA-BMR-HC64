"""Config flow for BMR HC64 integration."""

from __future__ import annotations

import logging
from typing import Any

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException
import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback

from .const import (
    CONF_CIRCUITS_COUNT,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_CIRCUITS_COUNT,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNIT_ID,
    DOMAIN,
    MAX_CIRCUITS,
    REG_UNIT_STATUS,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Optional(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=65535)
        ),
        vol.Optional(CONF_UNIT_ID, default=DEFAULT_UNIT_ID): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=247)
        ),
        vol.Optional(CONF_CIRCUITS_COUNT, default=DEFAULT_CIRCUITS_COUNT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=MAX_CIRCUITS)
        ),
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=5, max=300)
        ),
    }
)


async def _test_connection(host: str, port: int, unit_id: int) -> None:
    """Verify ModbusTCP connectivity to the BMR HC64."""
    client = AsyncModbusTcpClient(host=host, port=port)
    try:
        if not await client.connect():
            raise ConnectionError("Failed to open TCP connection")
        result = await client.read_holding_registers(
            address=REG_UNIT_STATUS, count=1, device_id=unit_id
        )
        if result.isError():
            raise ConnectionError(f"Modbus error: {result}")
    finally:
        client.close()


class BmrHc64ConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for BMR HC64."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return BmrHc64OptionsFlow(config_entry)

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            unit_id = user_input[CONF_UNIT_ID]

            await self.async_set_unique_id(f"{host}:{port}:{unit_id}")
            self._abort_if_unique_id_configured()

            try:
                await _test_connection(host, port, unit_id)
            except (ConnectionError, ModbusException, OSError):
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during BMR HC64 setup")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=f"BMR HC64 ({host})",
                    data={**user_input, CONF_HOST: host},
                )

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )


class BmrHc64OptionsFlow(OptionsFlow):
    """Handle options flow for BMR HC64."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        """Initialize options flow."""
        self._config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current_circuits = self._config_entry.options.get(
            CONF_CIRCUITS_COUNT,
            self._config_entry.data.get(CONF_CIRCUITS_COUNT, DEFAULT_CIRCUITS_COUNT),
        )
        current_interval = self._config_entry.options.get(
            CONF_SCAN_INTERVAL,
            self._config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )

        schema = vol.Schema(
            {
                vol.Optional(CONF_CIRCUITS_COUNT, default=current_circuits): vol.All(
                    vol.Coerce(int), vol.Range(min=1, max=MAX_CIRCUITS)
                ),
                vol.Optional(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                    vol.Coerce(int), vol.Range(min=5, max=300)
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
