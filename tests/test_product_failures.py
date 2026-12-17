"""Exercise product outages across downloads, the on-disk cache and HA entities."""

import asyncio
from collections import Counter
from datetime import UTC, datetime, timedelta
from io import BytesIO
import tarfile
from unittest.mock import AsyncMock, MagicMock

from aiohttp import ClientResponseError
import h5py
import numpy as np
import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.dwd_rainradar.const import DEFAULT_SENSOR_GROUPS, DOMAIN
from custom_components.dwd_rainradar.engine import Engine
from custom_components.dwd_rainradar.fetcher import Fetcher
from custom_components.dwd_rainradar.models import FetchResult, ProductMetadata
from custom_components.dwd_rainradar.products import FileType, HYMEC, RS, RV, RW

CELL = (0, 0)
PRODUCTS = (RS, RV, RW)


def _frame(product, stamp, *, values=(3, 7)):
    """Build a small ODIM product with the same wrapper used by the downloader."""
    start = stamp - product.interval if product == RW else stamp
    end = stamp if product == HYMEC else start + product.interval
    buffer = BytesIO()
    with h5py.File(buffer, "w") as f:
        f.create_group("what").attrs.update(date=np.bytes_(stamp.strftime("%Y%m%d")), time=np.bytes_(stamp.strftime("%H%M%S")))
        f["what"].attrs["object"] = np.bytes_("COMP")
        f.create_group("where").attrs.update(
            ysize=1200, xsize=1100, yscale=1000, xscale=1000, projdef=np.bytes_(
                "+proj=stere +lat_0=90 +lat_ts=60 +lon_0=10 +a=6378137 +b=6356752.31424518 "
                "+x_0=543196.835217764 +y_0=3622588.861931002 +units=m"
            ),
            LL_lat=45.69642538, LL_lon=3.566994635,
        )
        dataset = f.create_group("dataset1")
        dataset.create_group("what").attrs.update(
            startdate=np.bytes_(start.strftime("%Y%m%d")), starttime=np.bytes_(start.strftime("%H%M%S")),
            enddate=np.bytes_(end.strftime("%Y%m%d")), endtime=np.bytes_(end.strftime("%H%M%S")),
            prodname=np.bytes_("HymecNG_top_view" if product == HYMEC else ("RW" if product == RW else f"{product.key.upper()}_top_view")),
        )
        data = dataset.create_group("data1")
        data.create_group("what").attrs.update(quantity=np.bytes_("CLASS" if product == HYMEC else "ACRR"), gain=1, offset=0, nodata=255, undetect=254)
        shape = (1200, 1100)
        raster = data.create_dataset("data", shape, chunks=(1, 2), dtype="u1")
        raster[0, :2] = values
    if product.file_type == FileType.HDF5:
        return buffer.getvalue()
    archive = BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as tar:
        member = tarfile.TarInfo("frame.hdf5")
        member.size = len(buffer.getvalue())
        buffer.seek(0)
        tar.addfile(member, buffer)
    return archive.getvalue()


@pytest.fixture
def radar(hass, tmp_path, monkeypatch):
    hass.config.config_dir = str(tmp_path)
    failures = set()
    requests = Counter()
    stamp = (datetime.now(UTC) - timedelta(minutes=1)).replace(second=17, microsecond=0)
    frames = {p: _frame(p, stamp) for p in (*PRODUCTS, HYMEC)}

    async def download(self, product, url, metadata=None):
        requests[product] += 1
        if product in failures:
            raise ClientResponseError(MagicMock(real_url=url), (), status=503, message="Unavailable")
        return FetchResult(product, True, None, data=frames[product], metadata=ProductMetadata(etag='"1"'))

    monkeypatch.setattr(Fetcher, "_async_download", download)
    monkeypatch.setattr(Fetcher, "async_list_remote_products", AsyncMock(return_value=[]))
    return failures, requests, frames, stamp


@pytest.mark.parametrize("offline", [(RS,), (RV,), (RW,), (RS, RV), PRODUCTS], ids=["rs", "rv", "rw", "rs-rv", "all"])
async def test_first_setup_partial_outage_and_recovery(hass, radar, offline):
    failures, requests, _, _ = radar
    failures.update(offline)
    entry = MockConfigEntry(
        domain=DOMAIN, title="Radar", version=1, minor_version=7,
        data={"grid_cell": CELL}, options={"sensor_groups": DEFAULT_SENSOR_GROUPS},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        coordinator = entry.runtime_data.coordinator
        engine = coordinator._engine
        await engine.hymec._task
        await coordinator.async_refresh()
        assert coordinator.last_update_success
        entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)

        def state(key):
            entity, = (row for row in entities if row.translation_key == key)
            return hass.states.get(entity.entity_id).state

        assert state("precipitation_type") == "rain"
        for product, key in [(RS, "precipitation_next_1h"), (RV, "intensity_now"), (RW, "precipitation_last_1h")]:
            assert (state(key) == "unavailable") == (product in failures)
            assert requests[product] == 1

        failures.clear()
        engine._fetcher._last_remote_checks.clear()  # next scheduled retry
        await coordinator.async_refresh()
        assert float(state("precipitation_next_1h")) == 3
        assert float(state("intensity_now")) == 36
        assert float(state("precipitation_last_1h")) == 3
        assert not engine._failed_products
        for product in offline:
            assert engine.get_diagnostics(coordinator.data)["update_errors"][product.key]["errors"] >= 1
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_restart_uses_disk_during_outage_and_rejects_damaged_download(hass, radar):
    failures, requests, frames, stamp = radar
    first = Engine(hass)
    first.register_grid_cell(CELL)
    await first.async_update(CELL)
    await first.async_shutdown()

    failures.update(PRODUCTS)
    restarted = Engine(hass)
    restarted.register_grid_cell(CELL)
    state = await restarted.async_update(CELL)
    assert all(state.is_product_fresh(p) for p in PRODUCTS)
    later = state.with_reference_time(stamp + timedelta(minutes=14))
    assert not later.is_product_fresh(RS) and not later.is_product_fresh(RV)
    assert later.is_product_fresh(RW)
    restarted.register_grid_cell((0, 1))
    assert (await restarted.async_update((0, 1))).precipitation_last_1h == 7
    assert all(requests[p] == 2 for p in PRODUCTS)
    await restarted.async_shutdown()

    failures.clear()
    frames[RV] = b"damaged TAR"
    third = Engine(hass)
    third.register_grid_cell(CELL)
    state = await third.async_update(CELL)
    assert state.intensity_now == 36
    assert third._failed_products == {RV.key}
    await third.async_shutdown()


async def test_rw_history_failure_keeps_hourly_value_and_forecasts(hass, radar, monkeypatch):
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    summaries = AsyncMock(side_effect=[OSError("history read failed"), {CELL: {"rw_2h": 6}}])
    monkeypatch.setattr(engine._history, "rolling_summaries_cells", summaries)
    state = await engine.async_update(CELL)
    assert state.intensity_now == 36
    assert state.precipitation_last_1h == 3
    assert state.precipitation_last_2h is None
    assert state.is_product_fresh(RS)
    monkeypatch.setattr(engine._fetcher, "async_download", AsyncMock(side_effect=[
        FetchResult(p, False, None) for p in PRODUCTS
    ]))
    assert (await engine.async_update(CELL)).precipitation_last_2h == 6
    assert not engine._failed_products
    await engine.async_shutdown()


async def test_throttled_missing_cache_recovers_on_not_modified(hass, radar, monkeypatch):
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    remote = engine._fetcher.async_download
    checked = False

    async def conditional(product, *args, force=False):
        if product == RS and not force:
            return FetchResult(product, False, None, remote_checked=checked)
        return await remote(product, *args, force=force)

    monkeypatch.setattr(engine._fetcher, "async_download", conditional)
    assert not (await engine.async_update(CELL)).is_product_fresh(RS)
    checked = True
    assert (await engine.async_update(CELL)).is_product_fresh(RS)
    assert radar[1][RS] == 1
    await engine.async_shutdown()


async def test_timeout_retry_is_measured_from_failure(hass, freezer, monkeypatch):
    fetcher = Fetcher(MagicMock())
    started = datetime.now(UTC)

    async def timeout(**kwargs):
        freezer.move_to(started + timedelta(seconds=31))
        raise TimeoutError("request timed out")

    monkeypatch.setattr(fetcher, "_async_download", timeout)
    with pytest.raises(TimeoutError):
        await fetcher.async_download(RS)
    assert not (await fetcher.async_download(RS)).remote_checked


async def test_new_location_after_rw_cleanup_failure_uses_one_revision(hass, radar, monkeypatch):
    engine = Engine(hass)
    monkeypatch.setattr(engine, "_start_backfill", lambda since: False)
    engine.register_grid_cell(CELL)
    first = await engine.async_update(CELL)
    assert first.precipitation_last_1h == 3
    _, _, _, stamp = radar
    revised = BytesIO(_frame(RW, stamp))
    with h5py.File(revised, "r+") as archive:
        archive["dataset1/data1/data"][0, :2] = [9, 5]
    revision = FetchResult(RW, True, None, data=revised.getvalue(), metadata=ProductMetadata(etag='"2"'))
    monkeypatch.setattr(engine._history, "prune", AsyncMock(side_effect=OSError("prune failed")))
    monkeypatch.setattr(engine._fetcher, "async_download", AsyncMock(side_effect=[
        FetchResult(RS, False, None), FetchResult(RV, False, None), revision,
        *(FetchResult(p, False, None, remote_checked=False) for p in PRODUCTS),
        *(FetchResult(p, False, None, remote_checked=False) for p in PRODUCTS),
    ]))
    assert (await engine.async_update(CELL)).precipitation_last_1h == 9, "RW cleanup hid revision"
    assert engine._metadata_cache[RW.key] == revision.metadata
    assert RW.key not in engine._failed_products
    assert engine.get_diagnostics(None)["archive_cleanup"]["pending"] == [RW.key]
    engine.register_grid_cell((0, 1))
    assert (await engine.async_update((0, 1))).precipitation_last_1h == 5
    assert (await engine.async_update(CELL)).precipitation_last_1h == 9
    assert engine._metadata_cache[RW.key] == revision.metadata
    await engine.async_shutdown()


@pytest.mark.parametrize("product", PRODUCTS)
async def test_older_download_preserves_accepted_run(hass, radar, product):
    _, _, _, stamp = radar
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    try:
        await engine.async_update(CELL)
        accepted = engine._snapshots[product.key]
        previous = await engine._storage.async_read_latest_product(product)
        late = FetchResult(product, True, None, data=_frame(product, stamp - timedelta(minutes=5)))
        with pytest.raises(ValueError, match="predates"):
            await engine._async_product_cells(product, late, (CELL,))
        assert engine._snapshots[product.key] is accepted
        assert (await engine._storage.async_read_latest_product(product)).data == previous.data
    finally:
        await engine.async_shutdown()


@pytest.mark.parametrize("product", PRODUCTS)
async def test_first_download_after_restart_preserves_newer_archive(hass, radar, product):
    _, _, frames, stamp = radar
    first = Engine(hass)
    first.register_grid_cell(CELL)
    await first.async_update(CELL)
    await first.async_shutdown()

    frames[product] = _frame(product, stamp - timedelta(minutes=5))
    restarted = Engine(hass)
    restarted.register_grid_cell(CELL)
    try:
        await restarted.async_update(CELL)
        assert restarted._latest_product_timestamps[product.key] == stamp
        assert product.key in restarted._failed_products
    finally:
        await restarted.async_shutdown()


async def test_future_rw_never_prunes_good_history(hass, radar):
    _, _, frames, stamp = radar
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    try:
        await engine.async_update(CELL)
        accepted = await engine._history.read_latest()
        future = stamp + timedelta(days=3)
        frames[RW] = _frame(RW, future)
        with pytest.raises(ValueError, match="future"):
            await engine._async_product_cells(RW, FetchResult(RW, True, None, data=frames[RW]), (CELL,))
        assert (await engine._history.read_latest()).data == accepted.data
        # Simulate an old installation that already wrote such a file.
        await engine._storage.async_store_file(FetchResult(
            RW, True, future, future - timedelta(hours=1), future, frames[RW],
        ))
        await engine._history.prune()
        assert (await engine._history.read_latest()).data == accepted.data
        correction = FetchResult(RW, True, None, data=_frame(RW, stamp + timedelta(minutes=1)))
        await engine._async_product_cells(RW, correction, (CELL,))
        assert engine._latest_product_timestamps[RW.key] == stamp + timedelta(minutes=1)
    finally:
        await engine.async_shutdown()


async def test_damaged_rw_keeps_short_windows_and_repairs_only_bad_revision(hass, radar, monkeypatch):
    from custom_components.dwd_rainradar.models import RemoteProduct

    _, _, _, stamp = radar
    stamp = stamp.replace(second=0)
    engine = Engine(hass)
    hour = timedelta(hours=1)
    cells = (CELL,)
    archive = engine._history
    raw = {}
    for age in reversed(range(48)):
        end = stamp - age * hour
        raw[end] = _frame(RW, end)
        result = FetchResult(RW, True, end, end-hour, end, raw[end], ProductMetadata(etag='"live"'))
        if age == 30:
            result.data = b"damaged"
        await archive.store(result)
    latest = await engine._decoder.async_decode_cells(await archive.read_latest(), cells)
    with monkeypatch.context() as patch:
        def unexpected_metadata_read(*args):
            pytest.fail("rolling totals must not reread live HTTP metadata")
        patch.setattr(engine._storage, "_read_metadata", unexpected_metadata_read)
        sums = (await archive.rolling_summaries_cells(latest))[CELL]
    assert sums["rw_24h"] == 72 and sums["rw_36h"] is None
    assert archive.unreadable_count == 1
    missing = stamp - 30 * hour
    remote = RemoteProduct(RW, missing, "historical")
    engine._fetcher.async_list_remote_products = AsyncMock(return_value=[remote])
    historical = FetchResult(RW, True, missing, missing-hour, missing, raw[missing])
    engine._fetcher.async_download_remote = AsyncMock(return_value=historical)
    assert await engine._backfill.async_backfill(stamp - 49 * hour) == (True, True)
    assert archive.unreadable_count == 0
    assert (await archive.rolling_summaries_cells(latest))[CELL]["rw_48h"] == 144
    assert (await engine._storage.async_read_metadata(RW.key)).etag == '"live"'
    # Mark it bad once more, then let a live correction win before backfill stores.
    await archive.store(FetchResult(RW, True, missing, missing-hour, missing, b"wrong"))
    await archive.rolling_summaries_cells(latest)
    correction = BytesIO(raw[missing])
    with h5py.File(correction, "r+") as f:
        f["dataset1/data1/data"][CELL] = 9
    revised = FetchResult(RW, True, missing, missing-hour, missing, correction.getvalue(), ProductMetadata(etag='"revision"'))
    await archive.store(revised)
    await archive.store(historical, update_metadata=False)
    stored = await engine._storage.async_read_product(RW, missing-hour)
    assert stored.data == revised.data and stored.metadata == revised.metadata


async def test_restart_skips_unusable_archives_and_drops_their_validators(hass, radar):
    _, _, _, stamp = radar
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    for age in (2, 1, 0):
        run = stamp - timedelta(hours=age)
        data = b"bad" if age < 2 else _frame(RW, run)
        await engine._storage.async_store_product(FetchResult(
            RW, True, run, run - timedelta(hours=1), run, data, ProductMetadata(etag=f'"{age}"'),
        ))
    cached = await engine._async_product_cells(RW, None, (CELL,))
    assert cached[CELL].values[0].timestamp == stamp - timedelta(hours=2)
    assert cached[CELL].metadata == ProductMetadata()
    # When no valid predecessor remains, keep the outage local to RW.
    newest = stamp - timedelta(hours=2)
    await engine._storage.async_store_file(FetchResult(RW, True, newest, newest - timedelta(hours=1), newest, b"bad"))
    restarted = Engine(hass)
    assert await restarted._async_product_cells(RW, None, (CELL,)) == {}


async def test_added_location_cannot_merge_an_older_disk_run(hass, radar):
    _, _, _, stamp = radar
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    await engine.async_update(CELL)
    try:
        path = next(engine._storage.get_product_directory("rv").glob("*.tar"))
        path.unlink()
        old_stamp = stamp - timedelta(minutes=5)
        old = FetchResult(RV, True, None, data=_frame(RV, old_stamp))
        await engine._decoder.async_decode_cells(old, (CELL,))
        await engine._storage.async_store_product(old)
        other = (0, 1)
        cached = await engine._async_product_cells(RV, None, (CELL, other))
        assert cached[CELL].values[0].timestamp == stamp and other not in cached
    finally:
        await engine.async_shutdown()


async def test_connection_transitions_log_once_and_product_errors_warn(hass, caplog):
    import logging

    engine = Engine(hass)
    caplog.set_level(logging.INFO, logger="custom_components.dwd_rainradar.engine")
    engine._update_failed("rs", TimeoutError("timeout"))
    engine._update_failed("rs", TimeoutError("timeout"))
    engine._update_resumed("rs")
    engine._update_resumed("rs")
    engine._update_failed("rs", ValueError("invalid grid"))
    messages = [(r.levelname, r.getMessage()) for r in caplog.records if r.name.endswith("dwd_rainradar.engine")]
    assert messages == [
        ("INFO", "Could not update rs: TimeoutError"),
        ("INFO", "rs updates resumed"),
        ("WARNING", "Could not update rs: ValueError"),
    ]


@pytest.mark.parametrize("archived", [False, True])
async def test_queued_location_during_partial_outage(hass, radar, monkeypatch, archived):
    """Keep distinct cell values during slow failures and recover on the next poll."""
    _, requests, _, stamp = radar
    if archived:
        initial = Engine(hass)
        initial.register_grid_cell(CELL)
        await initial.async_update(CELL)
        await initial.async_shutdown()
        requests.clear()

    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    other = (0, 1)
    now = stamp + timedelta(minutes=1)
    clock = MagicMock()
    clock.now.side_effect = lambda tz: now
    monkeypatch.setattr("custom_components.dwd_rainradar.fetcher.datetime", clock)
    entered = asyncio.Event()
    release = asyncio.Event()
    download = engine._fetcher._async_download

    async def partial(product, url, metadata):
        nonlocal now
        if product == RV:
            return await download(product, url, metadata)
        requests[product] += 1
        if product == RW:
            entered.set()
            await release.wait()
        now += timedelta(seconds=30)
        raise TimeoutError

    engine._fetcher._async_download = partial
    try:
        first = asyncio.create_task(engine.async_update(CELL))
        await asyncio.wait_for(entered.wait(), 10)
        # RV has already been processed for the first location.
        engine.register_grid_cell(other)
        waiting = asyncio.create_task(engine.async_update(other))
        await asyncio.sleep(0)
        release.set()
        left, right = await asyncio.gather(first, waiting)
        assert requests == Counter(PRODUCTS)
        assert left.intensity_now == 36
        assert right.intensity_now == 84
        assert right.precipitation_last_1h == (7 if archived else None)
        assert right.precipitation_next_1h == (7 if archived else None)
        engine._fetcher._async_download = download
        now = stamp + RW.publication_interval + RW.publication_delay
        recovered = await engine.async_update(other)
        assert recovered.precipitation_next_1h == 7
        assert not engine._failed_products
    finally:
        await engine.async_shutdown()


@pytest.mark.parametrize("product", PRODUCTS, ids=["rs", "rv", "rw"])
@pytest.mark.parametrize("revision", ["unchanged", "corrected", "newer"])
async def test_location_uses_one_archive_revision(hass, radar, monkeypatch, product, revision):
    """Replace all cells together, including corrections with an unchanged run time."""
    _, requests, frames, stamp = radar
    other = (0, 1)
    original = stamp - product.publication_interval if revision == "newer" else stamp
    frames[product] = _frame(product, original)
    engine = Engine(hass)
    engine._products = (product,)
    monkeypatch.setattr(engine, "_start_backfill", lambda since: False)
    engine.register_grid_cell(CELL)
    try:
        first = await engine.async_update(CELL)
        assert first._products[product.key].values[0].value == 3
        expected = (3, 7)
        metadata = ProductMetadata(etag='"1"')
        if revision != "unchanged":
            expected = (9, 0)
            if revision == "newer":
                metadata = ProductMetadata(etag='"2"')
            replacement = FetchResult(
                product, True, None, data=_frame(product, stamp, values=expected), metadata=metadata,
            )
            await engine._decoder.async_decode_cells(replacement, (CELL, other))
            await engine._storage.async_store_product(replacement)

        decode = AsyncMock(wraps=engine._decoder.async_decode_cells)
        monkeypatch.setattr(engine._decoder, "async_decode_cells", decode)
        engine.register_grid_cell(other)
        added = await engine.async_update(other)
        existing = await engine.async_update(CELL)
        pair = [state._products[product.key] for state in (existing, added)]
        assert tuple(p.values[0].value for p in pair) == expected, "mixed archive revisions"
        assert all(p.values[0].timestamp == stamp and p.metadata == metadata for p in pair)
        assert engine._latest_product_timestamps[product.key] == stamp
        assert engine._metadata_cache[product.key] == metadata
        assert not engine._failed_products
        assert requests == Counter([product])
        if revision == "newer" and product in (RS, RV):
            # Neither single-frame fixture includes lead zero. Both archives
            # can still contain the newest run, so check each exactly once.
            assert [call.args[0].timestamp for call in decode.await_args_list] == [stamp, original]
        else:
            decode.assert_awaited_once()
        assert all(call.args[1] == (CELL, other) for call in decode.await_args_list)
    finally:
        await engine.async_shutdown()


async def test_location_after_rw_backfill_refreshes_rolling_totals(hass, radar, monkeypatch):
    """A newer historical file has no live validators and changes both locations' totals."""
    from custom_components.dwd_rainradar.models import RemoteProduct

    _, requests, frames, stamp = radar
    stamp = stamp.replace(second=0)
    other = (0, 1)
    hour = RW.interval
    frames[RW] = _frame(RW, stamp - RW.publication_interval)
    engine = Engine(hass)
    engine._products = (RW,)
    monkeypatch.setattr(engine, "_start_backfill", lambda since: False)
    engine.register_grid_cell(CELL)
    try:
        first = await engine.async_update(CELL)
        assert first.precipitation_last_1h == 3 and first.precipitation_last_2h is None
        ends = (stamp - hour, stamp)
        remote = [RemoteProduct(RW, end, "historical") for end in ends]
        engine._fetcher.async_list_remote_products = AsyncMock(return_value=remote)
        engine._fetcher.async_download_remote = AsyncMock(side_effect=[
            FetchResult(RW, True, end, data=_frame(RW, end, values=values))
            for end, values in zip(ends, ((2, 4), (9, 0)), strict=True)
        ])
        await engine._async_backfill(stamp - 2 * hour)
        assert engine._fetcher.async_download_remote.await_count == 2
        engine.register_grid_cell(other)
        added = await engine.async_update(other)
        existing = await engine.async_update(CELL)
        assert (existing.precipitation_last_1h, added.precipitation_last_1h) == (9, 0)
        assert (existing.precipitation_last_2h, added.precipitation_last_2h) == (11, 4)
        assert engine._latest_product_timestamps[RW.key] == stamp
        assert engine._metadata_cache[RW.key] == ProductMetadata()
        assert not engine._failed_products
        assert requests == Counter([RW])
    finally:
        await engine.async_shutdown()


@pytest.mark.parametrize("product", [RS, RV, RW, HYMEC], ids=["rs", "rv", "rw", "hymec"])
async def test_live_cleanup_retries_without_download(hass, radar, monkeypatch, caplog, product):
    """Keep the saved revision at both cells when deleting an older file fails."""
    _, _, _, stamp = radar
    now = 100.0
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.storage.monotonic", lambda: now, raising=False,
    )
    engine = Engine(hass)
    engine._products = (product,)
    monkeypatch.setattr(engine, "_start_backfill", lambda since: False)
    cells = (CELL, (0, 1))
    callbacks = (MagicMock(), MagicMock())
    for cell, callback in zip(cells, callbacks, strict=True):
        if product == HYMEC:
            engine.hymec.subscribe(cell, callback)
        else:
            engine.register_grid_cell(cell)

    old = FetchResult(product, True, None, data=_frame(product, stamp - timedelta(hours=60)))
    new = FetchResult(
        product, True, None, data=_frame(product, stamp, values=(9, 5)),
        metadata=ProductMetadata(etag='"revision"'),
    )
    unchanged = FetchResult(product, False, None)
    fetch = AsyncMock(side_effect=[old, new, unchanged, unchanged, unchanged, unchanged])
    monkeypatch.setattr(engine._fetcher, "async_download", fetch)

    async def refresh():
        if product == HYMEC:
            await engine.hymec._update()
            return engine.hymec._values, engine.hymec.diagnostics(None)
        await engine.async_update(CELL)
        return engine._snapshots[product.key], engine.get_diagnostics(None)

    try:
        await refresh()
        unlink = engine._storage._unlink_cached_file
        blocked = MagicMock(side_effect=PermissionError("private-path"))
        monkeypatch.setattr(engine._storage, "_unlink_cached_file", blocked)
        data, diagnostics = await refresh()
        assert tuple(data[cell].values[0].value for cell in cells) == (9, 5), "cleanup hid new data"
        assert not engine._failed_products
        assert not engine.hymec.diagnostics(None)["update_failed"]
        if product == HYMEC:
            assert engine.hymec._latest is new
            assert all(callback.call_count == 2 for callback in callbacks)
        else:
            assert engine._metadata_cache[product.key] == new.metadata
        assert diagnostics["archive_cleanup"]["pending"] == [product.key]
        assert "private-path" not in repr(diagnostics)
        assert (await engine._storage.async_read_latest_product(product)).data == new.data
        assert len(await engine._storage.async_list_intervals(product)) == 2

        now = 399.0
        await refresh()
        blocked.assert_called_once()
        now = 400.0
        _, diagnostics = await refresh()
        assert blocked.call_count == 2
        assert diagnostics["archive_cleanup"]["errors"][product.key]["errors"] == 2
        assert caplog.text.count("Archive cleanup failed for") == 1
        assert "private-path" not in caplog.text

        monkeypatch.setattr(engine._storage, "_unlink_cached_file", unlink)
        now = 700.0
        _, diagnostics = await refresh()
        assert diagnostics["archive_cleanup"]["pending"] == []
        assert len(await engine._storage.async_list_intervals(product)) == 1
        saved = await engine._storage.async_read_latest_product(product)
        assert saved.data == new.data and saved.metadata == new.metadata
        now = 1100.0
        await refresh()
        assert fetch.await_count == 6
        assert all(call.args[1] == new.metadata for call in fetch.await_args_list[2:])
    finally:
        await engine.async_shutdown()


async def test_hymec_store_failure_keeps_previous_revision(hass, radar, monkeypatch):
    """A failed write must never follow the cleanup-only recovery path."""
    _, _, _, stamp = radar
    engine = Engine(hass)
    service = engine.hymec
    listener = MagicMock()
    service.subscribe(CELL, listener)
    old = FetchResult(HYMEC, True, None, data=_frame(HYMEC, stamp))
    new = FetchResult(HYMEC, True, None, data=_frame(HYMEC, stamp, values=(9, 5)))
    try:
        await service._accept(old)
        monkeypatch.setattr(engine._storage, "async_store_product", AsyncMock(side_effect=OSError()))
        cleanup = AsyncMock()
        monkeypatch.setattr(engine._storage, "async_delete_old_files", cleanup)
        with pytest.raises(OSError):
            await service._accept(new)
        assert service._latest is old
        assert service._values[CELL].values[0].value == 3
        listener.assert_called_once()
        cleanup.assert_not_awaited()
    finally:
        await engine.async_shutdown()


async def test_live_cleanup_propagates_cancellation(hass, radar, monkeypatch):
    """Cancellation must still propagate after the durable write."""
    _, _, frames, _ = radar
    engine = Engine(hass)
    engine.register_grid_cell(CELL)
    result = FetchResult(RW, True, None, data=frames[RW], metadata=ProductMetadata(etag='"ok"'))
    monkeypatch.setattr(engine._history, "prune", AsyncMock(side_effect=asyncio.CancelledError))
    try:
        with pytest.raises(asyncio.CancelledError):
            await engine._async_product_cells(RW, result, (CELL,))
        assert engine._metadata_cache[RW.key] == result.metadata
        assert (await engine._history.read_latest()).metadata == result.metadata
        assert engine.get_diagnostics(None)["archive_cleanup"]["pending"] == []
    finally:
        await engine.async_shutdown()


async def test_mixed_location_product_cells(hass, radar):
    """Use actual HDF5, storage and fetch scheduling across overlapping subscriptions."""
    from custom_components.dwd_rainradar.coordinator import UpdateCoordinator

    _, requests, _, _ = radar
    other = (0, 1)
    engine = Engine(hass)
    engine._start_backfill = MagicMock(return_value=True)
    engine._history.rolling_summaries_cells = AsyncMock(wraps=engine._history.rolling_summaries_cells)
    engine._decoder.async_decode_cells = AsyncMock(wraps=engine._decoder.async_decode_cells)
    locations = []
    for cell, groups in [
        (CELL, ["forecast", "history"]),
        (other, ["event", "rolling"]),
        (other, ["current"]),
    ]:
        entry = MagicMock()
        entry.data = {"grid_cell": cell}
        entry.options = {"sensor_groups": groups}
        locations.append(UpdateCoordinator(hass, entry, engine))
    try:
        first, second, duplicate = locations
        left = await first._async_update_data()
        assert set(left._products) == {"rs", "rw"}
        assert left.precipitation_last_1h == 3 and left.precipitation_next_1h == 3
        assert not left._rolling
        engine._history.rolling_summaries_cells.assert_not_awaited()
        right = await second._async_update_data()
        assert set(right._products) == {"rv", "rw"}
        assert right.precipitation_last_1h == 7
        assert (await duplicate._async_update_data()).intensity_now == 84
        assert requests == Counter([RS, RV, RW])
        assert [(c.args[0].product, c.args[1]) for c in engine._decoder.async_decode_cells.await_args_list] == [
            (RS, (CELL,)), (RV, (other,)), (RW, (CELL, other)),
        ]
        engine._history.rolling_summaries_cells.assert_awaited_once_with(latest_rw={other: right._products["rw"]})
        engine._start_backfill.assert_called_once()
        locations.pop(1).unregister_engine()
        assert (await duplicate._async_update_data())._products.keys() == {"rv"}
        await first._async_update_data()
        engine._start_backfill.assert_called_once()
        engine._history.rolling_summaries_cells.assert_awaited_once()
        assert requests == Counter([RS, RV, RW])
    finally:
        for location in locations:
            location.unregister_engine()
        await engine.async_shutdown()


async def test_product_demand_options_reload(hass, radar):
    """Changing a real config entry must leave the previous product archive intact."""
    _, requests, _, _ = radar
    entry = MockConfigEntry(
        domain=DOMAIN, title="Radar", version=1, minor_version=7,
        data={"grid_cell": CELL}, options={"sensor_groups": ["forecast"]},
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    try:
        await hass.async_block_till_done()
        assert requests == Counter([RS])
        storage = entry.runtime_data.coordinator._engine._storage
        original = await storage.async_read_latest_product(RS)
        hass.config_entries.async_update_entry(entry, options={"sensor_groups": ["history"]})
        await hass.async_block_till_done()
        coordinator = entry.runtime_data.coordinator
        await coordinator.async_refresh()
        assert coordinator.data.precipitation_last_1h == 3
        assert not coordinator.data._rolling
        assert requests == Counter([RS, RW])
        assert coordinator._engine._backfill_anchor is None
        assert (await storage.async_read_latest_product(RS)).data == original.data
    finally:
        assert await hass.config_entries.async_unload(entry.entry_id)


def _startup_entry(hass, groups, title="Radar"):
    entry = MockConfigEntry(
        domain=DOMAIN, title=title, version=1, minor_version=7,
        data={"grid_cell": CELL}, options={"sensor_groups": groups},
    )
    entry.add_to_hass(hass)
    return entry


@pytest.mark.parametrize("case", ["offline", "type", "stale", "missing", "corrupt"])
async def test_setup_retry_and_recovery(hass, radar, case):
    """An empty initial snapshot must not turn into a loaded config entry."""
    failures, _, frames, stamp = radar
    groups = ["forecast"]
    original = frames[RS]
    if case == "offline":
        groups = DEFAULT_SENSOR_GROUPS
        failures.update((*PRODUCTS, HYMEC))
    elif case == "type":
        groups = ["precipitation_type"]
        failures.add(HYMEC)
    elif case == "stale":
        frames[RS] = _frame(RS, stamp - timedelta(minutes=30))
    elif case == "missing":
        frames[RS] = _frame(RS, stamp - timedelta(minutes=5), values=(255, 7))
    else:
        frames[RS] = b"broken"
    entry = _startup_entry(hass, groups)
    try:
        await hass.config_entries.async_setup(entry.entry_id)
        assert entry.state is ConfigEntryState.SETUP_RETRY, "empty setup accepted"
        assert "engine" not in hass.data.get(DOMAIN, {})
        failures.clear()
        frames[RS] = original
        await hass.config_entries.async_reload(entry.entry_id)
        assert entry.state is ConfigEntryState.LOADED
        state = entry.runtime_data.coordinator.data
        if case == "type":
            assert state.precipitation_type == "rain"
        else:
            assert state.precipitation_next_1h == 3
    finally:
        await hass.config_entries.async_unload(entry.entry_id)


async def test_setup_same_cell_other_demand(hass, radar):
    """A working RV entry cannot satisfy a second entry that needs only RS."""
    failures, _, _, _ = radar
    failures.add(RS)
    current = _startup_entry(hass, ["current"])
    assert await hass.config_entries.async_setup(current.entry_id)
    # Register only after the first setup, which can load all existing entries.
    forecast = _startup_entry(hass, ["forecast"], "Forecast")
    try:
        assert forecast.state is ConfigEntryState.NOT_LOADED
        engine = current.runtime_data.coordinator._engine
        await hass.config_entries.async_setup(forecast.entry_id)
        assert forecast.state is ConfigEntryState.SETUP_RETRY, "foreign product accepted"
        assert current.state is ConfigEntryState.LOADED
        assert hass.data[DOMAIN]["engine"] is engine
        assert current.runtime_data.coordinator.data.intensity_now == 36
    finally:
        await hass.config_entries.async_unload(forecast.entry_id)
        await hass.config_entries.async_unload(current.entry_id)


async def test_setup_cached_dry_forecast(hass, radar):
    failures, requests, frames, stamp = radar
    frames[RS] = _frame(RS, stamp, values=(0, 7))
    first = Engine(hass)
    first.register_grid_cell(CELL, frozenset({RS.key}))
    try:
        await first.async_update(CELL)
    finally:
        await first.async_shutdown()
    failures.add(RS)
    entry = _startup_entry(hass, ["forecast"])
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        assert entry.runtime_data.coordinator.data.precipitation_next_1h == 0
        assert requests[RS] >= 1
    finally:
        await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("groups", [[], ["rolling"], ["event"], ["precipitation_type"]])
async def test_setup_selected_groups(hass, radar, groups):
    _, requests, frames, stamp = radar
    frames[RV] = _frame(RV, stamp, values=(0, 7))
    entry = _startup_entry(hass, groups)
    try:
        assert await hass.config_entries.async_setup(entry.entry_id)
        state = entry.runtime_data.coordinator.data
        if not groups:
            assert not requests
        elif groups == ["rolling"]:
            assert state.precipitation_last_1h == 3
        elif groups == ["event"]:
            assert state.precipitation_active is False
        else:
            assert state.precipitation_type == "rain"
            assert requests[HYMEC] == 1
    finally:
        await hass.config_entries.async_unload(entry.entry_id)


@pytest.mark.parametrize("product", PRODUCTS, ids=["rs", "rv", "rw"])
@pytest.mark.parametrize("mode", ["unchanged", "corrected", "offline", "unbound", "corrupt", "transient"])
async def test_first_archive_check(hass, radar, monkeypatch, product, mode):
    """Cold reads serve both cells and never delay a same-time correction."""
    from custom_components.dwd_rainradar import storage

    _, _, frames, stamp = radar
    cells = (CELL, (0, 1))
    old = ProductMetadata(etag='"first"')
    new = ProductMetadata(etag='"second"')
    seed = Engine(hass)
    try:
        archived = FetchResult(product, True, None, data=frames[product], metadata=old)
        await seed._decoder.async_decode_cells(archived, cells)
        if mode == "corrupt":
            # A matching SHA-256 alone is insufficient to justify a validator.
            archived.data = b"invalid archive"
        await seed._storage.async_store_product(archived, update_metadata=mode != "unbound")
    finally:
        await seed.async_shutdown()

    engine = Engine(hass)
    for cell in cells:
        engine.register_grid_cell(cell, frozenset({product.key}))
    read = engine._storage._read_bounded
    digest = storage.sha256
    reads = []
    hashes = []
    calls = []

    def observe_read(path, limit):
        if path.name != "metadata.json":
            reads.append(path.name)
            if mode == "transient" and len(reads) == 1:
                raise OSError("temporary read failure")
        return read(path, limit)

    def observe_hash(data):
        hashes.append(len(data))
        return digest(data)

    async def remote(product, url, metadata):
        calls.append(metadata)
        if mode == "offline":
            raise TimeoutError
        if mode == "unchanged":
            return FetchResult(product, False, None, metadata=metadata)
        if mode == "transient":
            return FetchResult(product, True, None, data=_frame(product, stamp - timedelta(minutes=5)))
        return FetchResult(product, True, None, data=_frame(product, stamp, values=(9, 0)), metadata=new)

    monkeypatch.setattr(engine._storage, "_read_bounded", observe_read)
    monkeypatch.setattr(storage, "sha256", observe_hash)
    monkeypatch.setattr(engine._fetcher, "_async_download", remote)
    try:
        first = await engine.async_update(CELL)
        assert calls == [ProductMetadata() if mode in ("unbound", "corrupt", "transient") else old]
        corrected = mode in ("corrected", "unbound", "corrupt")
        assert first._products[product.key].values[0].value == (9 if corrected else 3)
        snapshot = engine._snapshots[product.key]
        assert tuple(snapshot[c].values[0].value for c in cells) == ((9, 0) if corrected else (3, 7))
        assert all(snapshot[c].values[0].timestamp == stamp for c in cells)
        expected_metadata = ProductMetadata() if mode == "transient" and product == RW else old
        assert engine._metadata_cache[product.key] == (new if corrected else expected_metadata)
        assert (product.key in engine._failed_products) == (mode in ("offline", "transient"))
        if mode in ("unchanged", "offline", "corrected", "unbound"):
            assert len(reads) == 1, "archive payload read twice"
            assert len(hashes) == int(mode != "unbound") + int(corrected)
    finally:
        await engine.async_shutdown()
