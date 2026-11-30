"""Sensor entities for DWD precipitation data."""

# Derived in part from DWD Precipitation by Hoffmann77.
# Substantially modified for DWD Rain Radar by Turavien, 2026.
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from operator import attrgetter

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from .runtime import RadarConfigEntry
from homeassistant.const import (
    UnitOfPrecipitationDepth,
    UnitOfTime,
    UnitOfVolumetricFlux,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    ROLLING_HOURS,
    SENSOR_GROUP_TYPE,
    SENSOR_GROUP_CURRENT,
    SENSOR_GROUP_EVENT,
    SENSOR_GROUP_FORECAST,
    SENSOR_GROUP_HISTORY,
    SENSOR_GROUP_ROLLING,
)
from .coordinator import UpdateCoordinator
from .entity_groups import enabled_sensor_groups
from .entity import DwdRainRadarEntity
from .products import (
    HYMEC,
    NO_TYPE_DETECTED,
    PRECIPITATION_TYPES,
    Product,
    RS,
    RV,
    RW,
)

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class PrecipitationDescription(
    SensorEntityDescription,
):
    """Sensor description."""

    product: Product

    value_fn: Callable[
        [UpdateCoordinator],
        float | str | None
    ]

    attributes_fn: Callable[
        [UpdateCoordinator],
        dict[str, object]
    ] | None = None


def _rw_attributes(
    coordinator: UpdateCoordinator,
) -> dict[str, object]:
    """Return attributes for the native RW product."""

    rw = coordinator.data.rw

    return {
        "product": "RW",
        "source": "RADOLAN",
        "latest_measurement": (
            rw[-1].valid_until
            if rw
            else None
        ),
    }


# ------------------------------------------------------------------
# Historical precipitation
# ------------------------------------------------------------------

HISTORY_SENSORS = (

    PrecipitationDescription(
        key="radolan_rw",
        product=RW,
        translation_key="precipitation_last_1h",
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        suggested_display_precision=1,
        value_fn=lambda coordinator:
            coordinator.data.precipitation_last_1h,
        attributes_fn=_rw_attributes,
    ),

)

# ------------------------------------------------------------------
# Rolling historical precipitation
# ------------------------------------------------------------------

ROLLING_SENSORS = tuple(
    PrecipitationDescription(
        key=f"radolan_rw_{hours}h",
        product=RW,
        translation_key=f"precipitation_last_{hours}h",
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        suggested_display_precision=1,
        value_fn=attrgetter(f"data.precipitation_last_{hours}h"),
    )
    for hours in ROLLING_HOURS
)

# ------------------------------------------------------------------
# Forecast precipitation sums
# ------------------------------------------------------------------

FORECAST_SENSORS = (

    PrecipitationDescription(
        key="radvor_rs_1h",
        product=RS,
        translation_key="precipitation_next_1h",
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.precipitation_next_1h,
    ),

    PrecipitationDescription(
        key="radvor_rs_2h",
        product=RS,
        translation_key="precipitation_next_2h",
        native_unit_of_measurement=UnitOfPrecipitationDepth.MILLIMETERS,
        device_class=SensorDeviceClass.PRECIPITATION,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.precipitation_next_2h,
    ),

)

# ------------------------------------------------------------------
# Precipitation intensity
# ------------------------------------------------------------------

INTENSITY_SENSORS = (

    PrecipitationDescription(
        key="radvor_rv_now",
        product=RV,
        translation_key="intensity_now",
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.intensity_now,
    ),

    PrecipitationDescription(
        key="radvor_rv_5min",
        product=RV,
        translation_key="intensity_in_5min",
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.intensity_in_5min,
    ),

    PrecipitationDescription(
        key="radvor_rv_10min",
        product=RV,
        translation_key="intensity_in_10min",
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.intensity_in_10min,
    ),

    PrecipitationDescription(
        key="radvor_rv_15min",
        product=RV,
        translation_key="intensity_in_15min",
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.intensity_in_15min,
    ),

    PrecipitationDescription(
        key="radvor_rv_max",
        product=RV,
        translation_key="maximum_precipitation_intensity",
        native_unit_of_measurement=UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        device_class=SensorDeviceClass.PRECIPITATION_INTENSITY,
        suggested_display_precision=2,
        value_fn=lambda coordinator:
            coordinator.data.maximum_precipitation_intensity,
    ),

)

# ------------------------------------------------------------------
# Next precipitation event
# ------------------------------------------------------------------

EVENT_SENSORS = (

    PrecipitationDescription(
        key="radvor_rv_start",
        product=RV,
        translation_key="precipitation_start",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
        suggested_display_precision=0,
        value_fn=lambda coordinator:
            coordinator.data.precipitation_start,
    ),

    PrecipitationDescription(
        key="radvor_rv_outlook",
        product=RV,
        translation_key="precipitation_outlook",
        device_class=SensorDeviceClass.ENUM,
        options=["active", "expected", "none_expected"],
        value_fn=lambda coordinator: coordinator.data.precipitation_outlook,
    ),
)

TYPE_SENSORS = (
    PrecipitationDescription(
        key="hymecng_type",
        product=HYMEC,
        translation_key="precipitation_type",
        device_class=SensorDeviceClass.ENUM,
        options=[*PRECIPITATION_TYPES.values(), NO_TYPE_DETECTED],
        value_fn=lambda coordinator: coordinator.data.precipitation_type,
    ),
)

SENSOR_GROUP_MAP = {
    SENSOR_GROUP_TYPE: TYPE_SENSORS,
    SENSOR_GROUP_CURRENT: INTENSITY_SENSORS,
    SENSOR_GROUP_FORECAST: FORECAST_SENSORS,
    SENSOR_GROUP_EVENT: EVENT_SENSORS,
    SENSOR_GROUP_HISTORY: HISTORY_SENSORS,
    SENSOR_GROUP_ROLLING: ROLLING_SENSORS,
}

async def async_setup_entry(
    hass: HomeAssistant,
    entry: RadarConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors."""

    coordinator = entry.runtime_data.coordinator

    enabled_groups = enabled_sensor_groups(entry)

    descriptions = [
        description
        for group in enabled_groups
        for description in SENSOR_GROUP_MAP.get(
            group,
            (),
        )
    ]

    async_add_entities(
        DwdRainRadarSensor(
            coordinator,
            description,
        )
        for description in descriptions
    )


class DwdRainRadarSensor(
    DwdRainRadarEntity,
    SensorEntity,
):
    """DWD Rain Radar sensor."""

    entity_description: PrecipitationDescription

    def __init__(
        self,
        coordinator: UpdateCoordinator,
        description: PrecipitationDescription,
    ) -> None:
        """Initialize the entity."""

        super().__init__(
            coordinator,
            description.key,
            description.product,
        )

        self.entity_description = description

    @property
    def native_value(
        self,
    ) -> float | str | None:
        """Return the native sensor value."""

        if self.coordinator.data is None:
            return None

        return self.entity_description.value_fn(
            self.coordinator
        )

    @property
    def extra_state_attributes(
        self,
    ) -> dict[str, object] | None:
        """Return additional state attributes."""

        if (
            self.coordinator.data is None
            or self.entity_description.attributes_fn
            is None
        ):
            return None

        return self.entity_description.attributes_fn(
            self.coordinator
        )
