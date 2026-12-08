---
name: ha-integration
description: Guide and scaffolding for creating new Home Assistant custom integrations (custom_components) with Config Flow, DataUpdateCoordinator, entities, and HACS support.
---

# Home Assistant Custom Integration Skill

Use this skill when creating or extending a Home Assistant custom integration (`custom_components/<domain>/`).

## Standard Directory Structure

```text
custom_components/<domain>/
├── __init__.py          # async_setup_entry, async_unload_entry, coordinator setup
├── manifest.json        # Integration metadata, dependencies, iot_class, version
├── const.py             # DOMAIN, default intervals, config keys
├── config_flow.py       # UI-based configuration (ConfigFlow & OptionsFlow)
├── coordinator.py       # DataUpdateCoordinator subclass for polling/pushing data
├── strings.json         # UI strings for config flow and entities
├── translations/
│   └── en.json          # English translations (mirrors strings.json)
└── sensor.py            # Platform entities (sensor, binary_sensor, switch, etc.)
```

## Key Requirements & Best Practices

1. **`manifest.json`**:
   - Must include `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners`, `iot_class` (e.g. `local_polling`, `cloud_polling`, `local_push`), and `config_flow: true`.
   - `domain` must be lowercase, alphanumeric + underscores only, matching the folder name.

2. **Config Flow (`config_flow.py`)**:
   - Always implement `ConfigFlow` (`domain=DOMAIN`) so users can add the integration via the Home Assistant UI.
   - Validate connection/credentials in `async_step_user` and handle errors (`cannot_connect`, `invalid_auth`, `unknown`).
   - Set a unique ID (`await self.async_set_unique_id(...)` and `self._abort_if_unique_id_configured()`) to prevent duplicate entries.

3. **Data Fetching (`DataUpdateCoordinator`)**:
   - Use `DataUpdateCoordinator` in `coordinator.py` (or `__init__.py`) to centralize API/device polling and avoid hammering the device.
   - Raise `UpdateFailed` on transient errors and `ConfigEntryAuthFailed` on auth errors.

4. **Entities**:
   - Inherit from `CoordinatorEntity` + the platform entity class (e.g., `SensorEntity`).
   - Define `_attr_has_entity_name = True` and set `_attr_unique_id` and `device_info` (`DeviceInfo`) so entities group cleanly under a Device.
   - Use `EntityDescription` dataclasses (`SensorEntityDescription`, etc.) for clean, declarative entity definitions.

5. **Async & Typing**:
   - Use `async`/`await` for all I/O (`aiohttp`, `asyncio`). Never use blocking `requests` or `time.sleep` in the event loop.
   - Use type annotations (`HomeAssistant`, `ConfigEntry`, `AddEntitiesCallback`).

6. **HACS Compatibility (Optional)**:
   - Add `hacs.json` at the repository root with `name` and `render_readme: true`.
