"""Exercise descriptor-relative cache publication, listing and deletion."""

import errno
from datetime import UTC, datetime, timedelta
import os
import stat
from unittest.mock import MagicMock, patch

import pytest

from custom_components.dwd_rainradar.storage import Storage
from custom_components.dwd_rainradar.products import RW


@pytest.fixture
def storage(tmp_path):
    hass = MagicMock()
    hass.config.config_dir = str(tmp_path)
    return Storage(hass)


def test_publish_and_preserve_existing(storage):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    assert storage._atomic_write(path, b"first", overwrite=False) is True
    assert storage._atomic_write(path, b"history", overwrite=False) is False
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
    if overwrite:
        assert storage._atomic_write(path, b"new") is True
    else:
        with pytest.raises(OSError, match="regular DWD cache file"):
            storage._atomic_write(path, b"new", overwrite=False)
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
        assert storage._atomic_write(path, b"historical", overwrite=False) is False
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


def test_directory_creation_rejects_parent_components(storage, tmp_path):
    path = tmp_path / ".cache" / ".." / "unexpected"
    with pytest.raises(ValueError, match="Invalid DWD cache directory"):
        with storage._open_directory(path, create=True):
            pytest.fail("Unsafe path was opened")
    assert not (tmp_path / ".cache").exists()
    assert not (tmp_path / "unexpected").exists()


@pytest.mark.parametrize("substitute_link", [False, True])
def test_concurrent_directory_creation_checks_entry_type(storage, tmp_path, substitute_link):
    parent = storage._ensure_product_directory("rs").parent
    path = parent / "rw"
    outside = tmp_path / "outside"
    outside.mkdir()
    protected = outside / "protected"
    protected.write_bytes(b"untouched")
    original = os.mkdir

    def concurrent(name, *args, **kwargs):
        assert name == "rw"
        assert kwargs["dir_fd"] is not None
        if substitute_link:
            os.symlink(outside, name, dir_fd=kwargs["dir_fd"])
        else:
            original(name, *args, **kwargs)
        # The original mkdir must encounter the competing entry.
        original(name, *args, **kwargs)

    with patch("custom_components.dwd_rainradar.storage.os.mkdir", side_effect=concurrent) as mkdir:
        if substitute_link:
            with pytest.raises(OSError):
                storage._ensure_product_directory("rw")
        else:
            assert storage._ensure_product_directory("rw") == path
    assert mkdir.call_count == 1
    assert path.is_dir()
    assert path.is_symlink() is substitute_link
    assert protected.read_bytes() == b"untouched"
    assert list(outside.iterdir()) == [protected]


@pytest.mark.parametrize("substitute_link", [False, True])
def test_replaced_temporary_file_is_not_published(storage, tmp_path, substitute_link):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    path.write_bytes(b"previous")
    outside = tmp_path / "outside"
    outside.write_bytes(b"untouched")
    token = "1" * 32
    temporary = path.parent / f".dwd-{token}.tmp"
    displaced = path.parent / "displaced"
    original = os.fsync

    def substitute(fd):
        original(fd)
        if stat.S_ISREG(os.fstat(fd).st_mode):
            temporary.rename(displaced)
            if substitute_link:
                temporary.symlink_to(outside)
            else:
                temporary.write_bytes(b"replacement")

    with (
        patch("custom_components.dwd_rainradar.storage.secrets.token_hex", return_value=token),
        patch("custom_components.dwd_rainradar.storage.os.fsync", side_effect=substitute),
    ):
        with pytest.raises(OSError, match="temporary file was replaced"):
            storage._atomic_write(path, b"new")
    assert path.read_bytes() == b"previous"
    assert outside.read_bytes() == b"untouched"
    assert displaced.read_bytes() == b"new"
    assert not temporary.exists()
    assert not temporary.is_symlink()


@pytest.mark.parametrize("kind", ["symlink", "directory", "fifo", "vanished"])
def test_historical_publish_rechecks_collision(storage, tmp_path, kind):
    """A competing entry must be regular and still present at the recheck."""
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    outside = tmp_path / "outside"
    outside.write_bytes(b"untouched")
    original = os.link

    def concurrent(source, destination, **kwargs):
        if kind == "symlink":
            path.symlink_to(outside)
        elif kind == "directory":
            path.mkdir()
        elif kind == "fifo":
            os.mkfifo(path)
        else:
            raise FileExistsError
        original(source, destination, **kwargs)

    error = FileNotFoundError if kind == "vanished" else OSError
    with patch("custom_components.dwd_rainradar.storage.os.link", side_effect=concurrent):
        with pytest.raises(error):
            storage._atomic_write(path, b"history", overwrite=False)
    assert outside.read_bytes() == b"untouched"
    assert not list(path.parent.glob(".dwd-*.tmp"))
    if kind == "vanished":
        assert not path.exists()
    else:
        assert {"symlink": path.is_symlink, "directory": path.is_dir, "fifo": path.is_fifo}[kind]()


@pytest.mark.parametrize("code", [errno.EPERM, errno.EOPNOTSUPP, errno.ENOSYS])
def test_linkless_history(storage, code):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    with patch("os.link", side_effect=OSError(code, "no link")):
        assert storage._atomic_write(path, b"history", overwrite=False)
    assert path.read_bytes() == b"history"
    assert not list(path.parent.glob(".dwd-*.tmp"))


def test_linkless_race(storage):
    path = storage._ensure_product_directory("rw") / "data.hdf5"

    def concurrent(*args, **kwargs):
        path.write_bytes(b"live")
        raise OSError(errno.EOPNOTSUPP, "no link")

    with patch("os.link", side_effect=concurrent):
        assert not storage._atomic_write(path, b"history", overwrite=False)
    assert path.read_bytes() == b"live"
    assert not list(path.parent.glob(".dwd-*.tmp"))


def test_linkless_unsupported(storage):
    path = storage._ensure_product_directory("rw") / "data.hdf5"
    with (
        patch("os.link", side_effect=OSError(errno.EPERM, "no link")),
        patch("ctypes.CDLL", return_value=object()),
        pytest.raises(OSError) as exc,
    ):
        storage._atomic_write(path, b"history", overwrite=False)
    assert exc.value.errno == errno.ENOSYS
    assert not list(path.parent.iterdir())


@pytest.mark.parametrize("code", [errno.EPERM, errno.EACCES, errno.EBUSY, errno.EROFS])
def test_prune_blocked_entry(storage, code):
    directory = storage._ensure_product_directory("rw")
    cutoff = datetime(2026, 12, 21, 20, tzinfo=UTC)
    hour = timedelta(hours=1)
    paths = []
    for end in (cutoff - 2 * hour, cutoff - hour, cutoff):
        path = directory / storage._build_filename(RW, end - hour, end)
        path.write_bytes(b"data")
        paths.append(path)
    original = os.unlink

    def blocked(name, **kwargs):
        if name == paths[0].name:
            raise OSError(code, "blocked")
        original(name, **kwargs)

    with patch("os.unlink", side_effect=blocked), pytest.raises(OSError) as exc:
        storage._delete_old_files(RW, cutoff)
    assert exc.value.errno == code
    assert [p.exists() for p in paths] == [True, code == errno.EROFS, True]
    storage._delete_old_files(RW, cutoff)
    assert [p.exists() for p in paths] == [False, False, True]
