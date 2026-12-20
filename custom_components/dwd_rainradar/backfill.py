"""Backfill for historical DWD products."""

from __future__ import annotations

import errno
import logging

from datetime import datetime

from aiohttp import ClientError, ClientResponseError

from .decoder import Decoder
from .fetcher import Fetcher
from .history import History
from .metrics import error_summary
from .models import FetchResult
from .products import RW

_LOGGER = logging.getLogger(__name__)


class Backfill:
    """Synchronize missing historical products."""

    _MAX_BACKFILL_PRODUCTS = 300
    _MAX_CONSECUTIVE_ERRORS = 3

    def __init__(
        self,
        fetcher: Fetcher,
        history: History,
        decoder: Decoder,
    ) -> None:
        """Initialize the backfill."""

        self._fetcher = fetcher
        self._history = history
        self._decoder = decoder

    async def async_backfill(
        self,
        since: datetime,
    ) -> tuple[
        bool,
        bool,
    ]:
        """Synchronize historical RW products."""

        changed = False
        try:
            changed = await self._history.recheck_unreadable()
            remote_products = (
                await self._fetcher.async_list_remote_products(
                    RW,
                    since,
                )
            )

            local_valid_from = {interval.valid_from for interval in await self._history.intervals()}

        except Exception as err:
            _LOGGER.error("Failed to list %s products for backfill: %s", RW.key, error_summary(err))

            return False, changed

        missing_products = [
            remote_product
            for remote_product in remote_products
            if (
                remote_product.timestamp - RW.interval
                not in local_valid_from
            )
        ]

        completed = len(missing_products) <= self._MAX_BACKFILL_PRODUCTS
        missing_products = missing_products[:self._MAX_BACKFILL_PRODUCTS]

        consecutive = 0
        failures = 0
        last_error = ""

        result: FetchResult | None
        for remote_product in missing_products:

            decoding = False
            try:

                result = (
                    await self._fetcher.async_download_remote(
                        remote_product,
                    )
                )

                # Native HDF5 also reports malformed individual files as OSError.
                decoding = True
                await self._decoder.async_decode(
                    result,
                    (0, 0),
                )

                decoding = False
                if await self._history.store(result, update_metadata=False):
                    changed = True

            except Exception as err:
                completed = False
                failures += 1
                last_error = f"{remote_product.timestamp.isoformat()}: {error_summary(err)}"
                if decoding:
                    consecutive = 0
                    continue
                if isinstance(err, OSError) and err.errno in (
                    errno.ENOSPC, errno.EDQUOT, errno.EROFS, errno.EACCES, errno.EPERM,
                ):
                    break
                # A missing publication or invalid frame is specific to one file.
                if isinstance(err, ClientResponseError) and err.status in (404, 410):
                    consecutive = 0
                elif isinstance(err, (ClientError, OSError)):
                    consecutive += 1
                    if consecutive >= self._MAX_CONSECUTIVE_ERRORS:
                        break
                else:
                    consecutive = 0
            else:
                consecutive = 0
            finally:
                # Release this RW payload before the next download or pruning.
                result = None

        if failures:
            _LOGGER.warning("RW backfill: %d failures, last: %s", failures, last_error)

        try:
            await self._history.prune()

        except Exception as err:
            completed = False
            _LOGGER.error("Failed to prune %s history: %s", RW.key, error_summary(err))

        # A missing remote replacement must not leave a local marker hidden forever.
        return completed and not self._history.unreadable_count, changed
