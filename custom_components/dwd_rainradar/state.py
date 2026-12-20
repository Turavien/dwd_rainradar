"""Current state of the DWD Rain Radar integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import (
    UTC,
    datetime,
    timedelta,
)
from math import ceil

from .const import (
    SENSOR_GROUP_CURRENT, SENSOR_GROUP_EVENT, SENSOR_GROUP_FORECAST,
    SENSOR_GROUP_HISTORY, SENSOR_GROUP_ROLLING,
)
from .models import (
    DecodedProduct,
    ParsedValue,
)
from .products import HYMEC, HYMEC_UNDETECT, NO_TYPE_DETECTED, PRECIPITATION_TYPES, RUN_CLOCK_TOLERANCE, RS, RV, RW, Product


@dataclass(frozen=True, slots=True)
class State:
    """Current processed state of all DWD products."""

    _products: dict[str, DecodedProduct]

    _rolling: dict[str, float | None]

    _reference_time: datetime = field(
        default_factory=lambda: datetime.now(
            UTC,
        )
    )

    def with_product(self, product: DecodedProduct) -> State:
        """Attach a location's optional analysis to its forecast snapshot."""
        return State(self._products | {product.product.key: product}, self._rolling, self._reference_time)

    @property
    def precipitation_type(self) -> str | None:
        """Return the stable HA option for a classified pixel."""
        latest = self._last(HYMEC.key)
        if latest is None or latest.value is None:
            return None
        if latest.value == HYMEC_UNDETECT and self.is_product_fresh(RV) and self.precipitation_active is False:
            return NO_TYPE_DETECTED
        category = PRECIPITATION_TYPES[int(latest.value)]
        # A dry analysis cannot identify the type of precipitation indicated by RV.
        if category == "no_precipitation" and self.is_product_fresh(RV) and self.precipitation_active is True:
            return "unclassified"
        return category

    def with_reference_time(
        self,
        reference_time: datetime,
    ) -> State:
        """Return the same data evaluated at a new real-world time."""

        if reference_time.tzinfo is None:
            reference_time = reference_time.replace(
                tzinfo=UTC,
            )
        else:
            reference_time = reference_time.astimezone(
                UTC,
            )

        return State(
            self._products,
            self._rolling,
            reference_time,
        )

    def is_product_fresh(
        self,
        product: Product,
    ) -> bool:
        """Return whether one DWD product is still current."""

        values = self._values(
            product.key,
        )

        if not values:
            return False

        latest_timestamp = max(
            value.timestamp
            for value in values
        )

        return (
            latest_timestamp - RUN_CLOCK_TOLERANCE
            <= self._reference_time
            <= latest_timestamp
            + product.freshness_window
        )

    def has_initial_radar(self, groups: frozenset[str]) -> bool:
        """Check this entry's outputs, independent of other entries sharing the cell."""
        if SENSOR_GROUP_FORECAST in groups and self.is_product_fresh(RS) and self.precipitation_next_1h is not None:
            return True
        # A current RW measurement anchors the backfill even before a window is complete.
        if groups.intersection((SENSOR_GROUP_HISTORY, SENSOR_GROUP_ROLLING)) and self.is_product_fresh(RW):
            if self.precipitation_last_1h is not None:
                return True
        if not self.is_product_fresh(RV):
            return False
        if SENSOR_GROUP_CURRENT in groups and any(value is not None for value in (
            self.intensity_now, self.intensity_in_5min, self.intensity_in_10min,
            self.intensity_in_15min, self.maximum_precipitation_intensity,
        )):
            return True
        return SENSOR_GROUP_EVENT in groups and any(value is not None for value in (
            self.precipitation_active, self.precipitation_start, self.precipitation_outlook,
        ))

    def _values(
        self,
        key: str,
    ) -> tuple[ParsedValue, ...]:
        """Return parsed values of one product."""

        product = self._products.get(
            key,
        )

        if product is None:
            return ()

        return product.values

    def _last(
        self,
        key: str,
    ) -> ParsedValue | None:
        """Return the last parsed value of one product."""

        values = self._values(
            key,
        )

        if not values:
            return None

        return values[-1]

    def _sum_rs_hours(
        self,
        hours: int,
    ) -> float | None:
        """Return precipitation for consecutive future RS hours."""

        total = 0.0

        for hour in range(
            1,
            hours + 1,
        ):
            value = self._number_by_end_offset(
                "rs",
                hour * 60,
            )

            if value is None:
                return None

            total += value

        return total

    def _number_by_end_offset(
        self,
        key: str,
        offset_minutes: int,
    ) -> float | None:
        """Return one forecast value by interval end offset."""

        offset = timedelta(minutes=offset_minutes)
        for value in self._values(key):
            if value.valid_until - value.timestamp == offset:
                return value.value

        return None

    def _value_at_time(
        self,
        key: str,
        target_time: datetime,
    ) -> ParsedValue | None:
        """Return the value whose validity interval contains one time."""

        for value in self._values(
            key,
        ):
            if (
                value.valid_from
                <= target_time
                < value.valid_until
            ):
                return value

        return None

    def _rv_intensity_at_offset(
        self,
        offset_minutes: int,
    ) -> float | None:
        """Return RV intensity for a real-time offset."""

        target_time = (
            self._reference_time
            + timedelta(
                minutes=offset_minutes,
            )
        )

        value = self._value_at_time(
            "rv",
            target_time,
        )

        if (
            value is None
            or value.value is None
        ):
            return None

        return value.value * 12

    def _maximum_rv_intensity(
        self,
    ) -> float | None:
        """Return maximum RV intensity in the available next two hours."""

        window_start = self._reference_time

        window_end = (
            window_start
            + timedelta(
                hours=2,
            )
        )

        maximum: float | None = None

        for value in self._values(
            "rv",
        ):
            if (
                value.valid_until
                <= window_start
                or value.valid_from
                >= window_end
            ):
                continue

            if value.value is None:
                return None

            if (
                maximum is None
                or value.value > maximum
            ):
                maximum = value.value

        if maximum is None:
            return None

        return maximum * 12

    @property
    def precipitation_outlook(self) -> str | None:
        """Report positive evidence or a fully covered dry forecast."""
        values = self._values("rv")
        if not values:
            return None

        now = self._reference_time
        end = values[0].timestamp + timedelta(hours=2)
        covered_until = now
        for interval in values:
            if interval.valid_until <= now or interval.valid_from >= end:
                continue
            if interval.value is None:
                continue
            if interval.value > 0:
                return "active" if interval.valid_from <= now else "expected"
            if interval.valid_from <= covered_until:
                covered_until = max(covered_until, interval.valid_until)

        return "none_expected" if now < end <= covered_until else None

    def _first_positive_rv_start_minutes(
        self,
    ) -> int | None:
        """Return real minutes until the next positive RV interval starts."""

        now = self._reference_time
        covered_until = now
        for value in self._values("rv"):
            if value.valid_until <= now:
                continue
            if value.valid_from > covered_until or value.value is None:
                return None
            if value.value > 0:
                return max(0, ceil((value.valid_from - now).total_seconds() / 60))
            covered_until = max(covered_until, value.valid_until)

        return None

    @property
    def precipitation_last_1h(
        self,
    ) -> float | None:
        """Return precipitation during the last hour."""

        latest = self._last(
            "rw",
        )

        if latest is None:
            return None

        return latest.value

    @property
    def precipitation_last_2h(
        self,
    ) -> float | None:
        """Return precipitation during the last two hours."""

        return self._rolling.get(
            "rw_2h",
        )

    @property
    def precipitation_last_3h(
        self,
    ) -> float | None:
        """Return precipitation during the last three hours."""

        return self._rolling.get(
            "rw_3h",
        )

    @property
    def precipitation_last_6h(
        self,
    ) -> float | None:
        """Return the precipitation during the last 6 hours."""

        return self._rolling.get(
            "rw_6h",
        )

    @property
    def precipitation_last_9h(
        self,
    ) -> float | None:
        """Return the precipitation during the last 9 hours."""

        return self._rolling.get(
            "rw_9h",
        )

    @property
    def precipitation_last_12h(
        self,
    ) -> float | None:
        """Return the precipitation during the last 12 hours."""

        return self._rolling.get(
            "rw_12h",
        )

    @property
    def precipitation_last_24h(
        self,
    ) -> float | None:
        """Return the precipitation during the last 24 hours."""

        return self._rolling.get(
            "rw_24h",
        )

    @property
    def precipitation_last_36h(
        self,
    ) -> float | None:
        """Return the precipitation during the last 36 hours."""

        return self._rolling.get(
            "rw_36h",
        )

    @property
    def precipitation_last_48h(
        self,
    ) -> float | None:
        """Return the precipitation during the last 48 hours."""

        return self._rolling.get(
            "rw_48h",
        )

    @property
    def precipitation_next_1h(
        self,
    ) -> float | None:
        """Return forecast precipitation during the next hour."""

        return self._sum_rs_hours(
            1,
        )

    @property
    def precipitation_next_2h(
        self,
    ) -> float | None:
        """Return forecast precipitation during the next two hours."""

        return self._sum_rs_hours(
            2,
        )

    @property
    def intensity_now(
        self,
    ) -> float | None:
        """Return intensity for the RV interval containing the current time."""

        return self._rv_intensity_at_offset(
            0,
        )

    @property
    def precipitation_active(
        self,
    ) -> bool | None:
        """Return whether precipitation is present at the current time."""

        value = self._value_at_time(
            "rv",
            self._reference_time,
        )

        if (
            value is None
            or value.value is None
        ):
            return None

        return value.value > 0.0

    @property
    def intensity_in_5min(
        self,
    ) -> float | None:
        """Return intensity for the RV interval containing now plus 5 minutes."""

        return self._rv_intensity_at_offset(
            5,
        )

    @property
    def intensity_in_10min(
        self,
    ) -> float | None:
        """Return intensity for the RV interval containing now plus 10 minutes."""

        return self._rv_intensity_at_offset(
            10,
        )

    @property
    def intensity_in_15min(
        self,
    ) -> float | None:
        """Return intensity for the RV interval containing now plus 15 minutes."""

        return self._rv_intensity_at_offset(
            15,
        )

    @property
    def maximum_precipitation_intensity(
        self,
    ) -> float | None:
        """Return maximum available RV intensity from the current time onward."""

        return self._maximum_rv_intensity()

    @property
    def precipitation_start(
        self,
    ) -> int | None:
        """Return real minutes until precipitation is expected."""

        return self._first_positive_rv_start_minutes()

    @property
    def rw(
        self,
    ) -> tuple[ParsedValue, ...]:
        """Return RADOLAN-RW values."""

        return self._values(
            "rw",
        )

