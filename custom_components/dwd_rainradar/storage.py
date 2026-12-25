"""Persistent storage for original DWD product files."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterator
from contextlib import ExitStack, contextmanager
from hashlib import sha256
import ctypes
import errno
import json
import logging
import os
import re
import secrets
import stat

from datetime import UTC, datetime, timedelta

from pathlib import Path
from threading import RLock
from time import monotonic

from homeassistant.core import HomeAssistant

from .cache_migration import cache_directory
from .http_metadata import validated_metadata
from .limits import product_size_limit
from .metrics import Failures
from .models import (
    FetchResult,
    ProductMetadata,
)
from .products import HYMEC, RS, RV, RW, RUN_CLOCK_TOLERANCE, Product

_LOGGER = logging.getLogger(__name__)

_METADATA_FILENAME = "metadata.json"
_MAX_METADATA_BYTES = 32 * 1024
_PRODUCTS = {product.key: product for product in (RW, RS, RV, HYMEC)}


class _BlockedEntry(OSError):
    """The directory was opened but this name could not be removed."""


def _publish_history(directory: int, temporary: str, name: str) -> None:
    """Publish a complete file exclusively, including on linkless Linux mounts."""
    try:
        os.link(temporary, name, src_dir_fd=directory, dst_dir_fd=directory,
                follow_symlinks=False)
        return
    except OSError as err:
        if err.errno not in (errno.EPERM, errno.EOPNOTSUPP, errno.ENOSYS):
            raise

    # Never emulate exclusive publication with exists() followed by replace().
    try:
        rename = ctypes.CDLL(None, use_errno=True).renameat2
    except AttributeError as err:
        raise OSError(errno.ENOSYS, "Exclusive rename unavailable") from err
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    rename_noreplace = 1
    if rename(directory, os.fsencode(temporary), directory, os.fsencode(name), rename_noreplace):
        code = ctypes.get_errno()
        raise OSError(code, os.strerror(code))


class CacheReadError(OSError):
    """A cached file has an invalid type, size or changed during reading."""


class CacheSizeError(CacheReadError):
    """A regular cached file exceeds its permitted size."""


class ArchiveCleanup:
    """Track failed live retention separately from publication, once per product."""

    _RETRY_SECONDS = 300

    def __init__(self) -> None:
        self._pending: dict[str, tuple[float, Callable[[], Awaitable[None]]]] = {}
        self._errors: dict[str, Failures] = {}

    async def run(self, product: str, prune: Callable[[], Awaitable[None]]) -> None:
        """Only filesystem errors during cleanup leave a retry pending."""
        try:
            await prune()
        except OSError as err:
            self._errors.setdefault(product, Failures()).record(err)
            if product not in self._pending:
                _LOGGER.warning("Archive cleanup failed for %s (%s)", product, type(err).__name__)
            self._pending[product] = (monotonic() + self._RETRY_SECONDS, prune)
        else:
            if self._pending.pop(product, None) is not None:
                _LOGGER.info("Archive cleanup resumed for %s", product)

    async def retry_due(
        self, needed: Callable[[str], bool] | None = None,
    ) -> None:
        """Retry locally during regular updates, even without a new download."""
        for product, (due, prune) in tuple(self._pending.items()):
            if monotonic() >= due and (needed is None or needed(product)):
                await self.run(product, prune)

    def diagnostics(self) -> dict[str, object]:
        """Expose counts and status without file paths."""
        return {
            "pending": sorted(self._pending),
            "errors": {key: value.snapshot() for key, value in self._errors.items()},
        }


class Storage:
    """Manage original DWD product files.

    This class is responsible only for:

    - creating product directories
    - storing original DWD files
    - listing stored files
    - deleting stored files

    It intentionally contains no product logic, no sensor logic,
    no history handling and no precipitation calculations.
    """

    def __init__(
        self,
        hass: HomeAssistant,
    ) -> None:
        """Initialize storage."""

        self._hass = hass

        self._base_directory = cache_directory(
            Path(hass.config.config_dir)
        )

        self._file_cache: dict[
            str,
            list[Path],
        ] = {}

        self._interval_cache: dict[
            str,
            dict[
                datetime,
                tuple[
                    Path,
                    datetime,
                ],
            ],
        ] = {}

        self._cache_lock = RLock()
        self._write_lock = RLock()

    def get_product_directory(
        self,
        product_key: str,
    ) -> Path:
        """Return the directory for one DWD product."""

        return (
            self._base_directory
            / product_key.lower()
        )

    def _build_filename(
        self,
        product: Product,
        valid_from: datetime,
        valid_until: datetime,
    ) -> str:
        """Build the storage filename for one DWD product."""

        valid_from = valid_from.astimezone(
            UTC,
        )

        valid_until = valid_until.astimezone(
            UTC,
        )

        return (
            f"{product.key}"
            f"{valid_from:%Y%m%d%H%M}"
            "_"
            f"{valid_until:%Y%m%d%H%M}"
            f".{product.file_extension}"
        )

    def _parse_product_interval(
        self,
        product: Product,
        path: Path,
    ) -> tuple[datetime, datetime]:
        """Extract the validity interval from a stored filename."""

        filename = path.name.removesuffix(
            f".{product.file_extension}",
        )

        interval = filename.removeprefix(
            product.key,
        )

        start, end = interval.split(
            "_",
        )

        # strptime accepts omitted leading zeros. RW entries share an index
        # key by start time, so an alias could hide the canonical archive.
        if product == RW and not (
            len(start) == len(end) == 12
            and start.isascii() and start.isdigit()
            and end.isascii() and end.isdigit()
        ):
            raise ValueError("Invalid RW filename format.")

        valid_from = datetime.strptime(start, "%Y%m%d%H%M").replace(tzinfo=UTC)
        valid_until = datetime.strptime(end, "%Y%m%d%H%M").replace(tzinfo=UTC)
        if product == RW and valid_until - valid_from != RW.interval:
            raise ValueError("Invalid RW archive interval.")

        return valid_from, valid_until

    def _get_metadata_path(
        self,
        product_key: str,
    ) -> Path:
        """Return the metadata file for one DWD product."""

        return (
            self.get_product_directory(
                product_key,
            )
            / _METADATA_FILENAME
        )

    async def async_store_file(
        self,
        result: FetchResult,
        *,
        overwrite: bool = True,
    ) -> Path | None:
        """Return the published path, or None if an existing file won."""

        return await self._hass.async_add_executor_job(
            self._store_file,
            result,
            overwrite,
        )

    async def async_list_intervals(
        self,
        product: Product,
    ) -> list[tuple[datetime, datetime]]:
        """Return all validity intervals for a product."""

        return await self._hass.async_add_executor_job(
            self._list_intervals,
            product,
        )

    async def async_read_product(
        self,
        product: Product,
        valid_from: datetime,
        *,
        include_metadata: bool = True,
    ) -> FetchResult:
        """Read one stored DWD file."""

        return await self._hass.async_add_executor_job(
            self._read_product,
            product,
            valid_from,
            include_metadata,
        )

    async def async_read_latest_product(
        self,
        product: Product,
    ) -> FetchResult:
        """Read the newest stored DWD file."""

        return await self._hass.async_add_executor_job(
            self._read_latest_product,
            product,
        )

    async def async_delete_old_files(
        self,
        product: Product,
        cutoff: datetime,
    ) -> None:
        """Delete all products older than the cutoff timestamp."""

        await self._hass.async_add_executor_job(
            self._delete_old_files,
            product,
            cutoff,
        )

    async def async_read_metadata(
        self,
        product_key: str,
    ) -> ProductMetadata:
        """Read metadata for one product."""

        return await self._hass.async_add_executor_job(
            self._read_metadata,
            product_key,
        )

    async def async_store_product(
        self,
        result: FetchResult,
        *,
        update_metadata: bool = True,
    ) -> bool:
        """Return whether this call published the downloaded product."""

        return await self._hass.async_add_executor_job(
            self._store_product, result, update_metadata,
        )

    def _store_product(self, result: FetchResult, update_metadata: bool) -> bool:
        """Publish the file and its bound validators without interleaving writers."""
        # The nested atomic writes use the same reentrant lock. A historical
        # download must not overwrite an accepted live revision.
        with self._write_lock:
            path = self._store_file(result, overwrite=update_metadata)
            if path is None:
                return False
            if update_metadata:
                assert result.data is not None  # noqa: S101 - _store_file already checked the payload.
                self._write_metadata(result.product.key, result.metadata, path, result.data)
            return True

    def _ensure_product_directory(
        self,
        product_key: str,
    ) -> Path:
        """Ensure that the directory for a product exists."""

        directory = self.get_product_directory(
            product_key,
        )

        with self._open_directory(directory, create=True):
            pass

        return directory

    def _list_files(
        self,
        product_key: str,
    ) -> list[Path]:
        """Return all stored files for one product."""

        with self._cache_lock:

            cached = self._file_cache.get(
                product_key,
            )

            if cached is not None:
                return cached

            directory = self._ensure_product_directory(
                product_key,
            )

            with self._open_directory(directory) as fd, os.scandir(fd) as entries:
                files = sorted(
                    (
                        directory / entry.name
                        for entry in entries
                        if entry.is_file(follow_symlinks=False)
                        and entry.name != _METADATA_FILENAME
                    ),
                    key=lambda path: path.name,
                )

            self._file_cache[
                product_key
            ] = files

        _LOGGER.debug("Storage[%s]: files=%d", product_key, len(files))

        return files

    def _invalidate_file_cache(
        self,
        product_key: str,
    ) -> None:
        """Invalidate cached file list and interval index."""

        with self._cache_lock:

            self._file_cache.pop(
                product_key,
                None,
            )

            self._interval_cache.pop(
                product_key,
                None,
            )

    def _get_interval_index(
        self,
        product: Product,
    ) -> dict[
        datetime,
        tuple[
            Path,
            datetime,
        ],
    ]:
        """Return stored files indexed by validity start."""

        with self._cache_lock:

            cached = self._interval_cache.get(
                product.key,
            )

            if cached is not None:
                return cached

            index: dict[
                datetime,
                tuple[
                    Path,
                    datetime,
                ],
            ] = {}

            for (
                file_path,
                valid_from,
                valid_until,
            ) in self._iter_product_files(
                product,
                skip_invalid=True,
            ):
                index[
                    valid_from
                ] = (
                    file_path,
                    valid_until,
                )

            self._interval_cache[
                product.key
            ] = index

            return index

    def _list_intervals(
        self,
        product: Product,
    ) -> list[tuple[datetime, datetime]]:
        """Return all stored validity intervals for a product."""

        index = self._get_interval_index(
            product,
        )

        intervals = sorted(
            (
                valid_from,
                valid_until,
            )
            for (
                valid_from,
                (
                    _,
                    valid_until,
                ),
            ) in index.items()
        )

        _LOGGER.debug(
            "Storage[%s]: parsed %d intervals",
            product.key,
            len(intervals),
        )

        if intervals:

            _LOGGER.debug(
                "Storage[%s]: first interval %s -> %s",
                product.key,
                intervals[0][0],
                intervals[0][1],
            )

            _LOGGER.debug(
                "Storage[%s]: last interval %s -> %s",
                product.key,
                intervals[-1][0],
                intervals[-1][1],
            )

        return intervals

    def _store_file(
        self,
        result: FetchResult,
        overwrite: bool = True,
    ) -> Path | None:
        """Return the published path, or None if an existing file won."""

        if (
            result.valid_from is None
            or result.valid_until is None
        ):
            raise ValueError(
                "Validity interval missing."
            )

        if result.data is None:
            raise ValueError(
                "FetchResult contains no data.",
            )

        directory = self._ensure_product_directory(
            result.product.key,
        )

        filename = self._build_filename(
            result.product,
            result.valid_from,
            result.valid_until,
        )

        file_path = directory / filename

        try:
            if not self._atomic_write(file_path, result.data, overwrite=overwrite):
                return None
        finally:
            # Publication may have succeeded before a directory fsync failed.
            self._invalidate_file_cache(result.product.key)

        _LOGGER.debug(
            "Storage[%s]: stored %s (%s -> %s)",
            result.product.key,
            file_path.name,
            result.valid_from,
            result.valid_until,
        )

        return file_path

    def _iter_product_files(
        self,
        product: Product,
        *,
        skip_invalid: bool = False,
    ) -> Iterator[tuple[Path, datetime, datetime]]:
        """Yield stored files together with their validity interval."""

        for file_path in self._list_files(
            product.key,
        ):

            if not (
                file_path.name.startswith(
                    product.key,
                )
                and file_path.name.endswith(
                    f".{product.file_extension}"
                )
            ):
                continue

            try:

                valid_from, valid_until = (
                    self._parse_product_interval(
                        product,
                        file_path,
                    )
                )

            except ValueError:

                if not skip_invalid:
                    raise

                _LOGGER.warning(
                    "Storage[%s]: cannot parse filename %s",
                    product.key,
                    file_path.name if re.fullmatch(
                        r"(?:rw|rs|rv|hymecng)[\d ]{10,12}_[\d ]{10,12}\.(?:tar|hdf5)", file_path.name
                    ) else "<redacted>",
                )

                continue

            yield (
                file_path,
                valid_from,
                valid_until,
            )

    @contextmanager
    def _open_directory(self, path: Path, *, create: bool = False) -> Iterator[int]:
        """Keep archive directory resolution relative to checked descriptors."""
        config_dir = self._base_directory.parent.parent
        parts = path.relative_to(config_dir).parts
        if ".." in parts:
            raise ValueError("Invalid DWD cache directory.")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        with ExitStack() as stack:
            # The HA configuration directory itself is the trusted root.
            directory = os.open(config_dir, os.O_RDONLY | os.O_DIRECTORY)
            stack.callback(os.close, directory)
            for component in parts:
                try:
                    child = os.open(component, flags, dir_fd=directory)
                except FileNotFoundError:
                    if not create:
                        raise
                    try:
                        os.mkdir(component, dir_fd=directory)
                    except FileExistsError:
                        # Another worker may have created it; open still checks its type.
                        pass
                    os.fsync(directory)
                    child = os.open(component, flags, dir_fd=directory)
                stack.callback(os.close, child)
                directory = child
            yield directory

    def _read_bounded(self, path: Path, limit: int) -> bytes:
        """Read a bounded regular file without following archive symlinks."""
        with self._open_directory(path.parent) as directory, ExitStack() as stack:
            fd = os.open(
                path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                dir_fd=directory,
            )
            stack.callback(os.close, fd)
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise CacheReadError("Expected a regular DWD cache file.")
            if not 0 <= info.st_size <= limit:
                raise CacheSizeError("DWD cache file exceeds size limit.")

            # Use the observed size, not the full limit, for small files.
            # Reading one extra byte detects growth without unbounded allocation.
            with os.fdopen(fd, "rb", closefd=False) as file:
                data = file.read(info.st_size + 1)
            if len(data) != info.st_size:
                raise CacheReadError("DWD cache file size changed during reading.")
            return data

    def _read_product(
        self,
        product: Product,
        valid_from: datetime,
        include_metadata: bool = True,
    ) -> FetchResult:
        """Read one stored DWD file."""

        entry = self._get_interval_index(
            product,
        ).get(
            valid_from,
        )

        if entry is None:
            raise FileNotFoundError(
                f"No stored file for {product.key} at {valid_from}."
            )

        file_path, valid_until = entry
        data = self._read_bounded(file_path, product_size_limit(product))

        return self._build_cached_result(
            product,
            valid_from,
            valid_until,
            data,
            self._read_metadata(product.key, file_path, data) if include_metadata else ProductMetadata(),
        )

    def _forecast_intervals(self, product: Product) -> list[tuple[datetime, datetime, str]]:
        """Keep distinct horizons with the same start, newest possible run first."""
        limit = datetime.now(UTC) + RUN_CLOCK_TOLERANCE + timedelta(hours=2)
        return sorted(
            (
                (start, end, path.name)
                for path, start, end in self._iter_product_files(product, skip_invalid=True)
                if end <= limit and end - start >= product.interval
            ),
            reverse=True,
        )

    async def async_forecast_intervals(self, product: Product) -> list[tuple[datetime, datetime, str]]:
        """List candidates without opening their payloads."""
        return await self._hass.async_add_executor_job(self._forecast_intervals, product)

    async def async_read_forecast(
        self, product: Product, start: datetime, end: datetime, filename: str,
    ) -> FetchResult:
        """Read an exact candidate, including only revision-bound validators."""
        path = self.get_product_directory(product.key) / Path(filename).name
        return await self._hass.async_add_executor_job(self._read_interval, product, start, end, path)

    def _read_interval(self, product: Product, start: datetime, end: datetime, path: Path) -> FetchResult:
        data = self._read_bounded(path, product_size_limit(product))
        bound = self._bound_metadata(product.key, path, data)
        result = self._build_cached_result(product, start, end, data, bound or ProductMetadata())
        result.revision_bound = bound is not None
        return result

    def _latest_product_entry(
        self, product: Product,
    ) -> tuple[datetime, tuple[Path, datetime]]:
        """Identify the first eligible candidate without reading its payload."""
        if product in (RS, RV):
            intervals = self._forecast_intervals(product)
            if not intervals:
                raise FileNotFoundError(f"No stored file for {product.key}")
            start, end, filename = intervals[0]
            return start, (self.get_product_directory(product.key) / filename, end)

        latest_end = datetime.now(UTC) + RUN_CLOCK_TOLERANCE
        candidates = [item for item in self._get_interval_index(product).items() if item[1][1] <= latest_end]
        if not candidates:
            raise FileNotFoundError(
                f"No stored file for {product.key}"
            )

        return max(candidates, key=lambda item: item[1][1])

    def _read_latest_product(self, product: Product) -> FetchResult:
        """Read the newest stored DWD file and only its matching validators."""
        valid_from, (file_path, valid_until) = self._latest_product_entry(product)
        return self._read_interval(product, valid_from, valid_until, file_path)

    def _read_metadata(
        self,
        product_key: str,
        file_path: Path | None = None,
        payload: bytes | None = None,
    ) -> ProductMetadata:
        """Return validators only for the exact cached file revision."""

        return self._bound_metadata(product_key, file_path, payload) or ProductMetadata()

    def _bound_metadata(
        self,
        product_key: str,
        file_path: Path | None,
        payload: bytes | None,
    ) -> ProductMetadata | None:
        """Distinguish a verified revision without validators from an unbound file."""
        metadata_path = self._get_metadata_path(
            product_key,
        )

        try:

            data = json.loads(
                self._read_bounded(metadata_path, _MAX_METADATA_BYTES).decode("utf-8"),
            )

        except FileNotFoundError:
            return None

        except (
            OSError,
            UnicodeError,
            ValueError,
            RecursionError,
        ):

            _LOGGER.warning(
                "Storage[%s]: invalid metadata.json, ignoring file",
                product_key,
            )

            return None

        if not isinstance(
            data,
            dict,
        ):

            _LOGGER.warning(
                "Storage[%s]: invalid metadata.json structure, ignoring file",
                product_key,
            )

            return None

        etag = data.get(
            "etag",
        )

        last_modified = data.get(
            "last_modified",
        )

        metadata = validated_metadata(etag, last_modified)
        if metadata.etag != etag or metadata.last_modified != last_modified:

            _LOGGER.warning(
                "Storage[%s]: invalid metadata.json values, ignoring file",
                product_key,
            )

            return None

        filename = data.get("filename")
        digest = data.get("sha256")
        # Old metadata has no revision binding. Keep the archive but fetch
        # unconditionally until a new accepted representation is stored.
        if not isinstance(filename, str) or not isinstance(digest, str):
            return None
        if len(digest) != 64 or any(char not in "0123456789abcdef" for char in digest):
            return None
        if file_path is None:
            product = _PRODUCTS.get(product_key)
            if product is None:
                return None
            try:
                _, (file_path, _) = self._latest_product_entry(product)
                if filename != file_path.name:
                    return None
                payload = self._read_bounded(file_path, product_size_limit(product))
            except OSError:
                # Missing or unreadable local data must not suppress a download.
                return None
        if payload is None or filename != file_path.name or sha256(payload).hexdigest() != digest:
            return None
        return metadata

    def _write_metadata(
        self,
        product_key: str,
        metadata: ProductMetadata,
        file_path: Path,
        payload: bytes,
    ) -> None:
        """Write validators bound to the exact bytes just published."""

        directory = self._ensure_product_directory(
            product_key,
        )

        metadata_path = (
            directory
            / _METADATA_FILENAME
        )

        metadata = validated_metadata(metadata.etag, metadata.last_modified)
        content = json.dumps(
            {
                "filename": file_path.name,
                "sha256": sha256(payload).hexdigest(),
                "etag": metadata.etag,
                "last_modified": metadata.last_modified,
            },
            indent=2,
            sort_keys=True,
        )

        self._atomic_write(metadata_path, content.encode("utf-8"))

    @staticmethod
    def _require_regular_target(directory: int, name: str) -> None:
        """Reject unsafe destinations without opening or following them."""
        info = os.stat(name, dir_fd=directory, follow_symlinks=False)
        if not stat.S_ISREG(info.st_mode):
            raise OSError(f"Expected a regular DWD cache file: {name}")

    def _atomic_write(self, path: Path, data: bytes, *, overwrite: bool = True) -> bool:
        """Return False only when preserving an existing regular file."""
        with self._write_lock, self._open_directory(path.parent) as directory:
            if not overwrite:
                try:
                    self._require_regular_target(directory, path.name)
                except FileNotFoundError:
                    pass
                else:
                    return False

            temporary = f".dwd-{secrets.token_hex(16)}.tmp"
            fd = os.open(
                temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600, dir_fd=directory,
            )
            try:
                with os.fdopen(fd, "wb", closefd=False) as file:
                    file.write(data)
                    file.flush()
                    os.fsync(fd)
                if not os.path.samestat(
                    os.fstat(fd),
                    os.stat(temporary, dir_fd=directory, follow_symlinks=False),
                ):
                    raise OSError("DWD cache temporary file was replaced.")
                if overwrite:
                    os.replace(temporary, path.name, src_dir_fd=directory, dst_dir_fd=directory)
                else:
                    try:
                        _publish_history(directory, temporary, path.name)
                    except FileExistsError:
                        # The name appeared after the initial check.
                        self._require_regular_target(directory, path.name)
                        return False
            finally:
                os.close(fd)
                try:
                    os.unlink(temporary, dir_fd=directory)
                except FileNotFoundError:
                    pass
            os.fsync(directory)
            return True

    def _unlink_cached_file(self, path: Path) -> None:
        """Remove an archive name without following directory or file links."""
        try:
            with self._open_directory(path.parent) as directory:
                try:
                    os.unlink(path.name, dir_fd=directory)
                except OSError as err:
                    if err.errno in (errno.EPERM, errno.EACCES, errno.EBUSY):
                        raise _BlockedEntry(err.errno, "Archive entry blocked") from err
                    raise
                os.fsync(directory)
        except FileNotFoundError:
            # Missing names and already removed parent directories are harmless.
            return

    def _build_cached_result(
        self,
        product: Product,
        valid_from: datetime,
        valid_until: datetime,
        data: bytes,
        metadata: ProductMetadata,
    ) -> FetchResult:
        """Build a FetchResult from cached product data."""

        return FetchResult(
            product=product,
            downloaded=False,
            timestamp=None,
            valid_from=valid_from,
            valid_until=valid_until,
            data=data,
            metadata=metadata,
        )

    def _delete_old_files(
        self,
        product: Product,
        cutoff: datetime,
    ) -> None:
        """Delete all products older than the cutoff timestamp."""

        # Stored filenames encode validity to the minute. Keep the cutoff frame.
        cutoff = cutoff.replace(second=0, microsecond=0)
        deleted = 0
        attempted = False
        blocked: _BlockedEntry | None = None

        try:

            for (
                file_path,
                valid_from,
                valid_until,
            ) in self._iter_product_files(
                product,
                skip_invalid=True,
            ):

                if valid_until < cutoff:

                    _LOGGER.debug(
                        "Storage[%s]: deleting interval (%s -> %s), cutoff=%s",
                        product.key,
                        valid_from,
                        valid_until,
                        cutoff,
                    )

                    attempted = True
                    try:
                        self._unlink_cached_file(file_path)
                    except _BlockedEntry as err:
                        # Keep a single error for the normal diagnostic and retry path.
                        blocked = err
                        continue

                    deleted += 1

        finally:

            if attempted:
                self._invalidate_file_cache(
                    product.key,
                )

        if blocked is not None:
            raise blocked

        _LOGGER.debug(
            "Storage[%s]: prune finished, deleted=%d",
            product.key,
            deleted,
        )
