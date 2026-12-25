"""Test DWD Rain Radar config-entry diagnostics."""

from datetime import UTC, datetime, timedelta
import errno
import json
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from aiohttp import ClientResponseError
import pytest

from homeassistant.core import HomeAssistant

from custom_components.dwd_rainradar import MyData, async_migrate_entry
from custom_components.dwd_rainradar.backfill import Backfill
from custom_components.dwd_rainradar.engine import Engine
from custom_components.dwd_rainradar.models import ProductMetadata
from custom_components.dwd_rainradar.products import RS, RW
from custom_components.dwd_rainradar.storage import Storage
from custom_components.dwd_rainradar.const import (
    CONF_SENSOR_GROUPS,
    SENSOR_GROUP_CURRENT,
    SENSOR_GROUP_EVENT,
)
from custom_components.dwd_rainradar.diagnostics import (
    async_get_config_entry_diagnostics,
)


async def test_config_entry_diagnostics_exclude_location(
    hass: HomeAssistant,
) -> None:
    """Test diagnostics expose useful status without location data."""

    coordinator = MagicMock()

    coordinator.last_update_success = True
    coordinator.last_exception = RuntimeError(
        "test failure"
    )
    coordinator.update_interval = timedelta(
        seconds=30,
    )
    coordinator.get_diagnostics.return_value = {
        "products": {
            "rw": {
                "fresh": True,
            },
        },
    }

    entry = MagicMock()

    entry.version = 1
    entry.minor_version = 5
    entry.runtime_data = MyData(
        coordinator,
    )

    entry.options = {
        CONF_SENSOR_GROUPS: [
            SENSOR_GROUP_CURRENT,
            SENSOR_GROUP_EVENT,
        ],
    }

    entry.data = {
        "name": "Private location",
        "latitude": 52.5,
        "longitude": 13.4,
        "grid_cell": (416, 784),
    }

    diagnostics = await async_get_config_entry_diagnostics(
        hass,
        entry,
    )

    assert diagnostics == {
        "config_entry": {
            "version": 1,
            "minor_version": 5,
            "sensor_groups": [
                SENSOR_GROUP_CURRENT,
                SENSOR_GROUP_EVENT,
            ],
        },
        "coordinator": {
            "last_update_success": True,
            "last_exception": "RuntimeError",
            "update_interval_seconds": 30,
        },
        "runtime": {
            "products": {
                "rw": {
                    "fresh": True,
                },
            },
        },
    }

    diagnostic_text = repr(
        diagnostics,
    )

    assert "Private location" not in diagnostic_text
    assert "52.5" not in diagnostic_text
    assert "13.4" not in diagnostic_text
    assert "416" not in diagnostic_text
    assert "784" not in diagnostic_text


_PRIVATE = "PrivateLocation937"


async def test_migration_log_omits_title(hass, caplog):
    entry = SimpleNamespace(
        version=1, minor_version=6, data={"latitude": 999, "longitude": 0},
        options={}, title=_PRIVATE,
    )
    assert not await async_migrate_entry(hass, entry)
    assert "Cannot migrate radar location" in caplog.text
    assert _PRIVATE not in caplog.text, "location title exposed"


async def test_diagnostics_limit_exported_fields(hass):
    engine = Engine(hass)
    try:
        tag = ProductMetadata(etag=f'"{_PRIVATE}"')
        engine._metadata_cache[RS.key] = tag
        coordinator = MagicMock(last_exception=ValueError(_PRIVATE), update_interval=None)
        coordinator.last_update_success = False
        coordinator.get_diagnostics.side_effect = lambda: engine.get_diagnostics(None)
        entry = SimpleNamespace(
            title=_PRIVATE, data={}, options={CONF_SENSOR_GROUPS: [SENSOR_GROUP_CURRENT, _PRIVATE]},
            version=1, minor_version=7, runtime_data=MyData(coordinator),
        )
        result = await async_get_config_entry_diagnostics(hass, entry)
        assert _PRIVATE not in json.dumps(result), "opaque diagnostic data exposed"
        assert result["config_entry"]["sensor_groups"] == [SENSOR_GROUP_CURRENT]
        assert result["coordinator"]["last_exception"] == "ValueError"
        products = result["runtime"]["products"]
        assert len(products[RS.key]["http_metadata"]["etag_sha256"]) == 64
        assert products[RW.key]["http_metadata"]["etag_sha256"] is None
        assert engine._metadata_cache[RS.key] == tag
    finally:
        await engine.async_shutdown()


def test_repair_export_policy():
    from custom_components.dwd_rainradar import diagnostics

    assert "reason" in diagnostics.ISSUE_KEYS_TO_REDACT


@pytest.mark.parametrize("source", ["live", "hymec"])
async def test_product_log_omits_details(hass, caplog, source):
    caplog.set_level(logging.INFO, logger="custom_components.dwd_rainradar")
    engine = Engine(hass)
    try:
        if source == "live":
            problem = ClientResponseError(
                SimpleNamespace(real_url=f"https://example.invalid/{_PRIVATE}"),
                (), status=503, message=_PRIVATE,
            )
            engine._update_failed(RS.key, problem)
            expected = "ClientResponseError HTTP 503"
        else:
            engine.hymec._storage = AsyncMock()
            engine.hymec._storage.async_read_latest_product.side_effect = FileNotFoundError()
            engine.hymec._fetcher = AsyncMock()
            engine.hymec._fetcher.async_download.side_effect = PermissionError(
                errno.EACCES, "denied", f"/home/{_PRIVATE}/data",
            )
            await engine.hymec._update()
            expected = f"PermissionError errno={errno.EACCES}"
        assert _PRIVATE not in caplog.text, "product error details exposed"
        assert expected in caplog.text
    finally:
        await engine.async_shutdown()


@pytest.mark.parametrize("stage", ["list", "prune"])
async def test_backfill_log_omits_details(stage, caplog):
    fetcher = AsyncMock()
    fetcher.async_list_remote_products.return_value = []
    history = AsyncMock()
    history.recheck_unreadable.return_value = False
    history.intervals.return_value = []
    history.unreadable_count = 0
    operation = fetcher.async_list_remote_products if stage == "list" else history.prune
    operation.side_effect = OSError(errno.ENOSPC, _PRIVATE, "/home/private/cache")
    service = Backfill(fetcher, history, AsyncMock())
    assert await service.async_backfill(datetime.now(UTC)) == (False, False)
    assert _PRIVATE not in caplog.text, "backfill error details exposed"
    assert f"OSError errno={errno.ENOSPC}" in caplog.text
    assert not any(record.exc_info for record in caplog.records if record.name.endswith(".backfill"))


def test_storage_log_omits_paths(tmp_path, caplog):
    caplog.set_level(logging.DEBUG, logger="custom_components.dwd_rainradar.storage")
    hass = SimpleNamespace(config=SimpleNamespace(config_dir=str(tmp_path)))
    storage = Storage(hass)
    directory = storage._ensure_product_directory(RW.key)
    path = directory / f"rw{_PRIVATE}\nsecond-line.hdf5"
    path.write_bytes(b"keep")
    assert storage._list_intervals(RW) == []
    assert _PRIVATE not in caplog.text, "cache filename exposed"
    assert str(tmp_path) not in caplog.text
    assert "second-line" not in caplog.text
    assert "cannot parse filename" in caplog.text
    assert path.read_bytes() == b"keep"
