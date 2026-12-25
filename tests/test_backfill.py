"""Test DWD Rain Radar historical backfill."""

import asyncio
import errno
from datetime import (
    UTC,
    datetime,
    timedelta,
)
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from weakref import ref

from aiohttp import ClientError, ClientResponseError
import pytest

from custom_components.dwd_rainradar.backfill import Backfill
from custom_components.dwd_rainradar.history import History
from custom_components.dwd_rainradar.models import (
    FetchResult,
    RemoteProduct,
    TimeInterval,
)
from custom_components.dwd_rainradar.products import RW
from custom_components.dwd_rainradar.storage import Storage


BASE_TIME = datetime(
    2026,
    8,
    29,
    10,
    0,
    tzinfo=UTC,
)


def _remote(
    hours: int,
) -> RemoteProduct:
    """Create one remote RW product."""

    timestamp = (
        BASE_TIME
        + timedelta(
            hours=hours,
        )
    )

    return RemoteProduct(
        product=RW,
        timestamp=timestamp,
        filename=(
            "raa01-rw_10000-"
            f"{timestamp:%y%m%d%H%M}"
            "-dwd---bin.hdf5"
        ),
    )


def _result(
    remote_product: RemoteProduct,
) -> FetchResult:
    """Create one downloaded historical RW result."""

    return FetchResult(
        product=RW,
        downloaded=True,
        timestamp=remote_product.timestamp,
        valid_from=(
            remote_product.timestamp
            - RW.interval
        ),
        valid_until=remote_product.timestamp,
        data=b"rw",
    )


def _backfill() -> tuple[
    Backfill,
    MagicMock,
    MagicMock,
    MagicMock,
]:
    """Create a backfill service with mocked dependencies."""

    fetcher = MagicMock()
    history = MagicMock()
    history.recheck_unreadable = AsyncMock(return_value=False)
    history.unreadable_count = 0
    decoder = MagicMock()

    fetcher.async_list_remote_products = AsyncMock()
    fetcher.async_download_remote = AsyncMock()

    history.intervals = AsyncMock(
        return_value=[]
    )

    history.store = AsyncMock(return_value=True)
    history.prune = AsyncMock()

    decoder.async_decode = AsyncMock()

    return (
        Backfill(
            fetcher,
            history,
            decoder,
        ),
        fetcher,
        history,
        decoder,
    )


async def test_backfill_listing_failure() -> None:
    """Test a failed directory listing marks the backfill incomplete."""

    backfill, fetcher, history, _ = _backfill()

    fetcher.async_list_remote_products.side_effect = RuntimeError(
        "listing failed"
    )

    assert await backfill.async_backfill(
        BASE_TIME,
    ) == (
        False,
        False,
    )

    history.prune.assert_not_awaited()


async def test_backfill_skips_already_stored_products() -> None:
    """Test products already represented by local validity starts are skipped."""

    backfill, fetcher, history, decoder = _backfill()

    stored = _remote(
        1,
    )

    missing = _remote(
        2,
    )

    fetcher.async_list_remote_products.return_value = [
        stored,
        missing,
    ]

    history.intervals.return_value = [
        TimeInterval(
            valid_from=(
                stored.timestamp
                - RW.interval
            ),
            valid_until=stored.timestamp,
        )
    ]

    downloaded = _result(
        missing,
    )

    fetcher.async_download_remote.return_value = downloaded

    assert await backfill.async_backfill(
        BASE_TIME,
    ) == (
        True,
        True,
    )

    fetcher.async_download_remote.assert_awaited_once_with(
        missing,
    )

    decoder.async_decode.assert_awaited_once_with(
        downloaded,
        (0, 0),
    )

    history.store.assert_awaited_once_with(
        downloaded,
        update_metadata=False,
    )

    history.prune.assert_awaited_once_with()


async def test_backfill_continues_after_one_product_failure() -> None:
    """Test one corrupt historical product does not prevent later products."""

    backfill, fetcher, history, decoder = _backfill()

    first = _remote(
        1,
    )

    second = _remote(
        2,
    )

    fetcher.async_list_remote_products.return_value = [
        first,
        second,
    ]

    first_result = _result(
        first,
    )

    second_result = _result(
        second,
    )

    fetcher.async_download_remote.side_effect = [
        first_result,
        second_result,
    ]

    decoder.async_decode.side_effect = [
        ValueError(
            "invalid RW"
        ),
        MagicMock(),
    ]

    assert await backfill.async_backfill(
        BASE_TIME,
    ) == (
        False,
        True,
    )

    assert fetcher.async_download_remote.await_count == 2

    history.store.assert_awaited_once_with(
        second_result,
        update_metadata=False,
    )

    history.prune.assert_awaited_once_with()


async def test_backfill_prune_failure_marks_run_incomplete() -> None:
    """Test pruning failure is reported without losing backfill completion state."""

    backfill, fetcher, history, _ = _backfill()

    fetcher.async_list_remote_products.return_value = []

    history.prune.side_effect = RuntimeError(
        "prune failed"
    )

    assert await backfill.async_backfill(
        BASE_TIME,
    ) == (
        False,
        False,
    )


async def test_backfill_limits_work_per_run() -> None:
    """Test a single backfill run respects its work limit."""

    backfill, fetcher, history, _ = _backfill()

    remote_products = [
        _remote(
            index,
        )
        for index in range(
            1,
            backfill._MAX_BACKFILL_PRODUCTS + 2,
        )
    ]

    fetcher.async_list_remote_products.return_value = remote_products

    fetcher.async_download_remote.side_effect = [
        _result(
            remote_product,
        )
        for remote_product in remote_products
    ]

    assert await backfill.async_backfill(
        BASE_TIME,
    ) == (
        False,
        True,
    )

    assert fetcher.async_download_remote.await_count == (
        backfill._MAX_BACKFILL_PRODUCTS
    )

    assert history.store.await_count == (
        backfill._MAX_BACKFILL_PRODUCTS
    )


async def test_unreadable_local_archive_retries_listing():
    backfill, _, history, _ = _backfill()
    history.intervals.side_effect = OSError("unreadable directory")
    assert await backfill.async_backfill(BASE_TIME) == (False, False)
    history.prune.assert_not_awaited()


async def test_backfill_continues_after_work_limit():
    """A truncated batch must be followed by the remaining missing interval."""
    backfill, fetcher, history, decoder = _backfill()
    backfill._MAX_BACKFILL_PRODUCTS = 2
    products = [_remote(index) for index in (1, 2, 3)]
    fetcher.async_list_remote_products.return_value = products
    fetcher.async_download_remote.side_effect = _result
    intervals = []
    history.intervals.return_value = intervals

    async def store(result, *, update_metadata):
        assert not update_metadata
        intervals.append(TimeInterval(result.valid_from, result.valid_until))
        return True

    history.store.side_effect = store
    assert await backfill.async_backfill(BASE_TIME) == (False, True)
    assert await backfill.async_backfill(BASE_TIME) == (True, True)
    assert await backfill.async_backfill(BASE_TIME) == (True, False)
    assert fetcher.async_download_remote.await_count == 3
    assert decoder.async_decode.await_count == 3
    assert history.prune.await_count == 3


@pytest.mark.parametrize("target", ["directory", "live", "damaged", "missing"])
async def test_backfill_publication_outcome(tmp_path, target):
    """Use real history and storage when the destination changes after listing."""
    hass = SimpleNamespace(
        config=SimpleNamespace(config_dir=str(tmp_path)),
        async_add_executor_job=asyncio.to_thread,
    )
    storage = Storage(hass)
    _, fetcher, _, decoder = _backfill()
    decoder.async_decode_cells = AsyncMock(return_value={})
    history = History(storage, decoder)
    backfill = Backfill(fetcher, history, decoder)
    remote = _remote(1)
    fetcher.async_list_remote_products.return_value = [remote]
    path = storage.get_product_directory(RW.key) / storage._build_filename(
        RW, BASE_TIME, remote.timestamp,
    )

    async def download(product):
        if target == "directory":
            await asyncio.to_thread(path.mkdir)
        elif target != "missing":
            await asyncio.to_thread(path.write_bytes, target.encode())
        return _result(product)

    fetcher.async_download_remote.side_effect = download
    if target == "damaged":
        decoder.async_decode_cells.side_effect = ValueError("unreadable revision")

    outcome = await backfill.async_backfill(BASE_TIME)
    if target == "directory":
        assert outcome == (False, False), "unsafe target reported as published"
        assert await asyncio.to_thread(path.is_dir)
        decoder.async_decode_cells.assert_not_awaited()
    elif target == "missing":
        assert outcome == (True, True)
        assert await asyncio.to_thread(path.read_bytes) == b"rw"
        decoder.async_decode_cells.assert_not_awaited()
    else:
        assert outcome == (target == "live", False), "preserved file reported as published"
        assert await asyncio.to_thread(path.read_bytes) == target.encode()
        decoder.async_decode_cells.assert_awaited_once()
        saved, cells = decoder.async_decode_cells.await_args.args
        assert saved.data == target.encode()
        assert cells == ((0, 0),)
        assert history.unreadable_count == int(target == "damaged")


@pytest.mark.parametrize("outcomes", [(True, False), (False, True), (False, False)])
async def test_backfill_accumulates_changes(outcomes):
    """Preserving a revision must neither erase a change nor skip the next store."""
    backfill, fetcher, history, _ = _backfill()
    fetcher.async_list_remote_products.return_value = [_remote(1), _remote(2)]
    fetcher.async_download_remote.side_effect = _result
    history.store.side_effect = outcomes
    assert await backfill.async_backfill(BASE_TIME) == (True, any(outcomes))
    assert history.store.await_count == 2


@pytest.mark.parametrize("failure,limit", [
    pytest.param(TimeoutError(), 3, id="timeout"),
    pytest.param(ClientError("offline"), 3, id="connection"),
    pytest.param(ClientResponseError(MagicMock(), (), status=503), 3, id="server"),
    pytest.param(OSError(errno.ENOSPC, "full"), 1, id="full"),
    pytest.param(PermissionError(errno.EACCES, "denied"), 1, id="denied"),
])
async def test_backfill_bounds_outage(failure, limit, caplog):
    """Stop repeated failures, log one summary and allow the next run to succeed."""
    backfill, fetcher, history, _ = _backfill()
    products = [_remote(i) for i in range(1, 289)]
    fetcher.async_list_remote_products.return_value = products
    fetcher.async_download_remote.side_effect = _result
    if limit == 1:
        history.store.side_effect = failure
    else:
        fetcher.async_download_remote.side_effect = failure
    assert await backfill.async_backfill(BASE_TIME) == (False, False)
    assert fetcher.async_download_remote.await_count == limit, "unbounded RW requests"
    records = [r for r in caplog.records if r.name.endswith(".backfill") and r.levelno >= 30]
    assert len(records) == 1
    assert str(limit) in records[0].getMessage()
    history.prune.assert_awaited_once()
    fetcher.async_list_remote_products.return_value = products[:1]
    fetcher.async_download_remote.side_effect = _result
    history.store.side_effect = None
    assert await backfill.async_backfill(BASE_TIME) == (True, True)


async def test_backfill_isolates_file_errors():
    """A missing file, an invalid frame and a success each break a failure streak."""
    backfill, fetcher, history, _ = _backfill()
    items = [_remote(i) for i in range(1, 14)]
    fetcher.async_list_remote_products.return_value = items
    fetcher.async_download_remote.side_effect = [
        TimeoutError(), TimeoutError(), ClientResponseError(MagicMock(), (), status=404),
        TimeoutError(), TimeoutError(), ValueError("bad frame"),
        TimeoutError(), TimeoutError(), _result(items[8]),
        TimeoutError(), TimeoutError(), TimeoutError(), _result(items[12]),
    ]
    assert await backfill.async_backfill(BASE_TIME) == (False, True)
    assert fetcher.async_download_remote.await_count == 12
    history.store.assert_awaited_once_with(_result(items[8]), update_metadata=False)


async def test_backfill_recovers_locally_offline():
    """A temporary read error can resolve without a replacement download."""
    _, fetcher, _, decoder = _backfill()
    item = _remote(1)
    storage = MagicMock()
    storage.async_read_product = AsyncMock(side_effect=[OSError("temporary"), _result(item)])
    decoder.async_decode_cells = AsyncMock(return_value={})
    history = History(storage, decoder)
    cells = ((1, 2), (3, 4))
    with pytest.raises(OSError):
        await history._series.read_interval_cells(TimeInterval(BASE_TIME, item.timestamp), cells)
    fetcher.async_list_remote_products.side_effect = TimeoutError()
    backfill = Backfill(fetcher, history, decoder)
    outcome = await backfill.async_backfill(BASE_TIME)
    assert outcome == (False, True), "local recovery lost during DWD outage"
    assert history.unreadable_count == 0
    decoder.async_decode_cells.assert_awaited_once_with(_result(item), cells)
    fetcher.async_download_remote.assert_not_awaited()
    storage.async_store_file.assert_not_called()
    storage.async_store_product.assert_not_called()


async def test_backfill_keeps_unresolved_marker():
    """No matching remote product must not silence future local recovery."""
    _, fetcher, _, decoder = _backfill()
    item = _remote(1)
    storage = MagicMock()
    storage.async_read_product = AsyncMock(return_value=_result(item))
    storage.async_list_intervals = AsyncMock(return_value=[(BASE_TIME, item.timestamp)])
    storage.async_delete_old_files = AsyncMock()
    decoder.async_decode_cells = AsyncMock(side_effect=ValueError("damaged"))
    history = History(storage, decoder)
    history._series._unreadable[BASE_TIME] = {(2, 4)}
    fetcher.async_list_remote_products.return_value = []
    backfill = Backfill(fetcher, history, decoder)
    assert await backfill.async_backfill(BASE_TIME) == (False, False)
    assert history.unreadable_count == 1
    decoder.async_decode_cells.assert_awaited_once()
    storage.async_store_file.assert_not_called()
    fetcher.async_download_remote.assert_not_awaited()


async def test_backfill_honors_cancellation():
    backfill, fetcher, history, _ = _backfill()
    fetcher.async_list_remote_products.return_value = [_remote(1)]
    fetcher.async_download_remote.side_effect = asyncio.CancelledError
    with pytest.raises(asyncio.CancelledError):
        await backfill.async_backfill(BASE_TIME)
    history.prune.assert_not_awaited()


async def test_backfill_skips_bad_hdf5_files():
    """Several native decode errors must not block a later valid frame."""
    backfill, fetcher, history, decoder = _backfill()
    items = [_remote(i) for i in range(1, 5)]
    fetcher.async_list_remote_products.return_value = items
    fetcher.async_download_remote.side_effect = _result
    decoder.async_decode.side_effect = [OSError("bad HDF5") for _ in range(3)] + [None]
    assert await backfill.async_backfill(BASE_TIME) == (False, True)
    history.store.assert_awaited_once_with(_result(items[-1]), update_metadata=False)


@pytest.mark.parametrize("failure", ["none", "decode", "store", "disk_full"])
async def test_backfill_releases_result(failure):
    """Check result lifetime across retries and before pruning."""
    class TrackedResult(FetchResult):
        """Support weak references without changing FetchResult."""

    service, fetcher, history, decoder = _backfill()
    products = [_remote(1), _remote(2)]
    fetcher.async_list_remote_products.return_value = products
    live = []
    previous = None

    async def download(remote):
        nonlocal previous
        if previous is not None:
            live.append(previous() is not None)
        result = TrackedResult(RW, True, remote.timestamp, data=b"rw")
        previous = ref(result)
        return result

    async def decode(result, cell):
        if failure == "decode" and result.timestamp == products[0].timestamp:
            raise OSError("invalid frame")

    async def store(result, *, update_metadata):
        if result.timestamp == products[0].timestamp:
            if failure == "disk_full":
                raise OSError(errno.ENOSPC, "full")
            if failure == "store":
                raise OSError("transient")
        return True

    async def prune():
        live.append(previous is not None and previous() is not None)

    fetcher.async_download_remote = download
    decoder.async_decode = decode
    history.store = store
    history.prune = prune
    outcome = await service.async_backfill(BASE_TIME)
    assert outcome == (failure == "none", failure != "disk_full")
    assert len(live) == (1 if failure == "disk_full" else 2)
    assert not any(live), "RW result retained"
