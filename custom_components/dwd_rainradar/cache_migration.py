"""Move the shared radar archive before the first engine starts."""

from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
import errno
import os
from pathlib import Path
import shutil
import stat

ARCHIVE_NAME = "dwd_rainradar"
_DIRECTORY_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_COPY_CHUNK_BYTES = 1024 * 1024


class ArchiveConflictError(OSError):
    """A conflicting archive entry requires a user decision."""


def cache_directory(config_dir: Path) -> Path:
    return config_dir / ".cache" / ARCHIVE_NAME


def _entry(directory: int, name: str) -> os.stat_result | None:
    try:
        return os.stat(name, dir_fd=directory, follow_symlinks=False)
    except FileNotFoundError:
        return None


@contextmanager
def _directory(parent: int, name: str, *, create: bool = False) -> Iterator[int]:
    """Open a child directory without resolving a symbolic link."""
    if create:
        try:
            os.mkdir(name, dir_fd=parent)
        except FileExistsError:
            pass
        else:
            os.fsync(parent)
    fd = os.open(name, _DIRECTORY_FLAGS, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


@contextmanager
def _file(directory: int, name: str, prefix: str = "") -> Iterator[int]:
    """Pin a regular file; a FIFO or symlink must never be read."""
    fd = os.open(name, _FILE_FLAGS, dir_fd=directory)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ArchiveConflictError(f"Unsupported archive entry: {prefix}{name}")
        yield fd
    finally:
        os.close(fd)


def _require_current(directory: int, name: str, fd: int, prefix: str = "") -> None:
    """Detect name replacement before moving or removing an entry."""
    info = _entry(directory, name)
    if info is None or not os.path.samestat(info, os.fstat(fd)):
        raise ArchiveConflictError(f"Archive entry changed during migration: {prefix}{name}")


def _identical(source: int, target: int) -> bool:
    left, right = os.fstat(source), os.fstat(target)
    if os.path.samestat(left, right):
        return True
    if left.st_size != right.st_size:
        return False
    for offset in range(0, left.st_size, _COPY_CHUNK_BYTES):
        size = min(_COPY_CHUNK_BYTES, left.st_size - offset)
        a = os.pread(source, size, offset)
        if len(a) != size or a != os.pread(target, size, offset):
            return False
    return all(
        (info.st_size, info.st_mtime_ns) == (current.st_size, current.st_mtime_ns)
        for info, current in ((left, os.fstat(source)), (right, os.fstat(target)))
    )


def _check(source: int, target: int | None, prefix: str = "") -> None:
    """Preflight both trees. The relative prefix is only for diagnostics."""
    if target is not None and os.path.samestat(os.fstat(source), os.fstat(target)):
        raise ArchiveConflictError(f"Source and target directories coincide: ./{prefix}")
    for name in os.listdir(source):
        source_info = _entry(source, name)
        target_info = _entry(target, name) if target is not None else None
        kind = stat.S_IFMT(source_info.st_mode) if source_info is not None else None
        if kind not in (stat.S_IFREG, stat.S_IFDIR):
            raise ArchiveConflictError(f"Unsupported archive entry: {prefix}{name}")
        if target_info is not None and stat.S_IFMT(target_info.st_mode) != kind:
            raise ArchiveConflictError(f"Archive entry type conflict: {prefix}{name}")
        if kind == stat.S_IFDIR:
            with _directory(source, name) as child, ExitStack() as stack:
                destination = (
                    stack.enter_context(_directory(target, name))
                    if target is not None and target_info is not None else None
                )
                _check(child, destination, f"{prefix}{name}/")
        elif target is not None and target_info is not None:
            with _file(source, name, prefix) as left, _file(target, name, prefix) as right:
                if not _identical(left, right):
                    raise ArchiveConflictError(f"Archive files differ: {prefix}{name}")


def _link_file(source: int, target: int, name: str) -> None:
    """Publish the checked inode, never a later occupant of its source name."""
    os.link(f"/proc/self/fd/{source}", name, dst_dir_fd=target, follow_symlinks=True)


def _copy_across_devices(source: int, target: int, name: str, prefix: str = "") -> None:
    """Verify an unnamed destination inode, then publish it without replacement."""
    try:
        # O_TMPFILE gives the kernel ownership of cleanup, even after SIGKILL.
        fd = os.open(".", os.O_TMPFILE | os.O_RDWR, 0o600, dir_fd=target)
        try:
            shutil.copy2(Path(f"/proc/self/fd/{source}"), Path(f"/proc/self/fd/{fd}"))
            os.fsync(fd)
            if not _identical(source, fd):
                raise OSError(f"Archive copy verification failed: {prefix}{name}")
            _link_file(fd, target, name)
        finally:
            os.close(fd)
    except OSError as err:
        raise OSError(f"Cannot migrate {prefix}{name}: {err}") from err


def _merge_file(source: int, target: int, name: str, prefix: str = "") -> None:
    with _file(source, name, prefix) as original:
        if _entry(target, name) is None:
            _require_current(source, name, original, prefix)
            try:
                _link_file(original, target, name)
            except OSError as err:
                if err.errno not in (errno.EXDEV, errno.EOPNOTSUPP, errno.EPERM):
                    raise
                _copy_across_devices(original, target, name, prefix)
        with _file(target, name, prefix) as saved:
            if not _identical(original, saved):
                raise ArchiveConflictError(f"Archive files differ: {prefix}{name}")
            os.fsync(saved)
            os.fsync(target)
            _require_current(target, name, saved, prefix)
            _require_current(source, name, original, prefix)
            os.unlink(name, dir_fd=source)
        os.fsync(source)


def _merge(source: int, target: int, prefix: str = "") -> None:
    if os.path.samestat(os.fstat(source), os.fstat(target)):
        raise ArchiveConflictError(f"Source and target directories coincide: ./{prefix}")
    for name in os.listdir(source):
        info = _entry(source, name)
        if info is None:
            raise ArchiveConflictError(f"Archive entry disappeared: {prefix}{name}")
        if stat.S_ISDIR(info.st_mode):
            with _directory(source, name) as child, _directory(target, name, create=True) as destination:
                _merge(child, destination, f"{prefix}{name}/")
                _require_current(target, name, destination, prefix)
                _require_current(source, name, child, prefix)
                os.rmdir(name, dir_fd=source)
            os.fsync(source)
        elif stat.S_ISREG(info.st_mode):
            _merge_file(source, target, name, prefix)
        else:
            raise ArchiveConflictError(f"Unsupported archive entry: {prefix}{name}")


def _directory_entry(parent: int, path: Path) -> bool:
    # Use only the basename for descriptor-relative access; the path is diagnostic.
    info = _entry(parent, path.name)
    if info is None:
        return False
    if not stat.S_ISDIR(info.st_mode):
        raise ArchiveConflictError(f"Expected an archive directory: {path}")
    return True


def migrate_archive(config_dir: Path) -> None:
    """Migrate all legacy entries or raise before radar access begins."""
    with ExitStack() as stack:
        # The HA configuration directory itself is the trusted root.
        config = os.open(config_dir, os.O_RDONLY | os.O_DIRECTORY)
        stack.callback(os.close, config)
        cache = (
            stack.enter_context(_directory(config, ".cache"))
            if _directory_entry(config, config_dir / ".cache") else None
        )
        target = (
            stack.enter_context(_directory(cache, ARCHIVE_NAME))
            if cache is not None and _directory_entry(cache, cache_directory(config_dir)) else None
        )
        if not _directory_entry(config, config_dir / ARCHIVE_NAME):
            return
        source = stack.enter_context(_directory(config, ARCHIVE_NAME))
        _check(source, target)
        if cache is None:
            cache = stack.enter_context(_directory(config, ".cache", create=True))
        _require_current(config, ".cache", cache)
        _require_current(config, ARCHIVE_NAME, source)
        if target is None and _entry(cache, ARCHIVE_NAME) is None:
            try:
                os.rename(ARCHIVE_NAME, ARCHIVE_NAME, src_dir_fd=config, dst_dir_fd=cache)
            except OSError as err:
                if err.errno != errno.EXDEV:
                    raise
            else:
                _require_current(cache, ARCHIVE_NAME, source)
                _require_current(config, ".cache", cache)
                os.fsync(cache)
                os.fsync(config)
                return
        if target is None:
            target = stack.enter_context(_directory(cache, ARCHIVE_NAME, create=True))
        _require_current(cache, ARCHIVE_NAME, target)
        _merge(source, target)
        _require_current(config, ".cache", cache)
        _require_current(cache, ARCHIVE_NAME, target)
        _require_current(config, ARCHIVE_NAME, source)
        os.rmdir(ARCHIVE_NAME, dir_fd=config)
        os.fsync(config)
