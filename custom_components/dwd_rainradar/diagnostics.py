"""Diagnostics for DWD Rain Radar."""

from __future__ import annotations

from .runtime import RadarConfigEntry
from homeassistant.core import HomeAssistant

from .entity_groups import ENTITY_GROUPS, enabled_sensor_groups

# Home Assistant versions supporting repair redaction use this for exported
# issue placeholders. Keep the precise local conflict path in the repair UI.
ISSUE_KEYS_TO_REDACT = {"reason"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant,
    entry: RadarConfigEntry,
) -> dict[str, object]:
    """Return diagnostics for one config entry."""

    coordinator = entry.runtime_data.coordinator

    last_exception = coordinator.last_exception

    sensor_groups = enabled_sensor_groups(entry)

    return {
        "config_entry": {
            "version": entry.version,
            "minor_version": entry.minor_version,
            "sensor_groups": [group for group in sensor_groups if group in ENTITY_GROUPS],
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "last_exception": (
                type(
                    last_exception
                ).__name__
                if last_exception is not None
                else None
            ),
            "update_interval_seconds": (
                int(
                    coordinator.update_interval.total_seconds()
                )
                if coordinator.update_interval is not None
                else None
            ),
        },
        "runtime": coordinator.get_diagnostics(),
    }
