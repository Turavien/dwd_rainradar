"""Exercise time and numerical boundaries with actual HDF5 objects."""

import asyncio
from datetime import UTC, datetime, timedelta
from io import BytesIO
from math import isfinite, nextafter
from types import SimpleNamespace
import tarfile
from unittest.mock import AsyncMock, MagicMock

import h5py
import numpy as np
import pytest

from custom_components.dwd_rainradar.const import ROLLING_HOURS
from custom_components.dwd_rainradar.decoder import Decoder
from custom_components.dwd_rainradar.engine import Engine
from custom_components.dwd_rainradar.models import FetchResult, ProductMetadata
from custom_components.dwd_rainradar.parser import Parser, _MAX_SAFE_PRECIPITATION
from custom_components.dwd_rainradar.products import RS, RV, RW

CELL = (0, 0)
STAMP = datetime(2026, 8, 29, 10, tzinfo=UTC)


def _date(value):
    return np.bytes_(f"{value.year:04d}{value.month:02d}{value.day:02d}")


def _frame(product, stamp=STAMP, *, start=None, end=None, raw=3.0, gain=1.0, offset=0.0):
    """Use small allocated chunks, with the original DE1200 grid metadata."""
    if start is None:
        start = stamp - product.interval if product == RW else stamp
    if end is None:
        end = start + product.interval
    buffer = BytesIO()
    with h5py.File(buffer, "w") as file:
        file.create_group("what").attrs.update(
            date=_date(stamp), time=np.bytes_(stamp.strftime("%H%M%S")), object=np.bytes_("COMP"),
        )
        file.create_group("where").attrs.update(
            ysize=1200, xsize=1100, yscale=1000, xscale=1000,
            projdef=np.bytes_(
                "+proj=stere +lat_0=90 +lat_ts=60 +lon_0=10 +a=6378137 +b=6356752.31424518 "
                "+x_0=543196.835217764 +y_0=3622588.861931002 +units=m"
            ),
            LL_lat=45.69642538, LL_lon=3.566994635,
        )
        dataset = file.create_group("dataset1")
        dataset.create_group("what").attrs.update(
            startdate=_date(start), starttime=np.bytes_(start.strftime("%H%M%S")),
            enddate=_date(end), endtime=np.bytes_(end.strftime("%H%M%S")),
            prodname=np.bytes_("RW" if product == RW else f"{product.key.upper()}_top_view"),
        )
        data = dataset.create_group("data1")
        data.create_group("what").attrs.update(
            quantity=np.bytes_("ACRR"), gain=gain, offset=offset, nodata=255, undetect=254,
        )
        raster = data.create_dataset("data", (1200, 1100), chunks=(1, 2), dtype="f8")
        raster[CELL] = raw
    return buffer.getvalue()


def _tar(*frames):
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as archive:
        for index, frame in enumerate(frames):
            member = tarfile.TarInfo(f"frame-{index}.hdf5")
            member.size = len(frame)
            archive.addfile(member, BytesIO(frame))
    return buffer.getvalue()


@pytest.mark.parametrize(("raw", "gain", "offset", "message"), [
    (3.0, 1e308, 0.0, "Non-finite"),
    (1.0, 1e308, 1e308, "Non-finite"),
    (-3.0, 1e308, 0.0, "Non-finite"),
    (1.0, nextafter(_MAX_SAFE_PRECIPITATION, float("inf")), 0.0, "safe numeric range"),
])
def test_scaled_precipitation_rejects_unsafe_results(raw, gain, offset, message):
    with pytest.raises(ValueError, match=message):
        Parser().read_cells(_frame(RW, raw=raw, gain=gain, offset=offset), (CELL,), expected=RW)


@pytest.mark.parametrize(("raw", "gain", "offset", "value"), [
    (3.0, 0.5, 0.25, 1.75),
    (1.0, 1.0, -5.0, 0.0),
    (1.0, _MAX_SAFE_PRECIPITATION, 0.0, _MAX_SAFE_PRECIPITATION),
])
def test_scaled_precipitation_preserves_valid_results(raw, gain, offset, value):
    parsed = Parser().read_cells(_frame(RW, raw=raw, gain=gain, offset=offset), (CELL,), expected=RW)
    assert parsed[CELL].value == value


def test_numeric_headroom_covers_all_current_aggregations():
    limit = _MAX_SAFE_PRECIPITATION
    assert isfinite(sum([limit] * max(ROLLING_HOURS)))
    assert isfinite(limit * 2)
    assert isfinite(limit * 12)


def test_forecast_near_datetime_max_does_not_overflow():
    stamp = datetime(9999, 12, 31, 22, 30, tzinfo=UTC)
    frame = _frame(RS, stamp)
    parsed = Parser().read_cells(frame, (CELL,), expected=RS)
    assert parsed[CELL].valid_until == stamp + RS.interval
    with pytest.raises(ValueError, match="future"):
        Decoder(SimpleNamespace()).decode_cells(FetchResult(RS, True, None, data=_tar(frame)), (CELL,))


@pytest.mark.parametrize("end_offset", [-5, 125])
def test_forecast_outside_window_is_rejected(end_offset):
    end = STAMP + timedelta(minutes=end_offset)
    with pytest.raises(ValueError, match="Invalid time interval"):
        Parser().read_cells(_frame(RV, end=end, start=end - RV.interval), (CELL,), expected=RV)


def test_earliest_datetime_rejected_before_archive_arithmetic():
    stamp = datetime.min.replace(tzinfo=UTC) + RW.interval
    with pytest.raises(ValueError, match="Invalid time interval"):
        Parser().read_cells(_frame(RW, stamp), (CELL,), expected=RW)


def test_earliest_representable_retention_boundary_is_valid():
    stamp = datetime.min.replace(tzinfo=UTC) + RW.retention
    parsed = Parser().read_cells(_frame(RW, stamp), (CELL,), expected=RW)
    assert parsed[CELL].timestamp == stamp


@pytest.mark.parametrize("failure", ["date", "number"])
async def test_invalid_forecast_keeps_last_snapshot_and_other_product(hass, failure):
    """Use the real engine/decoder path; substitute only executor and storage."""
    async def execute(function, *args):
        return await asyncio.to_thread(function, *args)

    decoder = Decoder(SimpleNamespace(async_add_executor_job=execute))
    stamp = (datetime.now(UTC) - timedelta(minutes=1)).replace(second=0, microsecond=0)
    old_stamp = stamp - timedelta(minutes=5)
    old_result = FetchResult(RS, True, None, data=_tar(_frame(RS, old_stamp)))
    old_snapshot = await decoder.async_decode_cells(old_result, (CELL,))
    old_rv = FetchResult(RV, True, None, data=_tar(_frame(RV, old_stamp)))
    rv_snapshot = await decoder.async_decode_cells(old_rv, (CELL,))
    if failure == "date":
        frame = _frame(RS, datetime(9999, 12, 31, 22, 30, tzinfo=UTC))
    else:
        frame = _frame(RS, stamp, gain=1e308)
    bad = FetchResult(RS, True, None, data=_tar(frame))
    good = FetchResult(RV, True, None, data=_tar(_frame(RV, stamp, raw=7.0)))

    engine = Engine(hass)
    engine._products = (RS, RV)
    engine.register_grid_cell(CELL)
    engine._snapshots = {RS.key: old_snapshot, RV.key: rv_snapshot}
    engine._latest_product_timestamps = {RS.key: old_stamp, RV.key: old_stamp}
    engine._metadata_cache = {}
    engine._state_cache = {}
    engine._decoder = decoder
    engine._storage = SimpleNamespace(async_store_product=AsyncMock(), async_delete_old_files=AsyncMock())
    engine._update_failed = MagicMock()
    engine._update_resumed = MagicMock()

    engine._failed_products = set()
    remote_results = {RS.key: bad, RV.key: good}
    engine._async_fetch_latest_product = AsyncMock(side_effect=lambda product: remote_results[product.key])
    state = await engine._async_build_state(CELL)
    assert state._products[RS.key] is old_snapshot[CELL]
    assert state._products[RV.key].values[0].value == 7.0
    assert engine._latest_product_timestamps == {RS.key: old_stamp, RV.key: stamp}
    engine._storage.async_store_product.assert_awaited_once_with(good)
    engine._storage.async_delete_old_files.assert_awaited_once_with(RV, stamp + RV.interval)
    engine._update_failed.assert_called_once()
    key, error = engine._update_failed.call_args.args
    assert key == RS.key and isinstance(error, ValueError)
    assert ("future" if failure == "date" else "Non-finite") in str(error)
    engine._update_resumed.assert_called_once_with(RV.key)


@pytest.mark.parametrize(("prefix", "date", "time"), [
    ("", "2026829", "100000"),
    ("start", "20260829", "10000"),
    ("end", "20260829", "1000000"),
    ("", "2026082", "9100000"),
    ("start", "20260829", "10:000"),
    ("end", "２０２６0829", "100000"),
])
def test_odim_timestamp_requires_fixed_ascii_fields(prefix, date, time):
    """Check both fields separately, even when concatenation yields a valid timestamp."""
    buffer = BytesIO(_frame(RV))
    with h5py.File(buffer, "r+") as file:
        group = file["dataset1/what" if prefix else "what"]
        group.attrs[prefix + "date"] = np.bytes_(date.encode("utf-8"))
        group.attrs[prefix + "time"] = np.bytes_(time)
    with pytest.raises(ValueError, match="Invalid ODIM date or time format"):
        Parser().read_cells(buffer.getvalue(), (CELL,), expected=RV)


@pytest.mark.parametrize("product", [RS, RV], ids=["rs", "rv"])
@pytest.mark.parametrize("seconds", [30, 60])
def test_forecast_rejects_misaligned_lead(product, seconds):
    end = STAMP + timedelta(hours=1, seconds=seconds)
    frame = _frame(product, start=end - product.interval, end=end)
    with pytest.raises(ValueError, match="Invalid time interval"):
        Parser().read_cells(frame, (CELL,), expected=product)


def test_overlapping_rv_frames_are_rejected():
    """Two distinct five-minute frames cannot start only four minutes apart."""
    first = _frame(RV, raw=0)
    second = _frame(RV, start=STAMP + timedelta(minutes=4), raw=1)
    result = FetchResult(RV, True, None, data=_tar(first, second))
    with pytest.raises(ValueError, match="Invalid time interval"):
        Decoder(SimpleNamespace()).decode_cells(result, (CELL,))


@pytest.mark.parametrize("product", [RS, RV], ids=["rs", "rv"])
def test_forecast_accepts_aligned_gaps_and_midnight(product):
    """Allow missing frames, the full horizon and legitimate overlapping RS windows."""
    stamp = STAMP.replace(hour=23, minute=55, second=17)
    ends = [stamp + timedelta(minutes=m) for m in (0, 5, 15, 120)]
    frames = [_frame(product, stamp, start=end - product.interval, end=end) for end in ends]
    result = FetchResult(product, True, None, data=_tar(*reversed(frames)))
    decoded = Decoder(SimpleNamespace()).decode_cells(result, (CELL,))
    assert [value.valid_until for value in decoded[CELL].values] == ends
    assert result.valid_from == stamp - product.interval
    assert result.valid_until == ends[-1]


@pytest.mark.parametrize("product", [RS, RV], ids=["rs", "rv"])
@pytest.mark.parametrize("scenario", ["short", "gap", "same", "broken", "older", "seconds", "broken_second"])
async def test_offline_forecast_choice(hass, tmp_path, product, scenario):
    """Restart from real competing TARs, including missing leading and trailing frames."""
    hass.config.config_dir = str(tmp_path)
    now = (datetime.now(UTC) - timedelta(minutes=2)).replace(second=37, microsecond=0)
    old = now - timedelta(minutes=5)
    reader = Engine(hass)
    try:
        with pytest.raises(FileNotFoundError):
            await reader._storage.async_read_latest_product(product)

        async def publish(run, leads, raw, tag, damaged=False):
            ends = [run + timedelta(minutes=m) for m in leads]
            body = _tar(*(
                _frame(product, run, start=end - product.interval, end=end, raw=raw)
                for end in ends
            ))
            result = FetchResult(
                product, True, run, ends[0] - product.interval, ends[-1],
                b"broken" if damaged else body, ProductMetadata(etag=tag),
            )
            await reader._storage.async_store_product(result)

        if scenario == "seconds":
            old = now - timedelta(seconds=20)
        leading = {"short": 0, "same": 5, "gap": 15, "broken": 15, "older": 10, "seconds": 0, "broken_second": 10}
        await publish(old, [leading[scenario], 120], 7, '"old"', scenario in ("broken", "broken_second"))
        await publish(now, [10 if scenario in ("older", "broken_second") else 0], 3, '"new"')
    finally:
        await reader.async_shutdown()

    restarted = Engine(hass)
    cells = (CELL, (0, 1))
    for cell in cells:
        restarted.register_grid_cell(cell, frozenset({product.key}))
    restarted._fetcher.async_download = AsyncMock(side_effect=TimeoutError)
    decode = AsyncMock(wraps=restarted._decoder.async_decode_cells)
    restarted._decoder.async_decode_cells = decode
    try:
        state = await restarted.async_update(CELL)
        selected = state._products[product.key].values[0]
        assert selected.timestamp == now, "older forecast selected"
        assert selected.value == 3
        assert restarted._metadata_cache[product.key].etag == '"new"'
        assert set(restarted._snapshots[product.key]) == set(cells)
        assert decode.await_count == (1 if scenario == "short" else 2)
        assert all(call.args[1] == cells for call in decode.await_args_list)
        assert len(await restarted._storage.async_forecast_intervals(product)) == 2
    finally:
        await restarted.async_shutdown()


@pytest.mark.parametrize("product", [RS, RV], ids=["rs", "rv"])
@pytest.mark.parametrize("tag", ['"corrected"', None], ids=["etag", "no-validator"])
async def test_review14_shorter_correction(hass, tmp_path, product, tag):
    """Use the accepted revision for a new cell and after an offline restart."""
    hass.config.config_dir = str(tmp_path)
    stamp = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=1)
    demand = frozenset({product.key})
    second = (0, 1)

    def publication(last, raw, etag):
        ends = [stamp + timedelta(minutes=m) for m in (0, 5, 60, last)]
        body = _tar(*(
            _frame(product, stamp, start=end - product.interval, end=end, raw=raw)
            for end in ends
        ))
        return FetchResult(product, True, None, data=body, metadata=ProductMetadata(etag=etag))

    async def read(engine):
        state = await engine.async_update(CELL)
        return state.precipitation_next_1h if product == RS else state.intensity_now

    scale = 1 if product == RS else 12
    engine = Engine(hass)
    engine.register_grid_cell(CELL, demand)
    engine._fetcher.async_download = AsyncMock(side_effect=[
        publication(120, 7, '"original"'),
        publication(115, 3, tag),
        FetchResult(product, False, None, remote_checked=False),
        FetchResult(product, False, None, remote_checked=False),
    ])
    try:
        assert await read(engine) == 7 * scale
        assert await read(engine) == 3 * scale
        engine.register_grid_cell(second, demand)
        await engine.async_update(second)
        after = await read(engine)
        metadata = engine._metadata_cache[product.key]
        assert set(engine._snapshots[product.key]) == {CELL, second}
    finally:
        await engine.async_shutdown()

    restarted = Engine(hass)
    restarted.register_grid_cell(CELL, demand)
    restarted._fetcher.async_download = AsyncMock(side_effect=TimeoutError)
    try:
        offline = await read(restarted)
        assert (after, offline) == (3 * scale, 3 * scale), "lost accepted correction"
        assert metadata == restarted._metadata_cache[product.key] == ProductMetadata(etag=tag)
    finally:
        await restarted.async_shutdown()
