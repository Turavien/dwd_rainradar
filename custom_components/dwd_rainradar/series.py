"""Generic time series for one DWD product."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from .decoder import PRODUCT_FILE_ERRORS, Decoder
from .models import (
    DecodedProduct,
    FetchResult,
    TimeInterval,
)
from .products import RUN_CLOCK_TOLERANCE, Product
from .storage import Storage


class Series:
    """Provide history access for a single DWD product."""

    def __init__(
        self,
        storage: Storage,
        decoder: Decoder,
        product: Product,
    ) -> None:
        """Initialize the series."""

        self._storage = storage
        self._decoder = decoder
        self._product = product
        self._interval_lock = asyncio.Lock()
        self._unreadable: set[datetime] = set()

        self._intervals: list[
            TimeInterval
        ] | None = None

    @property
    def unreadable_count(self) -> int:
        return len(self._unreadable)

    async def intervals(
        self,
    ) -> list[
        TimeInterval
    ]:
        """Return all validity intervals."""

        async with self._interval_lock:
            intervals = await self._sorted_intervals()
            if self._unreadable:
                return [interval for interval in intervals if interval.valid_from not in self._unreadable]
            return intervals

    async def _sorted_intervals(self) -> list[TimeInterval]:
        """Read the interval cache while holding the series lock."""
        if self._intervals is None:

            self._intervals = sorted(
                (
                    TimeInterval(
                        valid_from=start,
                        valid_until=end,
                    )
                    for start, end in await self._storage.async_list_intervals(
                        self._product,
                    )
                ),
                key=lambda interval: interval.valid_until,
            )

        return self._intervals

    def _invalidate(
        self,
    ) -> None:
        """Invalidate cached data."""

        self._intervals = None

    async def read_interval_cells(
        self,
        interval: TimeInterval,
        grid_cells: tuple[
            tuple[int, int],
            ...
        ],
    ) -> dict[
        tuple[int, int],
        DecodedProduct,
    ]:
        """Read and decode one stored product for multiple grid cells."""

        # Keep the failure marker and a concurrent live correction in revision order.
        async with self._interval_lock:
            try:
                result = await self._storage.async_read_product(
                    self._product, interval.valid_from, include_metadata=False,
                )
                return await self._decoder.async_decode_cells(result, grid_cells)
            except PRODUCT_FILE_ERRORS:
                self._unreadable.add(interval.valid_from)
                raise

    async def read_latest(
        self,
    ) -> FetchResult:
        """Read the newest stored product."""

        return await self._storage.async_read_latest_product(
            self._product,
        )

    async def store(
        self,
        result: FetchResult,
        *,
        update_metadata: bool = True,
    ) -> None:
        """Store a downloaded product."""

        async with self._interval_lock:
            try:
                if result.valid_from is None:
                    raise ValueError("Validity interval missing.")

                start = result.valid_from.replace(second=0, microsecond=0)

                if not update_metadata and start in self._unreadable:
                    # Replace only a known bad interval. Live HTTP validators are separate.
                    await self._storage.async_store_file(result, overwrite=True)
                else:
                    await self._storage.async_store_product(result, update_metadata=update_metadata)

                self._unreadable.discard(start)
            finally:
                self._invalidate()

    async def prune(
        self,
        max_age: timedelta,
    ) -> None:
        """Delete products older than the configured age."""

        async with self._interval_lock:
            now = datetime.now(UTC) + RUN_CLOCK_TOLERANCE
            intervals = [item for item in await self._sorted_intervals() if item.valid_until <= now]
            self._unreadable.intersection_update(item.valid_from for item in intervals)
            if intervals:
                try:
                    await self._storage.async_delete_old_files(self._product, intervals[-1].valid_until - max_age)
                finally:
                    self._invalidate()
