"""Generic time series access for stored DWD products."""

from __future__ import annotations

from datetime import (
    datetime,
    timedelta,
)

from .const import ROLLING_HOURS
from .decoder import PRODUCT_FILE_ERRORS, Decoder
from .models import (
    DecodedProduct,
    FetchResult,
    TimeInterval,
)
from .products import RW
from .series import Series
from .storage import Storage


class History:
    """Factory for product histories."""

    _ROLLING_WINDOWS = tuple((f"rw_{hours}h", hours) for hours in ROLLING_HOURS)

    def __init__(
        self,
        storage: Storage,
        decoder: Decoder,
    ) -> None:
        """Initialize the history service."""

        self._series = Series(
            storage,
            decoder,
            RW,
        )

    @property
    def unreadable_count(self) -> int:
        return self._series.unreadable_count

    async def recheck_unreadable(self) -> bool:
        """Report restored access to previously unreadable RW data."""
        return await self._series.recheck_unreadable()

    async def read_latest(
        self,
    ) -> FetchResult:
        """Read the newest stored product."""

        return await self._series.read_latest()

    async def store(
        self,
        result: FetchResult,
        *,
        update_metadata: bool = True,
    ) -> bool:
        """Report whether the available history changed."""

        return await self._series.store(
            result,
            update_metadata=update_metadata,
        )

    async def intervals(
        self,
    ) -> list[
        TimeInterval
    ]:
        """Return all available validity intervals."""

        return await self._series.intervals()

    async def prune(
        self,
    ) -> None:
        """Prune the stored history."""

        await self._series.prune(
            RW.retention,
        )

    async def intervals_before(
        self,
        timestamp: datetime,
        count: int,
    ) -> list[TimeInterval]:
        """Return a continuous chain of consecutive intervals."""

        tolerance = timedelta(
            minutes=1,
        )

        intervals = await self._series.intervals()

        if not intervals:
            return []

        current_index: int | None = None

        for index in range(
            len(intervals) - 1,
            -1,
            -1,
        ):

            candidate = intervals[
                index
            ]

            delta = (
                timestamp
                - candidate.valid_until
            )

            if (
                timedelta(0)
                <= delta
                <= tolerance
            ):
                current_index = index
                break

            if (
                candidate.valid_until
                < timestamp - tolerance
            ):
                break

        if current_index is None:
            return []

        chain = [
            intervals[current_index],
        ]

        while len(chain) < count:

            expected_end = (
                chain[-1].valid_from
            )

            predecessor: TimeInterval | None = None

            for index in range(
                current_index - 1,
                -1,
                -1,
            ):

                candidate = intervals[
                    index
                ]

                delta = (
                    expected_end
                    - candidate.valid_until
                )

                if (
                    timedelta(0)
                    <= delta
                    <= tolerance
                ):

                    predecessor = candidate
                    current_index = index
                    break

                if (
                    candidate.valid_until
                    < expected_end - tolerance
                ):
                    break

            if predecessor is None:
                break

            chain.append(
                predecessor,
            )

        chain.reverse()

        return chain

    async def rolling_summaries_cells(
        self,
        latest_rw: dict[
            tuple[int, int],
            DecodedProduct,
        ],
    ) -> dict[
        tuple[int, int],
        dict[str, float | None],
    ]:
        """Return rolling precipitation summaries for multiple grid cells."""

        if not latest_rw:
            return {}

        first_latest = next(
            iter(
                latest_rw.values(),
            )
        )

        if not first_latest.values:
            return {}

        anchor = first_latest.values[0].valid_from

        for decoded in latest_rw.values():

            if not decoded.values:
                return {}

            if (
                decoded.values[0].valid_from
                != anchor
            ):
                raise ValueError(
                    "RW grid cells do not share the same validity interval."
                )

        max_hours = max(
            hours
            for _, hours in self._ROLLING_WINDOWS
        )

        intervals = await self.intervals_before(
            anchor,
            max_hours - 1,
        )

        grid_cells = tuple(
            latest_rw.keys()
        )

        hourly_values: dict[
            tuple[int, int],
            list[float | None],
        ] = {
            grid_cell: [
                decoded.values[0].value,
            ]
            for grid_cell, decoded in latest_rw.items()
        }

        for interval in reversed(
            intervals,
        ):

            try:
                decoded_by_cell = await self._series.read_interval_cells(interval, grid_cells)
            except PRODUCT_FILE_ERRORS:
                # The prefix is complete for shorter windows. Backfill sees the bad interval as missing.
                break

            for grid_cell in grid_cells:

                decoded = decoded_by_cell[
                    grid_cell
                ]

                hourly_values[
                    grid_cell
                ].append(
                    decoded.values[0].value,
                )

        summaries: dict[
            tuple[int, int],
            dict[str, float | None],
        ] = {}

        for grid_cell in grid_cells:

            values = hourly_values[
                grid_cell
            ]

            cell_summary: dict[
                str,
                float | None,
            ] = {}

            for key, hours in self._ROLLING_WINDOWS:

                if len(
                    values,
                ) < hours:

                    cell_summary[
                        key
                    ] = None

                    continue

                window = values[
                    :hours
                ]

                valid = [value for value in window if value is not None]
                cell_summary[key] = sum(valid) if len(valid) == hours else None

            summaries[
                grid_cell
            ] = cell_summary

        return summaries
