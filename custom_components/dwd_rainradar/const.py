"""Constants for DWD Rain Radar."""

# Derived in part from DWD Precipitation by Hoffmann77.
# Substantially modified for DWD Rain Radar by Turavien, 2026.
# SPDX-License-Identifier: Apache-2.0

from aiohttp import ClientTimeout
from homeassistant.const import Platform


DOMAIN = "dwd_rainradar"

PLATFORMS = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]

CONF_COORDS = "coordinates"

CONF_SENSOR_GROUPS = "sensor_groups"

SENSOR_GROUP_CURRENT = "current"
SENSOR_GROUP_FORECAST = "forecast"
SENSOR_GROUP_EVENT = "event"
SENSOR_GROUP_HISTORY = "history"
SENSOR_GROUP_ROLLING = "rolling"

SENSOR_GROUP_TYPE = "precipitation_type"

DEFAULT_SENSOR_GROUPS = [
    SENSOR_GROUP_CURRENT,
    SENSOR_GROUP_FORECAST,
    SENSOR_GROUP_EVENT,
    SENSOR_GROUP_HISTORY,
    SENSOR_GROUP_ROLLING,
    SENSOR_GROUP_TYPE,
]

ROLLING_HOURS = (2, 3, 6, 9, 12, 24, 36, 48)

DWD_OPENDATA_URL = (
    "https://opendata.dwd.de"
)

DWD_RADOLAN_URL = (
    f"{DWD_OPENDATA_URL}/weather/radar/radolan"
)

DWD_RADVOR_URL = (
    f"{DWD_OPENDATA_URL}/weather/radar/composite"
)

DOWNLOAD_TIMEOUT = ClientTimeout(total=30)
