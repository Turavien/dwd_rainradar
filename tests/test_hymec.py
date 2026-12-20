"""Exercise the optional analysis from its ODIM pixel to the HA sensor."""

import asyncio
import json
from datetime import UTC, datetime, timedelta
from io import BytesIO
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import h5py
import numpy as np
import pytest
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.helpers.icon import async_get_icons

from custom_components.dwd_rainradar.coordinator import UpdateCoordinator
from custom_components.dwd_rainradar.decoder import Decoder
from custom_components.dwd_rainradar.fetcher import Fetcher
from custom_components.dwd_rainradar.hymec import Hymec
from custom_components.dwd_rainradar.models import DecodedProduct, FetchResult, ParsedValue, ProductMetadata
from custom_components.dwd_rainradar.products import HYMEC, NO_TYPE_DETECTED, PRECIPITATION_TYPES, RV
from custom_components.dwd_rainradar.sensor import DwdRainRadarSensor, TYPE_SENSORS
from custom_components.dwd_rainradar.state import State
from custom_components.dwd_rainradar.storage import Storage

NOW = datetime(2026, 11, 22, 12, 0, tzinfo=UTC)
CODES = [*range(11), 254, 255, 42]
CELLS = tuple((0, n) for n in range(len(CODES)))


def analysis(codes=CODES, timestamp=NOW, quantity="CLASS", shape=(1200, 1100), *, dtype="uint8"):
    """Construct a real ODIM byte stream with the published categorical encoding."""
    buffer = BytesIO()
    with h5py.File(buffer, "w") as file:
        date, time = np.bytes_(timestamp.strftime("%Y%m%d")), np.bytes_(timestamp.strftime("%H%M%S"))
        file.create_group("what").attrs.update(date=date, time=time)
        file["what"].attrs["object"] = np.bytes_("COMP")
        file.create_group("where").attrs.update(
            ysize=1200, xsize=1100, yscale=1000, xscale=1000, projdef=np.bytes_(
                "+proj=stere +lat_0=90 +lat_ts=60 +lon_0=10 +a=6378137 +b=6356752.31424518 "
                "+x_0=543196.835217764 +y_0=3622588.861931002 +units=m"
            ),
            LL_lat=45.69642538, LL_lon=3.566994635,
        )
        group = file.create_group("dataset1")
        group.create_group("what").attrs.update(prodname=np.bytes_("HymecNG_top_view"), startdate=date, starttime=time, enddate=date, endtime=time)
        data = group.create_group("data1")
        raster = data.create_dataset("data", shape, chunks=(1, 32), dtype=dtype)
        raster[0, :len(codes)] = codes
        data.create_group("what").attrs.update(quantity=np.bytes_(quantity), nodata=255, undetect=254, gain=1, offset=0)
    return FetchResult(HYMEC, True, None, data=buffer.getvalue(), metadata=ProductMetadata(etag=str(codes)))


def test_enum_sensor_and_translation_contract():
    decoded = Decoder(MagicMock()).decode_cells(analysis(), CELLS)
    entity = DwdRainRadarSensor(MagicMock(), TYPE_SENSORS[0])
    assert entity.device_class is SensorDeviceClass.ENUM
    assert entity.options == [*PRECIPITATION_TYPES.values(), NO_TYPE_DETECTED]
    assert entity.native_unit_of_measurement is None
    assert entity.state_class is None
    state = State({}, {}, NOW)
    assert state.precipitation_type is None
    for cell, expected in zip(CELLS, (*PRECIPITATION_TYPES.values(), None, None), strict=True):
        entity.coordinator.data = state.with_product(decoded[cell])
        assert entity.native_value == expected
        assert entity.available
        entity.coordinator.data = entity.coordinator.data.with_reference_time(NOW + timedelta(minutes=14))
        assert not entity.available
    folder = Path(__file__).resolve().parents[1] / "custom_components/dwd_rainradar"
    for language in ("de", "en"):
        translations = json.loads((folder / "translations" / f"{language}.json").read_text())
        assert set(translations["entity"]["sensor"]["precipitation_type"]["state"]) == set(entity.options)
    with pytest.raises(ValueError, match="CLASS"):
        Decoder(MagicMock()).decode_cells(analysis(quantity="RATE"), CELLS)


    with pytest.raises(ValueError, match="grid"):
        Decoder(MagicMock()).decode_cells(analysis(shape=(10, 32)), CELLS)


async def test_background_analysis_lifecycle(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    fetcher = AsyncMock()
    decoder = Decoder(hass)
    storage = Storage(hass)
    service = Hymec(hass, fetcher, decoder, storage)
    a, b = MagicMock(), MagicMock()
    service.subscribe(CELLS[0], a)
    duplicate = MagicMock()
    service.subscribe(CELLS[0], duplicate)
    service.subscribe(CELLS[1], b)
    fetcher.async_download.return_value = analysis()
    assert service.current(CELLS[0]) is None
    task = service._task
    assert service.current(CELLS[1]) is None
    assert service._task is task
    await task
    fetcher.async_download.assert_awaited_once()
    duplicate.assert_called_once()
    service.unsubscribe(duplicate)
    a.assert_called_once()
    b.assert_called_once()
    assert service.current(CELLS[1]).values[0].value == 1
    assert service.diagnostics(None)["last_product_timestamp"] == NOW.isoformat()

    # A third station shares the latest compressed frame after an HTTP 304.
    c = MagicMock()
    service.subscribe(CELLS[2], c)
    fetcher.async_download.return_value = FetchResult(HYMEC, False, None)
    # HA can finish decoding the cached frame during eager task startup.
    service.current(CELLS[2])
    await service._task
    assert service.current(CELLS[2]).values[0].value == 2
    assert a.call_count == 1

    # A delayed frame cannot replace a newer local observation.
    fetcher.async_download.return_value = analysis(timestamp=NOW - timedelta(minutes=5))
    await service._update()
    assert service.current(CELLS[0]).values[0].timestamp == NOW
    assert service.diagnostics(None)["update_errors"]["errors"] == 1

    fetcher.async_download.side_effect = TimeoutError()
    await service._update()
    await service._update()
    assert service.diagnostics(None)["update_failed"]
    assert service.diagnostics(None)["update_errors"]["errors"] == 3
    assert service.diagnostics(None)["update_errors"]["last_error_type"] == "TimeoutError"
    assert service.current(CELLS[0]).values[0].value == 0

    # A revision with the same timestamp must replace values. Prune at the next timestamp.
    fetcher.async_download.side_effect = None
    fetcher.async_download.return_value = FetchResult(HYMEC, False, None, remote_checked=False)
    await service._update()
    assert service.diagnostics(None)["update_failed"]
    fetcher.async_download.return_value = analysis([10, 10, 10])
    await service._update()
    assert service.current(CELLS[0]).values[0].value == 10
    fetcher.async_download.return_value = analysis([7, 7, 7], NOW + timedelta(minutes=5))
    await service._update()
    assert len(list((tmp_path / ".cache/dwd_rainradar/hymecng").glob("*.hdf5"))) == 1
    for callback in (a, b, c):
        service.unsubscribe(callback)
    await service.shutdown()

    # On restart the local frame remains usable during a network outage.
    restarted = Hymec(hass, fetcher, decoder, storage)
    restarted.subscribe(CELLS[0], a)
    fetcher.async_download.side_effect = TimeoutError()
    await restarted._update()
    assert restarted.current(CELLS[0]).values[0].value == 7
    await restarted.shutdown()


async def test_slow_hymec_does_not_block_radar_and_unload_cancels(hass, tmp_path):
    hass.config.config_dir = str(tmp_path)
    engine = MagicMock()
    fetcher = AsyncMock()
    waiting = asyncio.Event()

    async def slow(*args):
        waiting.set()
        await asyncio.Event().wait()

    fetcher.async_download.side_effect = slow
    engine.hymec = Hymec(hass, fetcher, Decoder(hass), Storage(hass))
    entry = MagicMock()
    entry.data = {"grid_cell": CELLS[0]}
    entry.options = {"sensor_groups": ["precipitation_type"]}
    coordinator = UpdateCoordinator(hass, entry, engine)
    state = State({}, {}, NOW)
    engine.async_update = AsyncMock(return_value=state)
    assert await coordinator._async_update_data() is state
    await asyncio.wait_for(waiting.wait(), timeout=5)
    assert coordinator.get_diagnostics() is engine.get_diagnostics.return_value
    coordinator.unregister_engine()
    await engine.hymec.shutdown()
    assert engine.hymec._task.cancelled()


@pytest.mark.parametrize(("code", "expected", "icon"), [(3, "rain", "mdi:weather-rainy"), (7, "snow", "mdi:weather-snowy")])
async def test_registered_sensor_opt_in_and_reload(hass, tmp_path, code, expected, icon):
    """Start with the group disabled, enable the enum, and remove just that entity again."""
    from unittest.mock import patch

    from homeassistant.helpers import device_registry as dr, entity_registry as er
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.dwd_rainradar.const import CONF_SENSOR_GROUPS, DEFAULT_SENSOR_GROUPS, DOMAIN
    from custom_components.dwd_rainradar.engine import Engine

    hass.config.config_dir = str(tmp_path)
    cell = CELLS[code]
    original_groups = [g for g in DEFAULT_SENSOR_GROUPS if g != "precipitation_type"]
    entry = MockConfigEntry(domain=DOMAIN, title="Radar", version=1, minor_version=7,
                            data={"grid_cell": cell}, options={CONF_SENSOR_GROUPS: original_groups})
    entry.add_to_hass(hass)
    now = datetime.now(UTC)
    # The initial selection excludes HymecNG and needs a usable radar source.
    dry = ParsedValue(now, now, now + RV.interval, 0.0)
    state = State({RV.key: DecodedProduct(RV, ProductMetadata(), (dry,))}, {}, now)
    registry = er.async_get(hass)
    with (
        patch.object(Engine, "async_update", new_callable=AsyncMock, return_value=state),
        patch("custom_components.dwd_rainradar.fetcher.Fetcher.async_download",
              new_callable=AsyncMock, return_value=analysis(timestamp=now)) as download,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        old = {e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
        assert len(old) == 19
        (device,) = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        assert device.identifiers == {(DOMAIN, entry.entry_id)}
        assert device.entry_type is dr.DeviceEntryType.SERVICE
        assert device.name == entry.title
        download.assert_not_awaited()

        hass.config_entries.async_update_entry(entry, options={
            CONF_SENSOR_GROUPS: DEFAULT_SENSOR_GROUPS,
        })
        await hass.async_block_till_done()
        coordinator = entry.runtime_data.coordinator
        await coordinator._engine.hymec._task
        await coordinator.async_refresh()
        current = {e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
        entity_id, = current - old
        assert current == old | {entity_id}
        assert {registry.async_get(eid).device_id for eid in current} == {device.id}
        assert hass.states.get(entity_id).state == expected
        entry_icons = (await async_get_icons(hass, "entity", {DOMAIN}))[DOMAIN]
        key = registry.async_get(entity_id).translation_key
        assert entry_icons["sensor"][key]["state"][expected] == icon
        assert entry_icons["sensor"][key]["state"] == {
            "no_precipitation": "mdi:water-off", "no_precipitation_type": "mdi:water-off",
            "no_precipitation_detected": "mdi:radar",
            "unclassified": "mdi:help-circle-outline", "drizzle": "mdi:weather-partly-rainy",
            "rain": "mdi:weather-rainy", "freezing_drizzle": "mdi:snowflake-alert",
            "freezing_rain": "mdi:snowflake-alert", "rain_and_snow": "mdi:weather-snowy-rainy",
            "snow": "mdi:weather-snowy", "graupel": "mdi:weather-hail",
            "small_hail": "mdi:weather-hail", "large_hail": "mdi:weather-hail",
        }
        assert entry_icons["sensor"][key]["default"] == "mdi:weather-cloudy"
        outlook, = (registry.async_get(e) for e in old if registry.async_get(e).translation_key == "precipitation_outlook")
        assert entry_icons["sensor"][outlook.translation_key] == {
            "default": "mdi:help-circle-outline",
            "state": {"active": "mdi:weather-rainy", "expected": "mdi:clock-outline", "none_expected": "mdi:water-off"},
        }
        assert hass.states.get(entity_id).attributes["options"] == [*PRECIPITATION_TYPES.values(), NO_TYPE_DETECTED]
        assert coordinator.get_diagnostics()["hymecng"]["fresh"]
        hass.config_entries.async_update_entry(entry, options={CONF_SENSOR_GROUPS: original_groups})
        await hass.async_block_till_done()
        assert old == {e.entity_id for e in er.async_entries_for_config_entry(registry, entry.entry_id)}
        assert await hass.config_entries.async_unload(entry.entry_id)


async def test_location_joining_during_executor_decode(hass, tmp_path):
    """A location added during first refresh receives the same revision immediately."""
    hass.config.config_dir = str(tmp_path)
    fetcher = AsyncMock()
    fetcher.async_download.return_value = analysis()
    decoder = Decoder(hass)
    started, resume = asyncio.Event(), asyncio.Event()
    decode = decoder.async_decode_cells

    async def delayed(result, cells):
        started.set()
        await resume.wait()
        return await decode(result, cells)

    decoder.async_decode_cells = AsyncMock(side_effect=delayed)
    service = Hymec(hass, fetcher, decoder, Storage(hass))
    a, b = MagicMock(), MagicMock()
    service.subscribe(CELLS[0], a)
    service.current(CELLS[0])
    await asyncio.wait_for(started.wait(), 5)
    service.subscribe(CELLS[1], b)
    assert service.current(CELLS[1]) is None
    resume.set()
    await service._task
    assert service.current(CELLS[1]).values[0].value == 1
    assert decoder.async_decode_cells.await_count == 2
    fetcher.async_download.assert_awaited_once()
    a.assert_called_once()
    b.assert_called_once()
    await service.shutdown()


@pytest.mark.parametrize("delay", [0, 5], ids=["corrected", "newer"])
async def test_hymec_recovers_unreadable_cell(hass, tmp_path, delay):
    """A bad second pixel must not block a full refresh for both listeners."""
    hass.config.config_dir = str(tmp_path)
    fetcher = Fetcher(MagicMock())
    storage = Storage(hass)
    service = Hymec(hass, fetcher, Decoder(hass), storage)
    a, b = MagicMock(), MagicMock()
    service.subscribe(CELLS[0], a)
    stamp = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=5)
    old = analysis([3, float("nan")], stamp, dtype="f4")
    old.metadata = ProductMetadata(etag='"old"')
    fresh = analysis([7, 0], stamp + timedelta(minutes=delay))
    fresh.metadata = ProductMetadata(etag='"fresh"')
    fetcher._async_download = AsyncMock(return_value=fresh)
    try:
        await service._accept(old)
        service.subscribe(CELLS[1], b)
        await service._update()
        assert fetcher._async_download.await_count == 1, "unreadable cell blocked download"
        assert fetcher._async_download.await_args.kwargs["metadata"] is None
        assert service._latest is fresh
        assert service.current(CELLS[0]).values[0].value == 7
        assert service.current(CELLS[1]).values[0].value == 0
        assert a.call_count == 2
        b.assert_called_once()
        saved = await storage.async_read_latest_product(HYMEC)
        assert saved.data == fresh.data and saved.metadata == fresh.metadata
        assert not service.diagnostics(None)["update_failed"]
    finally:
        await service.shutdown()


@pytest.mark.parametrize("failure", ["timeout", "damaged", "older"])
async def test_hymec_repair_preserves_valid_cells(hass, tmp_path, failure):
    """One failed repair retains usable data and respects the retry delay."""
    hass.config.config_dir = str(tmp_path)
    fetcher = AsyncMock()
    storage = Storage(hass)
    service = Hymec(hass, fetcher, Decoder(hass), storage)
    a, b = MagicMock(), MagicMock()
    service.subscribe(CELLS[0], a)
    old = analysis([3, float("nan")], dtype="f4")
    failed = {
        "timeout": TimeoutError(),
        "damaged": analysis([7, float("nan")], dtype="f4"),
        "older": analysis([7, 7], NOW - timedelta(minutes=5)),
    }[failure]
    fresh = analysis([7, 3], NOW + timedelta(minutes=5))
    fetcher.async_download.side_effect = [failed, fresh]
    try:
        await service._accept(old)
        service.subscribe(CELLS[1], b)
        service.current(CELLS[1])
        task = service._task
        await task
        fetcher.async_download.assert_awaited_once_with(HYMEC, force=True)
        assert service.diagnostics(None)["update_failed"]
        assert service.current(CELLS[0]).values[0].value == 3
        assert service.current(CELLS[1]) is None
        assert service._task is task
        assert service._latest is old
        assert (await storage.async_read_latest_product(HYMEC)).data == old.data
        a.assert_called_once()
        b.assert_not_called()

        service._next_check = 0
        service.current(CELLS[1])
        await service._task
        assert fetcher.async_download.await_count == 2
        assert service._latest is fresh
        assert service.current(CELLS[1]).values[0].value == 3
        assert not service.diagnostics(None)["update_failed"]
        assert service.diagnostics(None)["update_errors"]["errors"] == 1
        b.assert_called_once()
    finally:
        await service.shutdown()


async def test_start_analysis_waiter_cancellation(hass):
    """Cancelling one entry must not interrupt a shared analysis."""
    service = Hymec(hass, AsyncMock(), Decoder(hass), Storage(hass))
    assert await service.async_wait_current(CELLS[0]) is None
    gate = asyncio.Event()
    service._task = asyncio.create_task(gate.wait())
    waiter = asyncio.create_task(service.async_wait_current(CELLS[0]))
    try:
        await asyncio.sleep(0)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        assert not service._task.done()
    finally:
        await service.shutdown()


@pytest.mark.parametrize("cached", [False, True])
async def test_start_analysis_callback(hass, cached):
    """Queue just one background refresh, even during the first refresh."""
    now = datetime.now(UTC)
    cell = CELLS[3]
    entry = MagicMock()
    entry.data = {"grid_cell": cell}
    entry.options = {"sensor_groups": ["precipitation_type"]}
    engine = MagicMock()
    product = Decoder(hass).decode_cells(analysis(timestamp=now), (cell,))[cell]
    engine.hymec.async_wait_current = AsyncMock(return_value=product)
    coordinator = UpdateCoordinator(hass, entry, engine)
    coordinator.async_request_refresh = AsyncMock()

    async def initial():
        state = State({}, {}, now)
        coordinator.data = state.with_product(product) if cached else state
        coordinator._handle_background_update()
        coordinator._handle_background_update()
        entry.async_create_task.assert_not_called()

    coordinator.async_config_entry_first_refresh = AsyncMock(side_effect=initial)
    await coordinator.async_initial_refresh()
    entry.async_create_task.assert_called_once()
    await entry.async_create_task.call_args.args[1]
    coordinator.async_request_refresh.assert_awaited_once()
    assert coordinator.data.precipitation_type == "rain"
    assert engine.hymec.async_wait_current.await_count == int(not cached)
    coordinator.unregister_engine()


def test_start_missing_pixel():
    """Fresh file timestamps alone say nothing about the selected pixel."""
    from custom_components.dwd_rainradar.products import RW

    products = {}
    for product in (RW, RV):
        missing = ParsedValue(NOW, NOW, NOW + product.interval, None)
        products[product.key] = DecodedProduct(product, ProductMetadata(), (missing,))
    state = State(products, {}, NOW)
    assert not state.has_initial_radar(frozenset({"history", "current", "event"}))


@pytest.mark.parametrize("after_timeout", [False, True])
async def test_hymec_delayed_run_diagnostics(hass, tmp_path, after_timeout):
    """Reject a delayed download until a valid same-time correction arrives."""
    hass.config.config_dir = str(tmp_path)
    fetcher = AsyncMock()
    storage = Storage(hass)
    service = Hymec(hass, fetcher, Decoder(hass), storage)
    callbacks = [MagicMock(), MagicMock()]
    for cell, callback in zip(CELLS[:2], callbacks, strict=True):
        service.subscribe(cell, callback)
    accepted = analysis([3, 7])
    delayed = analysis([1, 1], NOW - timedelta(minutes=5))
    correction = analysis([7, 3])
    await service._accept(accepted)
    if after_timeout:
        fetcher.async_download.side_effect = TimeoutError()
        await service._update()
        assert service.diagnostics(None)["update_failed"]
    fetcher.async_download.side_effect = [delayed, correction]
    await service._update()
    assert service._latest is accepted
    assert (await storage.async_read_latest_product(HYMEC)).data == accepted.data
    for callback in callbacks:
        callback.assert_called_once()
    diagnostics = service.diagnostics(None)
    assert diagnostics["update_failed"], "delayed HymecNG reported as success"
    assert diagnostics["update_errors"]["errors"] == 1 + int(after_timeout)
    assert diagnostics["update_errors"]["last_error_type"] == "ValueError"

    await service._update()
    assert not service.diagnostics(None)["update_failed"]
    assert service._latest is correction
    assert (await storage.async_read_latest_product(HYMEC)).data == correction.data
    assert [service.current(cell).values[0].value for cell in CELLS[:2]] == [7, 3]
    for callback in callbacks:
        assert callback.call_count == 2
    await service.shutdown()


async def test_hymec_late_cell_after_304(hass, tmp_path):
    """Retry a damaged cell added while a conditional download is pending."""
    hass.config.config_dir = str(tmp_path)
    fetcher = AsyncMock()
    storage = Storage(hass)
    service = Hymec(hass, fetcher, Decoder(hass), storage)
    first, second = MagicMock(), MagicMock()
    service.subscribe(CELLS[0], first)
    cached = analysis([3, float("nan")], dtype="f4")
    cached.metadata = ProductMetadata(etag='"cached"')
    await service._accept(cached)

    async def unchanged(product, metadata, timestamp):
        service.subscribe(CELLS[1], second)
        return FetchResult(product, False, None, metadata=metadata)

    fetcher.async_download.side_effect = unchanged
    await service._update()
    fetcher.async_download.assert_awaited_once_with(HYMEC, cached.metadata, NOW)
    assert service.diagnostics(None)["update_failed"]
    assert service.diagnostics(None)["update_errors"]["errors"] == 1
    assert service.current(CELLS[0]).values[0].value == 3
    assert service.current(CELLS[1]) is None
    assert (await storage.async_read_latest_product(HYMEC)).data == cached.data
    first.assert_called_once()
    second.assert_not_called()

    fetcher.async_download.side_effect = None
    fetcher.async_download.return_value = analysis([7, 3], NOW + timedelta(minutes=5))
    await service._update()
    fetcher.async_download.assert_awaited_with(HYMEC, force=True)
    assert fetcher.async_download.await_count == 2
    assert not service.diagnostics(None)["update_failed"]
    assert [service.current(cell).values[0].value for cell in CELLS[:2]] == [7, 3]
    assert first.call_count == 2
    second.assert_called_once()
    await service.shutdown()
