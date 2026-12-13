"""Exercise descriptor-relative cache publication, listing and deletion."""

import os
import stat
from unittest.mock import MagicMock, patch

import pytest

from custom_components.dwd_rainradar.storage import Storage


@pytest.fixture
def storage(tmp_path):
    hass = MagicMock()
    hass.config.config_dir = str(tmp_path)
    return Storage(hass)


def test_publish_and_preserve_existing(storage):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    storage._atomic_write(path, b"first", overwrite=False)
    storage._atomic_write(path, b"history", overwrite=False)
    assert path.read_bytes() == b"first"
    storage._atomic_write(path, b"corrected")
    assert path.read_bytes() == b"corrected"
    assert not list(path.parent.glob(".dwd-*.tmp"))


def test_previous_predictable_temp_link_cannot_be_followed(storage, tmp_path):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    target = tmp_path / "outside"
    target.write_bytes(b"outside")
    old_temp = path.with_suffix(".hdf5.tmp")
    old_temp.symlink_to(target)
    storage._atomic_write(path, b"new")
    assert path.read_bytes() == b"new"
    assert target.read_bytes() == b"outside"
    assert old_temp.is_symlink()


def test_exclusive_temp_creation_preserves_existing_link(storage, tmp_path):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    target = tmp_path / "outside"
    target.write_bytes(b"outside")
    token = "0" * 32
    temporary = path.parent / f".dwd-{token}.tmp"
    temporary.symlink_to(target)
    with patch("custom_components.dwd_rainradar.storage.secrets.token_hex", return_value=token):
        with pytest.raises(FileExistsError):
            storage._atomic_write(path, b"new")
    assert target.read_bytes() == b"outside"
    assert temporary.is_symlink()
    assert not path.exists()


@pytest.mark.parametrize("overwrite", [False, True])
def test_destination_link_does_not_change_target(storage, tmp_path, overwrite):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    target = tmp_path / "outside"
    target.write_bytes(b"outside")
    path.symlink_to(target)
    storage._atomic_write(path, b"new", overwrite=overwrite)
    assert target.read_bytes() == b"outside"
    assert path.is_symlink() is not overwrite
    assert path.read_bytes() == (b"new" if overwrite else b"outside")


@pytest.mark.parametrize("component", [".cache", "dwd_rainradar", "rw"])
def test_operations_reject_directory_links(storage, tmp_path, component):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    path.write_bytes(b"original")
    directory = next(parent for parent in path.parents if parent.name == component)
    outside = tmp_path / "outside"
    relative = path.relative_to(directory)
    directory.rename(outside)
    directory.symlink_to(outside, target_is_directory=True)
    with pytest.raises(OSError):
        storage._ensure_product_directory("rw")
    with pytest.raises(OSError):
        storage._atomic_write(path, b"changed")
    with pytest.raises(OSError):
        storage._list_files("rw")
    with pytest.raises(OSError):
        storage._unlink_cached_file(path)
    assert (outside / relative).read_bytes() == b"original"


def test_no_overwrite_when_target_appears_during_publish(storage):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    original = os.link

    def concurrent(source, destination, **kwargs):
        path.write_bytes(b"live")
        original(source, destination, **kwargs)

    with patch("custom_components.dwd_rainradar.storage.os.link", side_effect=concurrent):
        storage._atomic_write(path, b"historical", overwrite=False)
    assert path.read_bytes() == b"live"
    assert not list(path.parent.glob(".dwd-*.tmp"))


@pytest.mark.parametrize("operation", ["replace", "link", "fsync"])
def test_failure_before_publication_cleans_temp(storage, operation):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    with patch(f"custom_components.dwd_rainradar.storage.os.{operation}", side_effect=OSError("failed")):
        with pytest.raises(OSError, match="failed"):
            storage._atomic_write(path, b"new", overwrite=operation != "link")
    assert not path.exists()
    assert not list(path.parent.glob(".dwd-*.tmp"))


def test_publish_syncs_file_then_directory(storage):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    calls = []
    original = os.fsync

    def sync(fd):
        calls.append((os.fstat(fd).st_mode, path.exists()))
        original(fd)

    with patch("custom_components.dwd_rainradar.storage.os.fsync", side_effect=sync):
        storage._atomic_write(path, b"new")
    assert len(calls) == 2
    assert stat.S_ISREG(calls[0][0]) and not calls[0][1]
    assert stat.S_ISDIR(calls[1][0]) and calls[1][1]


def test_list_excludes_links_and_special_files(storage, tmp_path):
    directory = storage._ensure_product_directory("rw")
    valid = directory / "valid.hdf5"
    valid.write_bytes(b"data")
    target = tmp_path / "outside"
    target.write_bytes(b"secret")
    (directory / "link.hdf5").symlink_to(target)
    (directory / "directory.hdf5").mkdir()
    os.mkfifo(directory / "fifo.hdf5")
    (directory / "metadata.json").write_bytes(b"{}")
    assert storage._list_files("rw") == [valid]


def test_unlink_removes_only_link_name_and_missing_is_safe(storage, tmp_path):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    target = tmp_path / "outside"
    target.write_bytes(b"original")
    path.symlink_to(target)
    storage._unlink_cached_file(path)
    storage._unlink_cached_file(path)
    assert not path.is_symlink()
    assert target.read_bytes() == b"original"


def test_unlink_missing_parent_is_safe(storage):
    path = storage.get_product_directory("rw") / "data.hdf5"
    storage._unlink_cached_file(path)


def test_directory_creation_syncs_parents(storage):
    original = os.fsync
    with patch("custom_components.dwd_rainradar.storage.os.fsync", wraps=original) as sync:
        path = storage._ensure_product_directory("rw")
    assert path.is_dir()
    assert sync.call_count == 3


def test_store_invalidates_index_if_directory_sync_fails(storage):
    from datetime import UTC, datetime, timedelta
    from custom_components.dwd_rainradar.models import FetchResult
    from custom_components.dwd_rainradar.products import RW

    storage._ensure_product_directory(RW.key)
    assert storage._get_interval_index(RW) == {}
    end = datetime(2026, 8, 29, 11, 0, tzinfo=UTC)
    start = end - timedelta(hours=1)
    result = FetchResult(RW, True, end, start, end, b"new")
    original = os.fsync

    def sync(fd):
        if stat.S_ISDIR(os.fstat(fd).st_mode):
            raise OSError("directory sync failed")
        original(fd)

    with patch("custom_components.dwd_rainradar.storage.os.fsync", side_effect=sync):
        with pytest.raises(OSError, match="directory sync failed"):
            storage._store_file(result)
    assert start in storage._get_interval_index(RW)


def test_prune_invalidates_index_if_directory_sync_fails(storage):
    from datetime import UTC, datetime, timedelta
    from custom_components.dwd_rainradar.models import FetchResult
    from custom_components.dwd_rainradar.products import RW

    end = datetime(2026, 8, 29, 11, 0, tzinfo=UTC)
    start = end - timedelta(hours=1)
    path = storage._store_file(FetchResult(RW, True, end, start, end, b"data"))
    assert start in storage._get_interval_index(RW)
    with patch("custom_components.dwd_rainradar.storage.os.fsync", side_effect=OSError("directory sync failed")):
        with pytest.raises(OSError, match="directory sync failed"):
            storage._delete_old_files(RW, end + timedelta(hours=1))
    assert not path.exists()
    assert storage._get_interval_index(RW) == {}
