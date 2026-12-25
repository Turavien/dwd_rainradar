"""Entity groups for DWD Rain Radar."""

from .products import RS, RV, RW
from .runtime import RadarConfigEntry

from .const import (
    CONF_SENSOR_GROUPS,
    DEFAULT_SENSOR_GROUPS,
    ROLLING_HOURS,
    SENSOR_GROUP_TYPE,
    SENSOR_GROUP_CURRENT,
    SENSOR_GROUP_EVENT,
    SENSOR_GROUP_FORECAST,
    SENSOR_GROUP_HISTORY,
    SENSOR_GROUP_ROLLING,
)

ENTITY_GROUPS = {
    SENSOR_GROUP_TYPE: ("hymecng_type",),
    SENSOR_GROUP_CURRENT: (
        "radvor_rv_now",
        "radvor_rv_5min",
        "radvor_rv_10min",
        "radvor_rv_15min",
        "radvor_rv_max",
    ),

    SENSOR_GROUP_FORECAST: (
        "radvor_rs_1h",
        "radvor_rs_2h",
    ),

    SENSOR_GROUP_EVENT: (
        "radvor_rv_start",
        "radvor_rv_outlook",
        "radvor_rv_active",
    ),

    SENSOR_GROUP_HISTORY: (
        "radolan_rw",
    ),

    SENSOR_GROUP_ROLLING: tuple(f"radolan_rw_{hours}h" for hours in ROLLING_HOURS),
}


def enabled_sensor_groups(entry: RadarConfigEntry) -> list[str]:
    """Read the current selection, including entries with legacy group settings."""
    return list(entry.options.get(CONF_SENSOR_GROUPS, entry.data.get(CONF_SENSOR_GROUPS, DEFAULT_SENSOR_GROUPS)))


def radar_demand(groups: list[str]) -> frozenset[str]:
    """Select shared live products and historical work for one entry."""
    keys: set[str] = set()
    if SENSOR_GROUP_FORECAST in groups:
        keys.add(RS.key)
    # HymecNG uses fresh RV to distinguish a dry pixel from an unknown type.
    if {SENSOR_GROUP_CURRENT, SENSOR_GROUP_EVENT, SENSOR_GROUP_TYPE}.intersection(groups):
        keys.add(RV.key)
    if SENSOR_GROUP_HISTORY in groups or SENSOR_GROUP_ROLLING in groups:
        keys.add(RW.key)
    if SENSOR_GROUP_ROLLING in groups:
        keys.add(SENSOR_GROUP_ROLLING)
    return frozenset(keys)
