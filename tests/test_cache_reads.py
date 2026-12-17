"""Exercise bounded local archive reads and read-time fallback."""

from datetime import UTC, datetime, timedelta
import os
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from custom_components.dwd_rainradar.engine import Engine
from custom_components.dwd_rainradar.models import FetchResult, ProductMetadata
from custom_components.dwd_rainradar.products import RV, RW
from custom_components.dwd_rainradar.storage import CacheReadError, Storage


@pytest.fixture
def storage(tmp_path):
    hass = MagicMock()
    hass.config.config_dir = str(tmp_path)

    async def execute(function, *args):
        return function(*args)

    hass.async_add_executor_job = AsyncMock(side_effect=execute)
    return Storage(hass)


def test_exact_limit_and_oversize(storage):
    path = storage._ensure_product_directory(RW.key) / "test.hdf5"
    path.write_bytes(b"12345678")
    assert storage._read_bounded(path, 8) == b"12345678"
    with pytest.raises(CacheReadError, match="size limit"):
        storage._read_bounded(path, 7)


@pytest.mark.parametrize("kind", ["symlink", "fifo", "directory"])
def test_rejects_nonregular_files(storage, tmp_path, kind):
    path = storage._ensure_product_directory(RW.key) / "test.hdf5"
    if kind == "symlink":
        target = tmp_path / "outside"
        target.write_bytes(b"secret")
        path.symlink_to(target)
    elif kind == "fifo":
        os.mkfifo(path)
    else:
        path.mkdir()
    with pytest.raises(OSError):
        storage._read_bounded(path, 100)


@pytest.mark.parametrize("component", [".cache", "dwd_rainradar", "rw"])
def test_rejects_archive_directory_symlinks(storage, tmp_path, component):
    path = storage._ensure_product_directory(RW.key) / "test.hdf5"
    path.write_bytes(b"secret")
    directory = next(parent for parent in path.parents if parent.name == component)
    outside = tmp_path / "outside"
    directory.rename(outside)
    directory.symlink_to(outside, target_is_directory=True)
    with pytest.raises(OSError):
        storage._read_bounded(path, 100)


@pytest.mark.parametrize("replacement", [b"12345", b"1"])
def test_detects_size_change_after_fstat(storage, replacement):
    path = storage._ensure_product_directory(RW.key) / "test.hdf5"
    path.write_bytes(b"1234")
    original = os.fstat

    def changed(fd):
        info = original(fd)
        path.write_bytes(replacement)
        return info

    with patch("custom_components.dwd_rainradar.storage.os.fstat", side_effect=changed):
        with pytest.raises(CacheReadError, match="size changed"):
            storage._read_bounded(path, 4)


@pytest.mark.parametrize("product", [RW, RV], ids=["rw", "rv"])
async def test_both_product_read_paths_are_bounded(storage, monkeypatch, product):
    monkeypatch.setattr("custom_components.dwd_rainradar.storage.product_size_limit", lambda product: 4)
    end = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=5)
    start = end - product.interval
    result = FetchResult(product, True, end, start, end, b"12345")
    storage._store_file(result)
    with pytest.raises(CacheReadError, match="size limit"):
        await storage.async_read_product(product, start)
    with pytest.raises(CacheReadError, match="size limit"):
        await storage.async_read_latest_product(product)


@pytest.mark.parametrize("content", [b"x" * (32 * 1024 + 1), b"[" * 2000 + b"]" * 2000, b"{invalid", b"\xff"])
def test_invalid_metadata_is_ignored(storage, content):
    path = storage._ensure_product_directory(RW.key) / "metadata.json"
    path.write_bytes(content)
    assert storage._read_metadata(RW.key) == ProductMetadata()


def test_metadata_symlink_is_ignored(storage, tmp_path):
    target = tmp_path / "outside.json"
    target.write_text('{"etag":"secret"}', encoding="utf-8")
    path = storage._ensure_product_directory(RW.key) / "metadata.json"
    path.symlink_to(target)
    assert storage._read_metadata(RW.key) == ProductMetadata()


@pytest.mark.parametrize("product", [RW, RV], ids=["rw", "rv"])
@pytest.mark.parametrize("failure", ["oversized", "missing", "decode"])
async def test_fallback_preserves_older_archive(storage, monkeypatch, product, failure):
    monkeypatch.setattr("custom_components.dwd_rainradar.storage.product_size_limit", lambda product: 4)
    end = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=5)
    old_end = end - timedelta(hours=1)
    old_start = old_end - product.interval
    new_start = end - product.interval
    storage._store_file(FetchResult(product, True, old_end, old_start, old_end, b"good"))
    path = storage._store_file(FetchResult(product, True, end, new_start, end, b"12345" if failure == "oversized" else b"bad"))
    future = end + timedelta(days=1)
    storage._store_file(FetchResult(product, True, future, future - product.interval, future, b"late"))
    storage._write_metadata(
        product.key, ProductMetadata(etag='"latest"'), path,
        b"12345" if failure == "oversized" else b"bad",
    )
    if failure == "missing":
        storage._get_interval_index(product)
        path.unlink()

    async def decode(result, cells):
        if result.data == b"bad":
            raise ValueError("Bad frame")
        assert result.data == b"good"
        return {cells[0]: SimpleNamespace(values=[SimpleNamespace(timestamp=old_end)])}

    engine = SimpleNamespace(
        _storage=storage,
        _history=SimpleNamespace(),
        _decoder=SimpleNamespace(async_decode_cells=AsyncMock(side_effect=decode)),
    )

    async def read_latest():
        return await storage.async_read_latest_product(RW)

    engine._history.read_latest = AsyncMock(side_effect=read_latest)
    result, values = await Engine._async_cached_cells(engine, product, ((0, 0),))
    assert result.valid_from == old_start
    assert result.data == b"good"
    assert result.metadata == ProductMetadata()
    assert set(values) == {(0, 0)}
    assert values[(0, 0)].values[0].timestamp == old_end


async def test_fallback_without_valid_archive_preserves_failure(storage, monkeypatch):
    monkeypatch.setattr("custom_components.dwd_rainradar.storage.product_size_limit", lambda product: 1)
    end = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=5)
    storage._store_file(FetchResult(RV, True, end, end - RV.interval, end, b"bad"))
    engine = SimpleNamespace(_storage=storage, _decoder=SimpleNamespace(async_decode_cells=AsyncMock()))
    with pytest.raises(CacheReadError, match="size limit"):
        await Engine._async_cached_cells(engine, RV, ((0, 0),))
    engine._decoder.async_decode_cells.assert_not_awaited()
