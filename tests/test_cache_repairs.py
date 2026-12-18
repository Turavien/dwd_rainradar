"""Regression tests for revision-aware historical RW repairs."""

import asyncio
from datetime import UTC, datetime, timedelta
import gzip
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, call

import h5py
import pytest

from custom_components.dwd_rainradar.decoder import Decoder
from custom_components.dwd_rainradar.models import FetchResult, TimeInterval
from custom_components.dwd_rainradar.products import RW
from custom_components.dwd_rainradar.series import Series
from custom_components.dwd_rainradar.storage import CacheReadError, CacheSizeError, Storage

START = datetime(2026, 8, 29, 10, tzinfo=UTC)
END = START + RW.interval
INTERVAL = TimeInterval(START, END)
CELLS = ((12, 34), (56, 78))


def _result(payload, downloaded=True):
    return FetchResult(RW, downloaded, END, START, END, payload)


@pytest.fixture
def repair():
    storage = MagicMock()
    storage.async_read_product = AsyncMock(return_value=_result(b"live", False))
    storage.async_store_file = AsyncMock()
    storage.async_store_product = AsyncMock()
    storage.async_list_intervals = AsyncMock(return_value=[(START, END)])
    storage.async_delete_old_files = AsyncMock()
    decoder = MagicMock()
    decoder.async_decode_cells = AsyncMock(return_value={})
    series = Series(storage, decoder, RW)
    return series, storage, decoder


async def test_records_all_affected_cells(repair):
    series, _storage, decoder = repair
    decoder.async_decode_cells.side_effect = ValueError("invalid cell")
    for cell in CELLS:
        with pytest.raises(ValueError, match="invalid cell"):
            await series.read_interval_cells(INTERVAL, (cell,))
    assert series._unreadable == {START: set(CELLS)}
    assert await series.intervals() == []


async def test_transient_read_failure_preserves_recovered_live_revision(repair):
    series, storage, decoder = repair
    existing = _result(b"live", False)
    storage.async_read_product.side_effect = [OSError("temporary I/O"), existing]
    with pytest.raises(OSError, match="temporary I/O"):
        await series.read_interval_cells(INTERVAL, CELLS)
    assert await series.store(_result(b"historical"), update_metadata=False) is True
    decoder.async_decode_cells.assert_awaited_once_with(existing, CELLS)
    storage.async_store_file.assert_not_awaited()
    storage.async_store_product.assert_not_awaited()
    assert series.unreadable_count == 0
    assert await series.intervals() == [INTERVAL]


@pytest.mark.parametrize("error", [OSError("temporary I/O"), PermissionError("permission denied"), CacheReadError("size changed")])
async def test_persistent_read_error_does_not_authorize_overwrite(repair, error):
    series, storage, decoder = repair
    storage.async_read_product.side_effect = error
    with pytest.raises(type(error)):
        await series.read_interval_cells(INTERVAL, CELLS)
    with pytest.raises(type(error)):
        await series.store(_result(b"historical"), update_metadata=False)
    decoder.async_decode_cells.assert_not_awaited()
    storage.async_store_file.assert_not_awaited()
    storage.async_store_product.assert_not_awaited()
    assert series.unreadable_count == 1
    assert await series.intervals() == []


@pytest.mark.parametrize("failure, overwrite", [(FileNotFoundError("missing"), False), (CacheSizeError("oversized"), True)])
async def test_confirmed_missing_or_oversized_file_is_repaired(repair, failure, overwrite):
    series, storage, decoder = repair
    storage.async_read_product.side_effect = failure
    with pytest.raises(type(failure)):
        await series.read_interval_cells(INTERVAL, CELLS)
    candidate = _result(b"historical")
    await series.store(candidate, update_metadata=False)
    decoder.async_decode_cells.assert_awaited_once_with(candidate, CELLS)
    storage.async_store_file.assert_awaited_once_with(candidate, overwrite=overwrite)
    assert series.unreadable_count == 0


@pytest.mark.parametrize("candidate_fails", [False, True])
async def test_repair_rechecks_current_and_replacement_at_affected_cells(repair, candidate_fails):
    series, storage, decoder = repair
    existing = _result(b"bad", False)
    candidate = _result(b"historical")
    storage.async_read_product.return_value = existing
    decoder.async_decode_cells.side_effect = [
        ValueError("bad cell"), ValueError("still bad"),
        ValueError("replacement bad cell") if candidate_fails else {},
    ]
    with pytest.raises(ValueError, match="bad cell"):
        await series.read_interval_cells(INTERVAL, CELLS)
    if candidate_fails:
        with pytest.raises(ValueError, match="replacement bad cell"):
            await series.store(candidate, update_metadata=False)
        storage.async_store_file.assert_not_awaited()
        assert series.unreadable_count == 1
    else:
        await series.store(candidate, update_metadata=False)
        storage.async_store_file.assert_awaited_once_with(candidate, overwrite=True)
        assert series.unreadable_count == 0
    assert decoder.async_decode_cells.await_args_list == [
        call(existing, CELLS), call(existing, CELLS), call(candidate, CELLS),
    ]


async def test_live_correction_wins_before_historical_store(repair):
    series, storage, decoder = repair
    decoder.async_decode_cells.side_effect = ValueError("bad cell")
    with pytest.raises(ValueError):
        await series.read_interval_cells(INTERVAL, CELLS)
    corrected = _result(b"live correction")
    await series.store(corrected)
    historical = _result(b"historical")
    await series.store(historical, update_metadata=False)
    assert storage.async_store_product.await_args_list == [
        call(corrected, update_metadata=True), call(historical, update_metadata=False),
    ]
    storage.async_store_file.assert_not_awaited()
    assert series.unreadable_count == 0


async def test_failed_repair_write_keeps_marker(repair):
    series, storage, _decoder = repair
    storage.async_read_product.side_effect = FileNotFoundError
    with pytest.raises(FileNotFoundError):
        await series.read_interval_cells(INTERVAL, CELLS)
    storage.async_store_file.side_effect = OSError("write failed")
    with pytest.raises(OSError, match="write failed"):
        await series.store(_result(b"replacement"), update_metadata=False)
    assert series.unreadable_count == 1


async def test_prune_drops_markers_for_absent_intervals(repair):
    series, _storage, _decoder = repair
    series._unreadable = {START: set(CELLS), START - RW.interval: {(1, 2)}}
    await series.prune(timedelta(hours=49))
    assert series._unreadable == {START: set(CELLS)}


def test_oversized_regular_file_has_distinct_error(tmp_path):
    storage = Storage(SimpleNamespace(config=SimpleNamespace(config_dir=str(tmp_path))))
    path = storage._ensure_product_directory(RW.key) / "test.hdf5"
    path.write_bytes(b"abc")
    with pytest.raises(CacheSizeError, match="size limit"):
        storage._read_bounded(path, 2)


async def test_real_hdf5_repair_requires_affected_cells(tmp_path):
    """The backfill probe at (0, 0) alone cannot establish spatial validity."""
    async def execute(function, *args):
        return await asyncio.to_thread(function, *args)

    hass = SimpleNamespace(
        config=SimpleNamespace(config_dir=str(tmp_path)),
        async_add_executor_job=execute,
    )
    storage = Storage(hass)
    decoder = Decoder(hass)
    series = Series(storage, decoder, RW)
    original = gzip.decompress((Path(__file__).parent / "fixtures/dwd/rw.h5.gz").read_bytes())
    good = FetchResult(RW, True, None, data=original)
    await decoder.async_decode(good, (0, 0))
    assert good.valid_from is not None and good.valid_until is not None
    interval = TimeInterval(good.valid_from, good.valid_until)
    damaged = FetchResult(RW, True, good.timestamp, good.valid_from, good.valid_until, b"damaged")
    await series.store(damaged)
    with pytest.raises(ValueError):
        await series.read_interval_cells(interval, CELLS)

    buffer = BytesIO(original)
    with h5py.File(buffer, "r+") as file:
        data = file["dataset1/data1"]
        shape = data["data"].shape
        del data["data"]
        raster = data.create_dataset("data", shape=shape, chunks=(1, 32), dtype="f4")
        raster[CELLS[0]] = float("nan")
    candidate = FetchResult(RW, True, good.timestamp, data=buffer.getvalue())
    await decoder.async_decode(candidate, (0, 0))
    with pytest.raises(ValueError, match="Non-finite"):
        await series.store(candidate, update_metadata=False)
    assert (await storage.async_read_product(RW, interval.valid_from)).data == b"damaged"
    assert series.unreadable_count == 1
    await series.store(good, update_metadata=False)
    assert (await storage.async_read_product(RW, interval.valid_from)).data == original
    assert series.unreadable_count == 0
    assert set(await series.read_interval_cells(interval, CELLS)) == set(CELLS)


@pytest.mark.parametrize("valid", [False, True])
async def test_repair_validates_concurrent_revision(repair, valid):
    """A validated candidate cannot vouch for a different file that won the race."""
    series, storage, decoder = repair
    series._unreadable[START] = set(CELLS)
    winner = _result(b"concurrent", False)
    candidate = _result(b"historical")
    storage.async_read_product.side_effect = [FileNotFoundError(), winner]
    storage.async_store_file.return_value = None
    decoder.async_decode_cells.side_effect = [{}, {} if valid else ValueError("bad winner")]
    if valid:
        assert await series.store(candidate, update_metadata=False) is True
        assert series.unreadable_count == 0
    else:
        with pytest.raises(ValueError, match="bad winner"):
            await series.store(candidate, update_metadata=False)
        assert series._unreadable == {START: set(CELLS)}
    storage.async_store_file.assert_awaited_once_with(candidate, overwrite=False)
    assert decoder.async_decode_cells.await_args_list == [call(candidate, CELLS), call(winner, CELLS)]


async def test_recheck_skips_cleared_marker(repair):
    """A queued live correction may clear a marker while recheck waits for the lock."""
    series, storage, _ = repair
    series._unreadable[START] = set(CELLS)
    async with series._interval_lock:
        task = asyncio.create_task(series.recheck_unreadable())
        await asyncio.sleep(0)
        series._unreadable.clear()
    assert await task is False
    storage.async_read_product.assert_not_awaited()
