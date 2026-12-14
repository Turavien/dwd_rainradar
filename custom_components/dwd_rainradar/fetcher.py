"""Fetcher for DWD products."""

from __future__ import annotations

from io import BytesIO
import logging
import re

from datetime import (
    UTC,
    datetime,
    timedelta,
)

from aiohttp import (
    ClientError,
    ClientPayloadError,
    ClientResponse,
    ClientSession,
)

from .const import (
    DOWNLOAD_TIMEOUT,
)
from .directory import (
    DirectoryParser,
)
from .http_metadata import validated_metadata
from .limits import MAX_DIRECTORY_BYTES, product_size_limit
from .metrics import Metrics
from .models import (
    FetchResult,
    ProductMetadata,
    RemoteProduct,
)
from .products import (
    HYMEC,
    RS,
    RV,
    RW,
    Product,
)

_LOGGER = logging.getLogger(__name__)

_FAST_RETRY_INTERVAL = timedelta(
    seconds=30,
)
_FAST_RETRY_WINDOW = timedelta(
    minutes=5,
)
_SLOW_RETRY_INTERVAL = timedelta(
    minutes=2,
)


# Only the predefined DWD products may initiate network requests.
_TRUSTED_PRODUCTS = (RW, RS, RV, HYMEC)

# Historical filenames must match the DWD publication naming scheme.
_HISTORICAL_FILENAMES = {
    RW.key: (
        r"raa01-rw_10000-([0-9]{10})-dwd---bin\.hdf5",
        "%y%m%d%H%M",
    ),
    RS.key: (
        r"composite_rs_([0-9]{8}_[0-9]{4})\.tar",
        "%Y%m%d_%H%M",
    ),
    RV.key: (
        r"composite_rv_([0-9]{8}_[0-9]{4})\.tar",
        "%Y%m%d_%H%M",
    ),
}


_READ_CHUNK_BYTES = 64 * 1024


async def _async_read_limited(
    response: ClientResponse,
    limit: int,
) -> bytes:
    """Read an uncompressed HTTP body without exceeding its size limit."""

    encodings = response.headers.getall("Content-Encoding", [])

    if encodings and [
        encoding.strip().lower()
        for encoding in encodings
    ] != ["identity"]:
        raise ClientPayloadError(
            "Unexpected DWD HTTP content encoding."
        )

    declared_size = response.content_length

    if declared_size is not None and declared_size > limit:
        raise ClientPayloadError(
            f"DWD response exceeds size limit of {limit} bytes."
        )

    with BytesIO() as data:
        async for chunk in response.content.iter_chunked(_READ_CHUNK_BYTES):
            if data.tell() + len(chunk) > limit:
                raise ClientPayloadError(
                    f"DWD response exceeds size limit of {limit} bytes."
                )
            data.write(chunk)

        return data.getvalue()


def _trusted_directory(product: Product) -> str:
    """Return the directory of a predefined official DWD product."""
    if product not in _TRUSTED_PRODUCTS:
        raise ValueError("Untrusted DWD product definition.")

    return product.directory_url()


def _as_utc(
    timestamp: datetime,
) -> datetime:
    """Return one timestamp as timezone-aware UTC."""

    if timestamp.tzinfo is None:
        return timestamp.replace(
            tzinfo=UTC,
        )

    return timestamp.astimezone(
        UTC,
    )


def _remote_check_due(
    product: Product,
    latest_product_timestamp: datetime | None,
    last_remote_check: datetime | None,
    now: datetime,
) -> bool:
    """Return whether the DWD product should be checked remotely."""

    now = _as_utc(
        now,
    )

    retry_interval = _FAST_RETRY_INTERVAL

    if latest_product_timestamp is not None:
        latest_product_timestamp = _as_utc(
            latest_product_timestamp,
        )

        if latest_product_timestamp <= now:

            next_product_timestamp = (
                latest_product_timestamp
                + product.publication_interval
            )

            expected_publication = (
                next_product_timestamp
                + product.publication_delay
            )

            if now < expected_publication:
                return False

            if (
                now
                >= expected_publication
                + _FAST_RETRY_WINDOW
            ):
                retry_interval = (
                    _SLOW_RETRY_INTERVAL
                )

    if last_remote_check is None:
        return True

    last_remote_check = _as_utc(
        last_remote_check,
    )

    if last_remote_check > now:
        return True

    return (
        now
        >= last_remote_check
        + retry_interval
    )


class Fetcher:
    """Fetch DWD product files."""

    def __init__(
        self,
        session: ClientSession,
        metrics: Metrics | None = None,
    ) -> None:
        """Initialize the fetcher."""

        self._metrics = metrics if metrics is not None else Metrics()
        self._session = session

        self._directory_cache: dict[
            str,
            tuple[
                datetime,
                str,
            ]
        ] = {}

        self._last_remote_checks: dict[
            str,
            datetime,
        ] = {}

    def _build_headers(
        self,
        metadata: ProductMetadata | None,
    ) -> dict[str, str]:
        """Build HTTP headers for one request."""

        headers: dict[str, str] = {}

        if metadata is None:
            return headers

        metadata = validated_metadata(metadata.etag, metadata.last_modified)
        if metadata.etag:
            headers["If-None-Match"] = metadata.etag

        if metadata.last_modified:
            headers["If-Modified-Since"] = metadata.last_modified

        return headers

    def _parse_remote_timestamp(
        self,
        product: Product,
        filename: str,
    ) -> datetime:
        """Validate a historical filename and extract its UTC timestamp."""

        specification = _HISTORICAL_FILENAMES.get(product.key)

        if specification is not None:
            pattern, date_format = specification
            match = re.fullmatch(pattern, filename)

            if match is not None:
                return datetime.strptime(
                    match.group(1),
                    date_format,
                ).replace(tzinfo=UTC)

        raise ValueError(
            "Unable to parse timestamp from DWD filename."
        )

    async def _async_download(
        self,
        product: Product,
        url: str,
        metadata: ProductMetadata | None = None,
    ) -> FetchResult:
        """Download one DWD product."""

        prefix = f"{_trusted_directory(product)}/"

        if not url.startswith(prefix):
            raise ValueError("Unexpected DWD download URL.")

        filename = url[len(prefix):]

        if filename != product.latest_filename:
            self._parse_remote_timestamp(product, filename)

        conditional_headers = self._build_headers(metadata)
        async with self._session.get(
            url,
            headers={
                "Accept-Encoding": "identity",
                **conditional_headers,
            },
            timeout=DOWNLOAD_TIMEOUT,
            ssl=True,
            allow_redirects=False,
            auto_decompress=False,
        ) as response:

            if response.status not in (
                200,
                304,
            ):
                response.raise_for_status()
                raise ValueError(f"Unexpected DWD HTTP status {response.status}")

            data: bytes | None = None

            if response.status == 200:
                data = await _async_read_limited(
                    response,
                    product_size_limit(product),
                )

            if response.status == 304:
                if not conditional_headers:
                    raise ClientPayloadError("Unexpected DWD HTTP 304 without conditional request.")
                # Keep only validators actually sent for the accepted representation.
                response_metadata = ProductMetadata(
                    etag=conditional_headers.get("If-None-Match"),
                    last_modified=conditional_headers.get("If-Modified-Since"),
                )
            else:
                response_metadata = validated_metadata(
                    response.headers.get("ETag"), response.headers.get("Last-Modified"),
                )

            return FetchResult(
                product=product,
                downloaded=response.status == 200,
                timestamp=None,
                data=data,
                metadata=response_metadata,
            )

    async def async_download(
        self,
        product: Product,
        metadata: ProductMetadata | None = None,
        latest_product_timestamp: datetime | None = None,
        *,
        force: bool = False,
    ) -> FetchResult:
        """Download the latest product when a newer one can be expected."""

        now = datetime.now(
            UTC,
        )

        if (
            not force
            and not _remote_check_due(
                product,
                latest_product_timestamp,
                self._last_remote_checks.get(
                    product.key,
                ),
                now,
            )
        ):
            return FetchResult(
                product=product,
                downloaded=False,
                remote_checked=False,
                timestamp=None,
                metadata=(
                    metadata
                    if metadata is not None
                    else ProductMetadata()
                ),
            )

        self._last_remote_checks[
            product.key
        ] = now

        try:
            with self._metrics.measure(f"{product.key}.download") as operation:
                result = await self._async_download(product=product, url=product.download_url(), metadata=metadata)
                if result.data is not None:
                    operation.last_payload_bytes = len(result.data)
                return result
        except (ClientError, OSError):
            # A slow timeout must not make the next location retry immediately.
            self._last_remote_checks[product.key] = datetime.now(UTC)
            raise

    async def async_check_connection(
        self,
    ) -> None:
        """Check whether the DWD radar service is reachable."""

        async with self._session.get(
            f"{RV.directory_url()}/",
            headers={"Accept-Encoding": "identity"},
            timeout=DOWNLOAD_TIMEOUT,
            ssl=True,
            allow_redirects=False,
            auto_decompress=False,
        ) as response:
            response.raise_for_status()

            if response.status != 200:
                raise ClientError(
                    f"Unexpected DWD directory HTTP status {response.status}"
                )

            await _async_read_limited(
                response,
                MAX_DIRECTORY_BYTES,
            )

    async def async_list_remote_products(
        self,
        product: Product,
        since: datetime,
    ) -> list[RemoteProduct]:
        """Return all products available on the DWD server since a given time."""

        directory = _trusted_directory(product)

        since = _as_utc(
            since,
        )

        now = datetime.now(
            UTC,
        )

        cached = self._directory_cache.get(
            product.key,
        )

        if (
            cached is not None
            and (
                now - cached[0]
            ).total_seconds() < 60
        ):

            listing = cached[1]

        else:

            async with self._session.get(
                f"{directory}/",
                headers={"Accept-Encoding": "identity"},
                timeout=DOWNLOAD_TIMEOUT,
                ssl=True,
                allow_redirects=False,
                auto_decompress=False,
            ) as response:

                response.raise_for_status()

                if response.status != 200:
                    raise ClientError(
                        f"Unexpected DWD directory HTTP status {response.status}"
                    )

                listing = (
                    await _async_read_limited(
                        response,
                        MAX_DIRECTORY_BYTES,
                    )
                ).decode("utf-8", errors="replace")

            self._directory_cache[
                product.key
            ] = (
                now,
                listing,
            )

        remote_products: list[
            RemoteProduct
        ] = []

        for filename in DirectoryParser.parse(
            listing,
        ):

            if filename == product.latest_filename:
                continue

            if not filename.endswith(
                f".{product.file_extension}",
            ):
                continue

            try:
                timestamp = self._parse_remote_timestamp(
                    product,
                    filename,
                )

            except ValueError:

                _LOGGER.warning(
                    "Ignoring unexpected %s filename: %r",
                    product.key,
                    filename[:160],
                )

                continue

            if timestamp < since:
                continue

            remote_products.append(
                RemoteProduct(
                    product=product,
                    filename=filename,
                    timestamp=timestamp,
                ),
            )

        remote_products.sort(
            key=lambda remote_product: (
                remote_product.timestamp,
            ),
        )

        return remote_products

    async def async_download_remote(
        self,
        remote_product: RemoteProduct,
    ) -> FetchResult:
        """Download one specific product from the DWD server."""

        result = await self._async_download(
            product=remote_product.product,
            url=(
                f"{remote_product.product.directory_url()}/"
                f"{remote_product.filename}"
            ),
        )

        result.timestamp = remote_product.timestamp

        result.valid_until = (
            remote_product.timestamp
        )

        result.valid_from = (
            remote_product.timestamp
            - remote_product.product.interval
        )

        return result

