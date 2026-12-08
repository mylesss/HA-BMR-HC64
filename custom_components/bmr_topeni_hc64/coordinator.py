"""DataUpdateCoordinator for BMR HC64 ModbusTCP."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
from typing import Any

from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_CIRCUITS_COUNT,
    CONF_SCAN_INTERVAL,
    CONF_UNIT_ID,
    DEFAULT_CIRCUITS_COUNT,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_UNIT_ID,
    DOMAIN,
    REG_CIRCUIT_INFO_SIZE,
    REG_CIRCUIT_INFO_START,
    REG_MODBUS_MODE,
    REG_UNIT_STATUS,
    REG_WRITE_TEMP_START,
)

_LOGGER = logging.getLogger(__name__)
MAX_CIRCUITS_PER_READ = 8  # 8 * 6 = 48 registers (safe limit for BMR HC64)


class BmrHc64Coordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Class to manage fetching BMR HC64 data over ModbusTCP."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        self.entry = entry
        self.host: str = entry.data[CONF_HOST]
        self.port: int = entry.data.get(CONF_PORT, DEFAULT_PORT)
        self.unit_id: int = entry.data.get(CONF_UNIT_ID, DEFAULT_UNIT_ID)
        self.circuits_count: int = entry.options.get(
            CONF_CIRCUITS_COUNT,
            entry.data.get(CONF_CIRCUITS_COUNT, DEFAULT_CIRCUITS_COUNT),
        )
        scan_interval: int = entry.options.get(
            CONF_SCAN_INTERVAL,
            entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        )

        self._lock = asyncio.Lock()
        self._client = AsyncModbusTcpClient(host=self.host, port=self.port)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )

    async def _ensure_connected(self) -> None:
        """Ensure the ModbusTCP client is connected."""
        if not self._client.connected:
            connected = await self._client.connect()
            if not connected:
                raise UpdateFailed(
                    f"Cannot connect to BMR HC64 at {self.host}:{self.port}"
                )

    async def _read_registers(self, address: int, count: int) -> list[int]:
        """Read holding registers from the BMR HC64."""
        result = await self._client.read_holding_registers(
            address=address, count=count, device_id=self.unit_id
        )
        if result.isError():
            raise UpdateFailed(
                f"Modbus error reading address {address} (count {count}): {result}"
            )
        return list(result.registers)

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data from the BMR HC64 device."""
        async with self._lock:
            try:
                await self._ensure_connected()

                unit_regs = await self._read_registers(REG_UNIT_STATUS, 2)
                modbus_mode_regs = await self._read_registers(REG_MODBUS_MODE, 1)

                circuits: dict[int, dict[str, Any]] = {}
                for chunk_start in range(1, self.circuits_count + 1, MAX_CIRCUITS_PER_READ):
                    chunk_len = min(
                        MAX_CIRCUITS_PER_READ, self.circuits_count - chunk_start + 1
                    )
                    start_addr = (
                        REG_CIRCUIT_INFO_START
                        + (chunk_start - 1) * REG_CIRCUIT_INFO_SIZE
                    )
                    regs = await self._read_registers(
                        start_addr, chunk_len * REG_CIRCUIT_INFO_SIZE
                    )

                    for idx in range(chunk_len):
                        circuit_num = chunk_start + idx
                        base = idx * REG_CIRCUIT_INFO_SIZE
                        r0, r1, r2, r3, r4, r5 = regs[base : base + 6]
                        circuits[circuit_num] = {
                            "humidity": (r0 >> 8) & 0xFF,
                            "valid": bool(r0 & 0xFF),
                            "current_temp": r1 / 10.0,
                            "heating": bool(r2 & 0x0100),
                            "window_open": bool(r2 & 0x00FF),
                            "user_offset": r3 & 0xFF,
                            "target_temp_rj": r4 / 10.0,
                            "target_temp": r5 / 10.0,
                        }

                for circuit_num in range(1, self.circuits_count + 1):
                    cal_addr = 24 + (circuit_num - 1) * 25
                    cal_regs = await self._read_registers(cal_addr, 1)
                    raw_lo = cal_regs[0] & 0x00FF
                    cal_val = (raw_lo - 256 if raw_lo > 127 else raw_lo) / 10.0
                    circuits[circuit_num]["calibration"] = cal_val

                return {
                    "unit_mode": unit_regs[0] & 0xFF,
                    "hdo": bool(unit_regs[1] & 0xFF),
                    "modbus_mode": bool(modbus_mode_regs[0] & 0xFF),
                    "circuits": circuits,
                }
            except (ModbusException, OSError) as err:
                self._client.close()
                raise UpdateFailed(
                    f"Error communicating with BMR HC64: {err}"
                ) from err

    async def async_set_temperature(self, circuit: int, temperature: float) -> None:
        """Write target temperature (whole °C) to user Modbus register 3370+."""
        address = REG_WRITE_TEMP_START + (circuit - 1)
        value = int(round(temperature))

        async with self._lock:
            try:
                await self._ensure_connected()
                result = await self._client.write_registers(
                    address=address, values=[value], device_id=self.unit_id
                )
                if result.isError():
                    raise UpdateFailed(
                        f"Modbus error writing {value}°C to circuit {circuit}: {result}"
                    )
            except (ModbusException, OSError) as err:
                self._client.close()
                raise UpdateFailed(
                    f"Error writing temperature to BMR HC64: {err}"
                ) from err

        await self.async_request_refresh()

    async def async_set_calibration(self, circuit: int, offset: float) -> None:
        """Write sensor calibration offset (-12.8 to 12.7 °C) to register 24 + (N-1)*25."""
        address = 24 + (circuit - 1) * 25
        int8_val = max(-128, min(127, int(round(offset * 10))))
        lo_byte = int8_val & 0xFF

        async with self._lock:
            try:
                await self._ensure_connected()
                current_regs = await self._read_registers(address, 1)
                new_val = (current_regs[0] & 0xFF00) | lo_byte
                result = await self._client.write_registers(
                    address=address, values=[new_val], device_id=self.unit_id
                )
                if result.isError():
                    raise UpdateFailed(
                        f"Modbus error writing calibration {offset}°C to circuit {circuit}: {result}"
                    )
            except (ModbusException, OSError) as err:
                self._client.close()
                raise UpdateFailed(
                    f"Error writing calibration to BMR HC64: {err}"
                ) from err

        await self.async_request_refresh()

    async def async_shutdown(self) -> None:
        """Close the ModbusTCP connection."""
        self._client.close()
