"""Engine for DWD data processing."""

from __future__ import annotations

import asyncio
import logging
from functools import partial
from hashlib import sha256
from time import monotonic

from collections import defaultdict
from collections.abc import Callable

from datetime import (
    UTC,
    datetime,
)

from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.core import HomeAssistant
from .backfill import Backfill
from .const import SENSOR_GROUP_ROLLING
from .decoder import PRODUCT_FILE_ERRORS, Decoder
from .fetcher import Fetcher
from .history import History
from .hymec import Hymec
from .metrics import Failures, Metrics, age_seconds, error_summary, update_failure_level
from .models import (
    DecodedProduct,
    FetchResult,
    ProductMetadata,
)
from .products import (
    Product,
    RUN_CLOCK_TOLERANCE,
    RS,
    RV,
    RW,
)
from .state import State
from .storage import ArchiveCleanup, Storage


_LOGGER = logging.getLogger(__name__)
_BACKFILL_RETRY_SECONDS = 300
_ALL_DEMAND = frozenset((RS.key, RV.key, RW.key, SENSOR_GROUP_ROLLING))
_PRODUCT_ERRORS = (ClientError, *PRODUCT_FILE_ERRORS)


async def _async_cached_forecast(
    storage: Storage, decoder: Decoder, product: Product, cells: tuple[tuple[int, int], ...],
) -> tuple[FetchResult, dict[tuple[int, int], DecodedProduct]]:
    """Compare actual runs, even if leading or trailing frames are missing."""
    best: tuple[FetchResult, dict[tuple[int, int], DecodedProduct]] | None = None
    run: datetime | None = None
    candidate: FetchResult | None
    intervals = await storage.async_forecast_intervals(product)
    for index, (start, end, filename) in enumerate(intervals):
        # The first frame ends at or after the analysis time. Filenames
        # omit seconds, so candidates in the same minute must be decoded.
        if run is not None and start + product.interval < run.replace(second=0, microsecond=0):
            break
        if best is not None:
            # Only the decoded cells and revision metadata are needed from here.
            best[0].data = None
        try:
            candidate = await storage.async_read_forecast(product, start, end, filename)
            values = await decoder.async_decode_cells(candidate, cells)
        except _PRODUCT_ERRORS:
            candidate = None
            # Re-raise directly. Retaining an exception in the raising frame
            # can keep the caller's downloaded payload alive via its traceback.
            if best is None and index == len(intervals) - 1:
                raise
            continue
        timestamp = next(iter(values.values())).values[0].timestamp
        # At equal analysis times, prefer the last publication verified by
        # filename and digest. Its corrected forecast may have fewer frames.
        if run is None or timestamp > run or (timestamp == run and candidate.revision_bound):
            best, run = (candidate, values), timestamp
        candidate = None
    if best is None:
        raise FileNotFoundError(f"No stored file for {product.key}")
    return best


class Engine:
    """Coordinate download, storage and parsing."""

    def __init__(
        self,
        hass: HomeAssistant,
    ) -> None:
        """Initialize the engine."""

        self._hass = hass
        self._cleanup = ArchiveCleanup()
        self._metrics = Metrics()

        self._storage = Storage(
            hass,
        )

        self._decoder = Decoder(hass, self._metrics)

        self._history = History(
            self._storage,
            self._decoder,
        )

        self._fetcher = Fetcher(async_get_clientsession(hass), self._metrics)

        self.hymec = Hymec(hass, self._fetcher, self._decoder, self._storage)
        self._snapshots: dict[str, dict[tuple[int, int], DecodedProduct]] = {}

        self._backfill = Backfill(
            self._fetcher,
            self._history,
            self._decoder,
        )

        self._products = (RS, RV, RW)

        self._update_lock = asyncio.Lock()
        self._completed_checks: dict[str, int] = {}
        self._demand_version = 0
        self._failed_products: set[str] = set()
        self._update_errors: defaultdict[str, Failures] = defaultdict(Failures)

        self._metadata_cache: dict[
            str,
            ProductMetadata,
        ] = {}

        self._latest_product_timestamps: dict[
            str,
            datetime,
        ] = {}

        self._state_cache: dict[
            tuple[int, int],
            State,
        ] = {}

        self._grid_cell_references: dict[tuple[int, int], list[frozenset[str]]] = {}

        self._rolling_cache_anchor: datetime | None = None

        self._rolling_cache_grid_cells: tuple[tuple[int, int], ...] = ()

        self._rolling_cache: dict[
            tuple[int, int],
            dict[str, float | None],
        ] = {}

        self._update_callbacks: set[
            Callable[
                [],
                None,
            ]
        ] = set()

        self._backfill_anchor: datetime | None = None
        self._backfill_retry_at = 0.0

        self._backfill_tasks: set[
            asyncio.Task[None]
        ] = set()

    @property
    def has_registered_cells(self) -> bool:
        """Include coordinators whose first refresh is still running."""
        return bool(self._grid_cell_references)

    def _needed(self, key: str) -> bool:
        """Short-circuit before touching metadata, storage or the network."""
        return any(key in request for entries in self._grid_cell_references.values() for request in entries)

    def _cells_for(self, key: str) -> set[tuple[int, int]]:
        """Resolve the union without duplicating a cell shared by several entries."""
        return {
            cell for cell, requests in self._grid_cell_references.items()
            if any(key in request for request in requests)
        }

    def register_grid_cell(
        self, grid_cell: tuple[int, int], demand: frozenset[str] = _ALL_DEMAND,
    ) -> None:
        """Keep individual registrations so reloading one entry preserves the others."""
        requests = self._grid_cell_references.setdefault(grid_cell, [])
        if demand.difference(*requests):
            self._state_cache.pop(grid_cell, None)
            self._demand_version += 1
        requests.append(demand)

    def unregister_grid_cell(
        self, grid_cell: tuple[int, int], demand: frozenset[str] = _ALL_DEMAND,
    ) -> None:
        """Drop only the products no longer needed at this cell."""
        requests = self._grid_cell_references[grid_cell]
        requests.remove(demand)
        if not requests:
            del self._grid_cell_references[grid_cell]
        removed = demand.difference(*requests)
        if removed or not requests:
            self._demand_version += 1
            self._state_cache.pop(grid_cell, None)
        for key in removed:
            self._snapshots.get(key, {}).pop(grid_cell, None)
        if SENSOR_GROUP_ROLLING in removed:
            self._rolling_cache_anchor = None
            self._rolling_cache_grid_cells = ()
            self._rolling_cache = {}
            if not self._needed(SENSOR_GROUP_ROLLING):
                self._backfill_anchor = None
                for task in self._backfill_tasks:
                    task.cancel()

    def register_update_callback(
        self,
        callback: Callable[
            [],
            None,
        ],
    ) -> None:
        """Register a callback for completed background updates."""

        self._update_callbacks.add(
            callback,
        )

    def unregister_update_callback(
        self,
        callback: Callable[
            [],
            None,
        ],
    ) -> None:
        """Unregister a background update callback."""

        self._update_callbacks.discard(
            callback,
        )

    async def _async_get_metadata(self, product: Product) -> ProductMetadata:
        """Restore cells and validators from the same decoded revision on first use."""
        if product.key not in self._metadata_cache:
            cells = tuple(sorted(self._cells_for(product.key)))
            # Like HymecNG, decode the archive before contacting DWD. Only the
            # selected cells and their revision markers survive this await.
            await self._async_product_cells(product, None, cells)
            # Never send validators for a missing or undecodable archive.
            self._metadata_cache.setdefault(product.key, ProductMetadata())
        return self._metadata_cache[product.key]

    def _update_failed(self, key: str, error: Exception) -> None:
        self._update_errors[key].record(error)
        if key not in self._failed_products:
            _LOGGER.log(update_failure_level(error), "Could not update %s: %s", key, error_summary(error))
            self._failed_products.add(key)

    def _update_resumed(self, key: str) -> None:
        if key in self._failed_products:
            _LOGGER.info("%s updates resumed", key)
            self._failed_products.remove(key)

    async def _async_fetch_latest_product(self, product: Product) -> FetchResult | None:
        """Check one product independently, respecting its publication schedule."""
        try:
            # A local timestamp must not postpone the first remote check.
            # DWD may already have corrected a run without changing its time.
            latest = self._latest_product_timestamps.get(product.key)
            metadata = await self._async_get_metadata(product)
            if not self._needed(product.key):
                return None
            return await self._fetcher.async_download(
                product, metadata, latest,
            )
        except (ClientError, OSError, ValueError) as err:
            self._update_failed(product.key, err)
            return None

    async def async_update(
        self,
        grid_cell: tuple[int, int],
    ) -> State:
        """Update all configured DWD products."""

        # A slow sequential pass can outlast the first product's retry interval.
        # Share only completed passes with callers already waiting for this lock.
        observed = self._completed_checks.copy()
        async with self._update_lock:
            if grid_cell not in self._grid_cell_references:
                return State({}, {})
            version = self._demand_version
            # A waiting coordinator can introduce a product after its turn in
            # the preceding pass. Share only checks that actually ran.
            remote = {
                p.key for p in self._products
                if observed.get(p.key) == self._completed_checks.get(p.key)
            }
            await self._cleanup.retry_due(self._needed)
            state = await self._async_build_state(grid_cell, remote=remote)
            for key in remote:
                self._completed_checks[key] = self._completed_checks.get(key, 0) + 1
            if version == self._demand_version:
                # A queued location can miss a shared publication if its first
                # archive read fails. Let the next poll retry even after a 304.
                shared = self._snapshots.keys() - remote
                if all(
                    grid_cell in self._snapshots[key] or grid_cell not in self._cells_for(key)
                    for key in shared
                ):
                    self._state_cache[grid_cell] = state
            else:
                # An executor job may have finished after a coordinator left.
                for key, snapshot in self._snapshots.items():
                    for stale in snapshot.keys() - self._cells_for(key):
                        del snapshot[stale]
            return state

    async def _async_refresh_product(
        self, product: Product, result: FetchResult | None,
    ) -> dict[tuple[int, int], DecodedProduct]:
        """Accept one product or retain its last usable snapshot."""
        cells = tuple(sorted(self._cells_for(product.key)))
        if not cells:
            return {}
        try:
            by_cell = await self._async_product_cells(product, result, cells)
        except _PRODUCT_ERRORS as err:
            self._update_failed(product.key, err)
            by_cell = await self._async_product_cells(product, None, cells)
        else:
            if result is not None and result.remote_checked:
                self._update_resumed(product.key)
        return by_cell

    async def _async_build_state(
        self, grid_cell: tuple[int, int], *, remote: set[str] | None = None,
    ) -> State:
        """Fetch and consume one publication before requesting the next."""
        deferred: list[tuple[Product, FetchResult | None]] = []
        refreshed: dict[str, dict[tuple[int, int], DecodedProduct]] = {}
        if remote is None:
            remote = {p.key for p in self._products}
        for product in self._products:
            if not self._needed(product.key):
                remote.discard(product.key)
                continue
            result = await self._async_fetch_latest_product(product) if product.key in remote else None
            if not self._needed(product.key):
                remote.discard(product.key)
                del result
                continue
            retry = product.key in self._failed_products or (
                product == RW and "rw_history" in self._failed_products
            )
            if result is not None and (result.downloaded or (result.remote_checked and retry)):
                self._state_cache.clear()

            if grid_cell in self._state_cache:
                # Only unchanged checks are deferred; they carry no HTTP body.
                deferred.append((product, result))
            else:
                refreshed[product.key] = await self._async_refresh_product(product, result)
            # Do not keep a downloaded payload alive during the next request.
            del result

        cached_state = self._state_cache.get(grid_cell)
        if cached_state is not None:
            if cached_state.rw and grid_cell in self._cells_for(SENSOR_GROUP_ROLLING):
                self._schedule_backfill(cached_state.rw[-1].valid_until)
            return cached_state.with_reference_time(datetime.now(UTC))

        # A later publication may have invalidated the cache. Earlier unchanged
        # checks must then participate in the rebuild, without downloading again.
        for product, result in deferred:
            refreshed[product.key] = await self._async_refresh_product(product, result)

        decoded_products = {
            key: by_cell[grid_cell] for key, by_cell in refreshed.items() if grid_cell in by_cell
        }
        rolling = {}
        rolling_cells = self._cells_for(SENSOR_GROUP_ROLLING)
        if RW.key in decoded_products and grid_cell in rolling_cells:
            try:
                await self._async_update_rolling({
                    cell: value for cell, value in refreshed[RW.key].items() if cell in rolling_cells
                })
            except _PRODUCT_ERRORS as err:
                self._update_failed("rw_history", err)
            else:
                self._update_resumed("rw_history")
                rolling = self._rolling_cache.get(grid_cell, {})

        return State(decoded_products, rolling)

    async def _async_update_rolling(
        self, rw: dict[tuple[int, int], DecodedProduct],
    ) -> None:
        """Anchor history and rolling totals to the current RW snapshot."""
        grid_cells = tuple(sorted(rw))
        latest = rw[grid_cells[0]].values[-1]
        anchor = latest.valid_from
        if self._rolling_cache_anchor != anchor or self._rolling_cache_grid_cells != grid_cells:
            with self._metrics.measure("rw.rolling"):
                summaries = await self._history.rolling_summaries_cells(
                    latest_rw=rw,
                )
            if not self._cells_for(SENSOR_GROUP_ROLLING).issuperset(grid_cells):
                # A subscriber left while history was being read.
                return
            self._rolling_cache = summaries
            self._rolling_cache_anchor = anchor
            self._rolling_cache_grid_cells = grid_cells
            if self._history.unreadable_count:
                self._backfill_anchor = None

        self._schedule_backfill(latest.valid_until)

    def _schedule_backfill(self, end: datetime) -> None:
        """Retry on regular updates, including cache hits, without a timer task."""
        if self._backfill_anchor == end or monotonic() < self._backfill_retry_at:
            return
        since = end - RW.retention + RW.interval / 2
        if self._start_backfill(since):
            self._backfill_anchor = end

    async def _async_product_cells(
        self, product: Product, result: FetchResult | None, cells: tuple[tuple[int, int], ...],
    ) -> dict[tuple[int, int], DecodedProduct]:
        """Keep all cells of each snapshot on a single product revision."""
        cached = self._snapshots.get(product.key, {})
        needs_download = result is not None and result.downloaded
        if not needs_download or product.key not in self._latest_product_timestamps:
            if all(cell in cached for cell in cells):
                return cached
            try:
                # The archive may have been corrected even at the same analysis time.
                # Decode all requested cells together before replacing the snapshot.
                stored, values = await self._async_cached_cells(product, cells)
                latest = self._latest_product_timestamps.get(product.key)
                if latest is not None and next(iter(values.values())).values[0].timestamp < latest:
                    raise ValueError(f"{product.key} cache predates the accepted radar run")
            except _PRODUCT_ERRORS as err:
                if result is None:
                    return cached
                if not result.remote_checked:
                    self._update_failed(product.key, err)
                    return cached
                if not result.downloaded:
                    if not self._needed(product.key):
                        return cached
                    result = await self._fetcher.async_download(product, force=True)
            else:
                self._state_cache.clear()
                # Only replacing an existing RW snapshot can hide a same-time
                # correction from the normal interval and cell checks.
                if product == RW and cached:
                    self._rolling_cache_anchor = None
                cached = self._remember_product(stored, values)
                del stored
                if not needs_download:
                    return cached

        assert result is not None  # noqa: S101 - Only a download can reach this branch.
        values = await self._decoder.async_decode_cells(result, cells)
        latest = self._latest_product_timestamps.get(product.key)
        if latest is not None and next(iter(values.values())).values[0].timestamp < latest:
            raise ValueError(f"{product.key} download predates the accepted radar run")
        if product == RW:
            await self._history.store(result)
            self._rolling_cache_anchor = None
        else:
            await self._storage.async_store_product(result)

        self._state_cache.clear()
        accepted = self._remember_product(result, values)
        if product == RW:
            await self._cleanup.run(product.key, self._history.prune)
        else:
            cutoff = next(iter(values.values())).values[-1].valid_until
            await self._cleanup.run(
                product.key, partial(self._storage.async_delete_old_files, product, cutoff),
            )
        return accepted

    async def _async_cached_cells(
        self, product: Product, cells: tuple[tuple[int, int], ...],
    ) -> tuple[FetchResult, dict[tuple[int, int], DecodedProduct]]:
        if product in (RS, RV):
            return await _async_cached_forecast(self._storage, self._decoder, product, cells)

        stored: FetchResult | None = None
        try:
            stored = await self._history.read_latest()
            return stored, await self._decoder.async_decode_cells(stored, cells)
        except _PRODUCT_ERRORS:
            latest_end = datetime.now(UTC) + RUN_CLOCK_TOLERANCE
            intervals = await self._storage.async_list_intervals(product)
            for start, end in sorted(intervals, key=lambda item: item[1], reverse=True):
                if end > latest_end:
                    continue
                if stored is not None and (stored.valid_until is None or end >= stored.valid_until):
                    continue
                try:
                    earlier = await self._storage.async_read_product(product, start, include_metadata=False)
                    return earlier, await self._decoder.async_decode_cells(earlier, cells)
                except _PRODUCT_ERRORS:
                    continue
            raise

    def _remember_product(
        self, result: FetchResult, snapshot: dict[tuple[int, int], DecodedProduct],
    ) -> dict[tuple[int, int], DecodedProduct]:
        key = result.product.key
        self._snapshots[key] = snapshot
        self._latest_product_timestamps[key] = next(iter(snapshot.values())).values[0].timestamp
        self._metadata_cache[key] = result.metadata
        return snapshot

    async def _async_backfill(
        self,
        since: datetime,
    ) -> None:
        """Run RW backfill and notify registered coordinators."""

        (
            completed,
            changed,
        ) = await self._backfill.async_backfill(
            since,
        )

        if not completed:
            self._backfill_anchor = None
            self._backfill_retry_at = monotonic() + _BACKFILL_RETRY_SECONDS

        if not changed:
            return

        # An in-flight rolling calculation may still publish its pre-backfill
        # result. Invalidate after that update has finished.
        async with self._update_lock:
            self._state_cache.clear()
            self._rolling_cache_anchor = None
            self._rolling_cache_grid_cells = ()
            self._rolling_cache = {}

        for callback in tuple(
            self._update_callbacks
        ):
            callback()

    def get_diagnostics(
        self,
        state: State | None,
    ) -> dict[str, object]:
        """Return non-sensitive runtime diagnostics."""

        products: dict[str, object] = {}

        for product in self._products:

            timestamp = self._latest_product_timestamps.get(
                product.key,
            )

            metadata = self._metadata_cache.get(
                product.key,
                ProductMetadata(),
            )

            products[
                product.key
            ] = {
                "age_seconds": age_seconds(timestamp),
                "last_product_timestamp": (
                    timestamp.isoformat()
                    if timestamp is not None
                    else None
                ),
                "fresh": (
                    state.is_product_fresh(
                        product,
                    )
                    if state is not None
                    else None
                ),
                "publication_interval_seconds": int(
                    product.publication_interval.total_seconds()
                ),
                "publication_delay_seconds": int(
                    product.publication_delay.total_seconds()
                ),
                "freshness_window_seconds": int(
                    product.freshness_window.total_seconds()
                ),
                "http_metadata": {
                    # Preserve revision comparisons without exporting an opaque HTTP value.
                    "etag_sha256": sha256(metadata.etag.encode()).hexdigest() if metadata.etag else None,
                    "last_modified": metadata.last_modified,
                },
            }

        return {
            "products": products,
            "operations": self._metrics.snapshot(),
            "archive_cleanup": self._cleanup.diagnostics(),
            "update_errors": {key: value.snapshot() for key, value in self._update_errors.items()},
            "failed_products": sorted(self._failed_products),
            "unreadable_rw_intervals": self._history.unreadable_count,
            "registered_grid_cells": len(
                self._grid_cell_references
            ),
            "config_entry_references": sum(
                len(requests) for requests in self._grid_cell_references.values()
            ),
            "state_cache_entries": len(
                self._state_cache
            ),
            "rolling_cache_entries": len(
                self._rolling_cache
            ),
            "rolling_cache_anchor": (
                self._rolling_cache_anchor.isoformat()
                if self._rolling_cache_anchor is not None
                else None
            ),
            "backfill_anchor": (
                self._backfill_anchor.isoformat()
                if self._backfill_anchor is not None
                else None
            ),
            "backfill_tasks": len(
                self._backfill_tasks
            ),
            "update_callbacks": len(
                self._update_callbacks
            ),
        }

    async def async_shutdown(
        self,
    ) -> None:
        """Cancel running background tasks."""

        await self.hymec.shutdown()

        tasks = tuple(
            self._backfill_tasks
        )

        for task in tasks:
            task.cancel()

        if tasks:
            await asyncio.gather(
                *tasks,
                return_exceptions=True,
            )

        self._backfill_tasks.clear()

    def _start_backfill(
        self,
        since: datetime,
    ) -> bool:
        """Start one RW backfill task."""

        if self._backfill_tasks:
            return False

        task = self._hass.async_create_background_task(
            self._async_backfill(
                since,
            ),
            "DWD Rain Radar RW backfill",
        )

        self._backfill_tasks.add(
            task,
        )

        task.add_done_callback(
            self._backfill_tasks.discard,
        )

        return True
