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
from .storage import CacheSizeError, Storage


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
        self._unreadable: dict[datetime, set[tuple[int, int]]] = {}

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
        grid_cells: tuple[tuple[int, int], ...],
    ) -> dict[
        tuple[int, int],
        DecodedProduct,
    ]:
        """Read and decode one stored product for multiple grid cells."""

        # Keep the failure marker and a concurrent live correction in revision order.
        async with self._interval_lock:
            return await self._read_cells(interval.valid_from, grid_cells)

    async def _read_cells(
        self, start: datetime, grid_cells: tuple[tuple[int, int], ...],
    ) -> dict[tuple[int, int], DecodedProduct]:
        """Check the stored revision while holding the interval lock."""
        try:
            result = await self._storage.async_read_product(
                self._product, start, include_metadata=False,
            )
            return await self._decoder.async_decode_cells(result, grid_cells)
        except PRODUCT_FILE_ERRORS:
            self._unreadable.setdefault(start, set()).update(grid_cells)
            raise

    async def recheck_unreadable(self) -> bool:
        """Recover local intervals before contacting DWD, without writing files."""
        recovered = False
        # Release the lock between files so live updates can proceed.
        for start in tuple(self._unreadable):
            async with self._interval_lock:
                cells = self._unreadable.get(start)
                if cells is None:
                    continue
                try:
                    await self._read_cells(start, tuple(sorted(cells)))
                except PRODUCT_FILE_ERRORS:
                    continue
                del self._unreadable[start]
                recovered = True
        return recovered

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
    ) -> bool:
        """Report a published file or restored access to a marked interval."""

        async with self._interval_lock:
            try:
                if result.valid_from is None or result.valid_until is None:
                    raise ValueError("Validity interval missing.")

                start = result.valid_from.replace(second=0, microsecond=0)

                if not update_metadata and start in self._unreadable:
                    await self._repair_interval(result, start)
                else:
                    published = await self._storage.async_store_product(
                        result, update_metadata=update_metadata,
                    )
                    if not published:
                        # Verify the winner at the same cell used by Backfill.
                        await self._read_cells(start, ((0, 0),))
                        return False

                self._unreadable.pop(start, None)
                return True
            finally:
                self._invalidate()

    async def _repair_interval(self, result: FetchResult, start: datetime) -> None:
        """Recheck the current revision and validate all affected cells under the series lock."""
        cells = tuple(sorted(self._unreadable[start]))
        overwrite = True
        try:
            existing = await self._storage.async_read_product(
                self._product, start, include_metadata=False,
            )
        except FileNotFoundError:
            # A missing name is a gap, not permission to overwrite a new file.
            overwrite = False
        except CacheSizeError:
            # A regular file still exceeds the resource limit.
            pass
        else:
            try:
                await self._decoder.async_decode_cells(existing, cells)
            except PRODUCT_FILE_ERRORS:
                # The bounded read succeeded but the current bytes fail decoding.
                pass
            else:
                # A transient failure has resolved or the revision was corrected.
                return

        # Other read errors propagate above. Keep the marker and never overwrite
        # on the basis of an ordinary I/O error or an unsafe file type.
        await self._decoder.async_decode_cells(result, cells)
        if await self._storage.async_store_file(result, overwrite=overwrite) is None:
            # A different revision filled the gap. Check every affected cell
            # before clearing the marker for this interval.
            await self._read_cells(start, cells)

    async def prune(
        self,
        max_age: timedelta,
    ) -> None:
        """Delete products older than the configured age."""

        async with self._interval_lock:
            now = datetime.now(UTC) + RUN_CLOCK_TOLERANCE
            intervals = [item for item in await self._sorted_intervals() if item.valid_until <= now]
            retained = {item.valid_from for item in intervals}
            self._unreadable = {
                start: cells for start, cells in self._unreadable.items()
                if start in retained
            }
            if intervals:
                try:
                    await self._storage.async_delete_old_files(self._product, intervals[-1].valid_until - max_age)
                finally:
                    self._invalidate()
