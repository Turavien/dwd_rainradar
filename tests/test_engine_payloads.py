"""Exercise the complete lifetime of one downloaded radar publication."""

import asyncio
from datetime import UTC, datetime, timedelta
import gzip
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from weakref import ref

from aiohttp import ClientError
import pytest

from custom_components.dwd_rainradar.engine import Engine
from custom_components.dwd_rainradar.models import DecodedProduct, FetchResult, ParsedValue, ProductMetadata
from custom_components.dwd_rainradar.products import RS, RV, RW
from custom_components.dwd_rainradar.state import State

CELL = (200, 180)
FIXTURES = Path(__file__).parent / "fixtures" / "dwd"


class TrackedResult(FetchResult):
    """Allow weak references without changing the production data model."""


@pytest.fixture
def engine(tmp_path, monkeypatch):
    async def execute(function, *args):
        return function(*args)

    hass = SimpleNamespace(config=SimpleNamespace(config_dir=str(tmp_path)), async_add_executor_job=execute)
    monkeypatch.setattr("custom_components.dwd_rainradar.engine.async_get_clientsession", lambda hass: MagicMock())
    instance = Engine(hass)
    instance._products = (RS, RV)
    instance.register_grid_cell(CELL)
    return instance


@pytest.mark.parametrize("count", [1, 13])
async def test_publication_is_persisted_and_released_before_next_download(engine, count):
    """Use real TAR/HDF5 fixtures and storage, not mocks retaining payloads."""
    cells = tuple((CELL[0], CELL[1] + n) for n in range(count))
    for cell in cells[1:]:
        engine.register_grid_cell(cell)
    previous = None
    fetched = []

    async def download(product, metadata, timestamp):
        nonlocal previous
        if previous is not None:
            assert previous() is None
            assert await engine._storage.async_list_intervals(fetched[-1])
        fetched.append(product)
        result = TrackedResult(
            product, True, None, data=gzip.decompress((FIXTURES / f"{product.key}.tar.gz").read_bytes()),
            metadata=ProductMetadata(etag='"test"'),
        )
        previous = ref(result)
        return result

    engine._fetcher.async_download = download
    state = await engine.async_update(CELL)
    assert fetched == [RS, RV]
    assert previous is not None and previous() is None
    assert set(state._products) == {RS.key, RV.key}
    for product in (RS, RV):
        assert set(engine._snapshots[product.key]) == set(cells)
        assert (await engine._storage.async_read_metadata(product.key)).etag == '"test"'


@pytest.mark.parametrize("error", [ClientError("offline"), OSError("read failure"), ValueError("bad response")])
async def test_fetch_failure_keeps_snapshot_and_allows_next_product(engine, error):
    stamp = datetime.now(UTC)
    old = DecodedProduct(RS, ProductMetadata(), (ParsedValue(stamp, stamp, stamp, 1.0),))
    engine._snapshots[RS.key] = {CELL: old}
    engine._latest_product_timestamps[RS.key] = stamp

    async def download(product, metadata, timestamp):
        if product == RS:
            raise error
        return FetchResult(RV, True, None, data=gzip.decompress((FIXTURES / "rv.tar.gz").read_bytes()))

    engine._fetcher.async_download = download
    state = await engine.async_update(CELL)
    assert state._products[RS.key] is old
    assert RV.key in state._products
    assert engine._failed_products == {RS.key}


async def test_deferred_check_is_rebuilt_after_later_revision(engine):
    """An unchanged RS is deferred until the later RV revision is consumed."""
    stamp = datetime.now(UTC)
    old = {p.key: DecodedProduct(p, ProductMetadata(), (ParsedValue(stamp, stamp, stamp, 1.0),)) for p in (RS, RV)}
    new = DecodedProduct(RV, ProductMetadata(), (ParsedValue(stamp, stamp, stamp, 2.0),))
    engine._state_cache[CELL] = State(old, {})
    previous = None
    order = []

    async def fetch(product):
        nonlocal previous
        order.append(("fetch", product.key))
        if product == RS:
            return FetchResult(RS, False, None)
        result = TrackedResult(RV, True, None, data=b"revision")
        previous = ref(result)
        return result

    async def refresh(product, result):
        order.append(("refresh", product.key))
        if product == RS:
            assert previous is not None and previous() is None
            return {CELL: old[RS.key]}
        return {CELL: new}

    engine._async_fetch_latest_product = fetch
    engine._async_refresh_product = refresh
    state = await engine.async_update(CELL)
    assert order == [("fetch", "rs"), ("fetch", "rv"), ("refresh", "rv"), ("refresh", "rs")]
    assert state._products == {RS.key: old[RS.key], RV.key: new}


@pytest.mark.parametrize("key", [RS.key, "rw_history"])
async def test_failed_product_retry_requires_remote_check(engine, key):
    engine._products = (RS, RW)
    engine._failed_products.add(key)
    cached = State({}, {})
    engine._state_cache[CELL] = cached
    checked = False

    async def fetch(product):
        return FetchResult(product, False, None, remote_checked=checked)

    engine._async_fetch_latest_product = fetch
    engine._async_refresh_product = AsyncMock(return_value={})
    state = await engine.async_update(CELL)
    assert state._products is cached._products
    engine._async_refresh_product.assert_not_awaited()
    checked = True
    state = await engine.async_update(CELL)
    assert state._products is not cached._products
    assert engine._async_refresh_product.await_count == 2


async def test_cancelled_processing_does_not_start_next_download(engine):
    entered = asyncio.Event()
    fetched = []

    async def fetch(product):
        fetched.append(product)
        return FetchResult(product, True, None, data=b"publication")

    async def refresh(product, result):
        entered.set()
        await asyncio.Event().wait()

    engine._async_fetch_latest_product = fetch
    engine._async_refresh_product = refresh
    task = asyncio.create_task(engine.async_update(CELL))
    await entered.wait()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert fetched == [RS]
    assert not engine._update_lock.locked()


@pytest.mark.parametrize("count", [1, 3, 14])
@pytest.mark.parametrize("seconds", [16, 30])
async def test_slow_outage_shares_one_pass(engine, monkeypatch, count, seconds):
    """Queued locations share timeouts, while the next independent poll can recover."""
    engine._products = (RS, RV, RW)
    cells = tuple((CELL[0], CELL[1] + n) for n in range(count))
    for cell in cells[1:]:
        engine.register_grid_cell(cell)

    now = datetime(2026, 12, 1, tzinfo=UTC)
    clock = MagicMock()
    clock.now.side_effect = lambda tz: now
    monkeypatch.setattr("custom_components.dwd_rainradar.fetcher.datetime", clock)
    requests = []
    entered = asyncio.Event()
    release = asyncio.Event()

    async def timeout(product, url, metadata):
        nonlocal now
        requests.append(product)
        entered.set()
        await release.wait()
        now += timedelta(seconds=seconds)
        raise TimeoutError

    engine._fetcher._async_download = timeout
    first = asyncio.create_task(engine.async_update(CELL))
    await asyncio.wait_for(entered.wait(), 10)
    waiting = [asyncio.create_task(engine.async_update(cell)) for cell in cells[1:]]
    await asyncio.sleep(0)
    release.set()
    states = await asyncio.gather(first, *waiting)
    assert requests == [RS, RV, RW], "duplicate checks during one outage"
    assert all(not state._products for state in states)
    assert engine._failed_products == {"rs", "rv", "rw"}

    # A new caller must not be suppressed by previous waiters.
    now += timedelta(seconds=30)
    await engine.async_update(CELL)
    assert requests == [RS, RV, RW] * 2


async def test_cancelled_check_does_not_suppress_waiter(engine):
    """An interrupted pass must not count as a completed check."""
    entered = asyncio.Event()
    requests = []

    async def fetch(product):
        requests.append(product)
        if len(requests) == 1:
            entered.set()
            await asyncio.Event().wait()
        return None

    engine._async_fetch_latest_product = fetch
    first = asyncio.create_task(engine.async_update(CELL))
    await asyncio.wait_for(entered.wait(), 10)
    waiting = asyncio.create_task(engine.async_update(CELL))
    await asyncio.sleep(0)
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    await waiting
    assert requests == [RS, RS, RV]


@pytest.mark.parametrize("product", [RS, RV, RW], ids=["rs", "rv", "rw"])
async def test_late_location_retries_archive(engine, product):
    """A shared pass with one transient read error must not freeze a partial state."""
    other = RS if product == RV else RV
    engine._products = (product, other)
    engine.unregister_grid_cell(CELL)
    demand = frozenset({product.key, other.key})
    engine.register_grid_cell(CELL, demand)
    late = (CELL[0], CELL[1] + 1)
    entered, resume = asyncio.Event(), asyncio.Event()
    calls = []
    attempts = []
    store = engine._storage.async_store_product
    read = engine._async_cached_cells

    async def download(item, metadata, timestamp):
        calls.append(item)
        if timestamp is not None:
            return FetchResult(item, False, None)
        suffix = "h5" if item == RW else "tar"
        payload = gzip.decompress((FIXTURES / f"{item.key}.{suffix}.gz").read_bytes())
        return FetchResult(item, True, None, data=payload, metadata=ProductMetadata(etag='"ok"'))

    async def publish(result, **kwargs):
        if result.product == product:
            entered.set()
            await resume.wait()
        return await store(result, **kwargs)

    async def read_once(item, cells):
        if item == product and late in cells:
            attempts.append(item)
            if len(attempts) == 1:
                raise OSError("transient read")
        return await read(item, cells)

    engine._fetcher.async_download = download
    engine._storage.async_store_product = publish
    engine._async_cached_cells = read_once
    first = asyncio.create_task(engine.async_update(CELL))
    await asyncio.wait_for(entered.wait(), 10)
    engine.register_grid_cell(late, demand)
    waiting = asyncio.create_task(engine.async_update(late))
    await asyncio.sleep(0)
    resume.set()
    original, partial = await asyncio.gather(first, waiting)
    assert set(original._products) == set(demand)
    assert set(partial._products) == {other.key}
    assert calls == [product, other]
    recovered = await engine.async_update(late)
    assert set(recovered._products) == set(demand), "partial state cached after shared read failure"
    assert attempts == [product, product]
    assert calls == [product, other] * 2
    assert (await engine.async_update(late))._products is recovered._products
    assert len(attempts) == 2
