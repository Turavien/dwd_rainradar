"""Test DWD Rain Radar network fetch paths."""

from dataclasses import replace
from datetime import (
    UTC,
    datetime,
    timedelta,
)
from threading import get_ident
from unittest.mock import AsyncMock

from aiohttp import ClientError, ClientPayloadError
from multidict import CIMultiDict
import pytest

from custom_components.dwd_rainradar.const import DOWNLOAD_TIMEOUT
from custom_components.dwd_rainradar.fetcher import (
    Fetcher,
    _async_read_limited,
)
from custom_components.dwd_rainradar.limits import product_size_limit
from custom_components.dwd_rainradar.models import (
    FetchResult,
    ProductMetadata,
    RemoteProduct,
)
from custom_components.dwd_rainradar.products import (
    HYMEC,
    RS,
    RV,
    RW,
)


class _FakeResponse:
    """Minimal async HTTP response used by fetcher tests."""

    def __init__(
        self,
        *,
        status: int = 200,
        data: bytes = b"",
        text: str = "",
        headers: dict[str, str] | None = None,
        error: Exception | None = None,
    ) -> None:
        """Initialize the fake response."""

        self.status = status
        self.headers = CIMultiDict(headers or {})
        self._data = data or text.encode("utf-8")
        self._error = error

        self.content = self
        self.raise_calls = 0
        self.read_calls = 0
        self.chunk_count = 0

    async def __aenter__(
        self,
    ):
        """Enter the asynchronous context manager."""

        return self

    async def __aexit__(
        self,
        exc_type,
        exc,
        traceback,
    ) -> bool:
        """Exit the asynchronous context manager."""

        return False

    def raise_for_status(
        self,
    ) -> None:
        """Raise the configured HTTP error."""

        self.raise_calls += 1

        if self._error is not None:
            raise self._error

    @property
    def content_length(self) -> int | None:
        """Return the declared HTTP content length."""
        value = self.headers.get("Content-Length")
        return int(value) if value is not None else None

    async def iter_chunked(self, size: int):
        """Yield bounded chunks of the response body."""
        self.read_calls += 1

        for offset in range(0, len(self._data), size):
            self.chunk_count += 1
            yield self._data[offset:offset + size]


class _FakeSession:
    """Minimal queued aiohttp client session."""

    def __init__(
        self,
        *responses: _FakeResponse,
    ) -> None:
        """Initialize the fake session."""

        self._responses = list(
            responses,
        )

        self.calls: list[
            tuple[
                str,
                dict[str, object],
            ]
        ] = []

    def get(
        self,
        url: str,
        **kwargs,
    ) -> _FakeResponse:
        """Return the next queued response."""

        self.calls.append(
            (
                url,
                kwargs,
            )
        )

        return self._responses.pop(
            0,
        )


def _fetcher(
    session: _FakeSession,
) -> Fetcher:
    """Create a fetcher with a fake session."""

    return Fetcher(session)


def test_build_headers() -> None:
    """Test conditional request headers."""

    fetcher = object.__new__(
        Fetcher,
    )

    assert fetcher._build_headers(
        None,
    ) == {}

    assert fetcher._build_headers(
        ProductMetadata(
            etag='"etag"',
            last_modified="Sat, 29 Aug 2026 14:35:42 GMT",
        )
    ) == {
        "If-None-Match": '"etag"',
        "If-Modified-Since": "Sat, 29 Aug 2026 14:35:42 GMT",
    }


def test_parse_remote_timestamps() -> None:
    """Test historical RW and RS filename timestamps."""

    fetcher = object.__new__(
        Fetcher,
    )

    assert fetcher._parse_remote_timestamp(
        RW,
        "raa01-rw_10000-2608291410-dwd---bin.hdf5",
    ) == datetime(
        2026,
        8,
        29,
        14,
        10,
        tzinfo=UTC,
    )

    assert fetcher._parse_remote_timestamp(
        RS,
        "composite_rs_20260829_1410.tar",
    ) == datetime(
        2026,
        8,
        29,
        14,
        10,
        tzinfo=UTC,
    )


@pytest.mark.parametrize(
    ("product", "filename"),
    (
        (
            RW,
            "rw_invalid.hdf5",
        ),
        (
            RS,
            "broken.tar",
        ),
        (
            RS,
            "composite_rs_invalid_1410.tar",
        ),
    ),
)
def test_parse_remote_timestamp_rejects_malformed_names(
    product,
    filename: str,
) -> None:
    """Test malformed filenames consistently raise ValueError."""

    fetcher = object.__new__(
        Fetcher,
    )

    with pytest.raises(
        ValueError,
        match="Unable to parse timestamp",
    ):
        fetcher._parse_remote_timestamp(
            product,
            filename,
        )


async def test_async_download_200_uses_conditional_headers() -> None:
    """Test a changed product is downloaded with conditional headers."""

    response = _FakeResponse(
        status=200,
        data=b"new-product",
        headers={
            "ETag": '"new-etag"',
            "Last-Modified": "Sat, 29 Aug 2026 14:35:42 GMT",
        },
    )

    session = _FakeSession(
        response,
    )

    fetcher = _fetcher(
        session,
    )

    old_metadata = ProductMetadata(
        etag='"old-etag"',
        last_modified="Sat, 29 Aug 2026 14:25:33 GMT",
    )

    result = await fetcher._async_download(
        RW,
        RW.download_url(),
        old_metadata,
    )

    assert result.downloaded is True
    assert result.data == b"new-product"

    assert result.metadata == ProductMetadata(
        etag='"new-etag"',
        last_modified="Sat, 29 Aug 2026 14:35:42 GMT",
    )

    assert len(
        session.calls
    ) == 1

    url, kwargs = session.calls[0]

    assert url == RW.download_url()

    assert kwargs == {
        "headers": {
            "Accept-Encoding": "identity",
            "If-None-Match": '"old-etag"',
            "If-Modified-Since": "Sat, 29 Aug 2026 14:25:33 GMT",
        },
        "timeout": DOWNLOAD_TIMEOUT,
        "ssl": True,
        "allow_redirects": False,
        "auto_decompress": False,
    }

    assert response.read_calls == 1
    assert response.raise_calls == 0


async def test_async_download_304_preserves_metadata() -> None:
    """Test an unchanged product keeps previously known HTTP metadata."""

    response = _FakeResponse(
        status=304,
    )

    session = _FakeSession(
        response,
    )

    fetcher = _fetcher(
        session,
    )

    metadata = ProductMetadata(
        etag='"etag"',
        last_modified="Sat, 29 Aug 2026 14:35:42 GMT",
    )

    result = await fetcher._async_download(
        RW,
        RW.download_url(),
        metadata,
    )

    assert result.downloaded is False
    assert result.data is None
    assert result.metadata == metadata
    assert response.read_calls == 0


async def test_async_download_error_is_propagated() -> None:
    """Test unexpected HTTP status failures propagate to the coordinator."""

    response = _FakeResponse(
        status=503,
        error=RuntimeError(
            "service unavailable"
        ),
    )

    fetcher = _fetcher(
        _FakeSession(
            response,
        )
    )

    with pytest.raises(
        RuntimeError,
        match="service unavailable",
    ):
        await fetcher._async_download(
            RW,
            RW.download_url(),
        )

    assert response.raise_calls == 1


async def test_check_connection_reads_directory() -> None:
    """Test connection checks consume the DWD directory response."""

    response = _FakeResponse(
        status=200,
        data=b"directory",
    )

    session = _FakeSession(
        response,
    )

    fetcher = _fetcher(
        session,
    )

    await fetcher.async_check_connection()

    assert session.calls[0] == (
        f"{RV.directory_url()}/",
        {
            "headers": {"Accept-Encoding": "identity"},
            "timeout": DOWNLOAD_TIMEOUT,
            "ssl": True,
            "allow_redirects": False,
            "auto_decompress": False,
        },
    )
    assert response.raise_calls == 1
    assert response.read_calls == 1


async def test_list_remote_products_filters_sorts_and_caches() -> None:
    """Test DWD directory discovery filters, sorts and caches RW products."""

    listing = """
    <a href="../">../</a>
    <a href="raa01-rw_10000-latest-dwd---bin.hdf5">latest</a>
    <a href="raa01-rw_10000-2608291300-dwd---bin.hdf5">old</a>
    <a href="raa01-rw_10000-2608291410-dwd---bin.hdf5">newer</a>
    <a href="rw_invalid.hdf5">invalid</a>
    <a href="raa01-rw_10000-2608291400-dwd---bin.hdf5">new</a>
    <a href="raa01-rw_10000-2608291420-dwd---bin.bz2">wrong type</a>
    """

    response = _FakeResponse(
        status=200,
        text=listing,
    )

    session = _FakeSession(
        response,
    )

    fetcher = _fetcher(
        session,
    )

    since = datetime(  # noqa: DTZ001 - Exercise naive input interpreted as UTC.
        2026,
        8,
        29,
        13,
        30,
    )

    products = await fetcher.async_list_remote_products(
        RW,
        since,
    )

    assert [
        product.timestamp
        for product in products
    ] == [
        datetime(
            2026,
            8,
            29,
            14,
            0,
            tzinfo=UTC,
        ),
        datetime(
            2026,
            8,
            29,
            14,
            10,
            tzinfo=UTC,
        ),
    ]

    cached_products = await fetcher.async_list_remote_products(
        RW,
        since,
    )

    assert cached_products == products

    assert len(
        session.calls
    ) == 1

    assert session.calls[0] == (
        f"{RW.directory_url()}/",
        {
            "headers": {"Accept-Encoding": "identity"},
            "timeout": DOWNLOAD_TIMEOUT,
            "ssl": True,
            "allow_redirects": False,
            "auto_decompress": False,
        },
    )
    assert response.raise_calls == 1
    assert response.read_calls == 1


async def test_download_remote_sets_historical_interval() -> None:
    """Test historical downloads receive the interval implied by filename time."""

    fetcher = object.__new__(
        Fetcher,
    )

    timestamp = datetime(
        2026,
        8,
        29,
        14,
        10,
        tzinfo=UTC,
    )

    remote_product = RemoteProduct(
        product=RW,
        timestamp=timestamp,
        filename="raa01-rw_10000-2608291410-dwd---bin.hdf5",
    )

    downloaded = FetchResult(
        product=RW,
        downloaded=True,
        timestamp=None,
        data=b"historical",
        metadata=ProductMetadata(),
    )

    fetcher._async_download = AsyncMock(
        return_value=downloaded,
    )

    result = await fetcher.async_download_remote(
        remote_product,
    )

    assert result is downloaded

    assert result.timestamp == timestamp
    assert result.valid_until == timestamp

    assert result.valid_from == (
        timestamp
        - RW.interval
    )

    fetcher._async_download.assert_awaited_once_with(
        product=RW,
        url=(
            f"{RW.directory_url()}/"
            f"{remote_product.filename}"
        ),
    )


async def test_changed_response_without_validators_clears_old_metadata():
    fetcher = _fetcher(_FakeSession(_FakeResponse(status=200, data=b"changed")))
    result = await fetcher._async_download(RW, RW.download_url(), ProductMetadata(etag='"old"'))
    assert result.downloaded and result.metadata == ProductMetadata()


@pytest.mark.parametrize("status", [204, 206])
async def test_incomplete_success_status_cannot_validate_cache(status):
    response = _FakeResponse(status=status)
    fetcher = _fetcher(_FakeSession(response))
    with pytest.raises(ValueError, match=f"HTTP status {status}"):
        await fetcher._async_download(RW, RW.download_url())


def test_build_headers_without_etag() -> None:
    """Last-Modified remains usable even if the server provides no ETag."""
    fetcher = object.__new__(Fetcher)
    modified = "Sat, 29 Aug 2026 14:35:42 GMT"

    assert fetcher._build_headers(ProductMetadata(last_modified=modified)) == {
        "If-Modified-Since": modified,
    }
    assert fetcher._build_headers(ProductMetadata()) == {}


@pytest.mark.parametrize(
    "url",
    [
        "http://opendata.dwd.de/weather/radar/radolan/rw/file.hdf5",
        "https://example.invalid/file.hdf5",
        "https://opendata.dwd.de.example.invalid/file.hdf5",
        "https://opendata.dwd.de:8443/weather/radar/radolan/rw/file.hdf5",
        "https://opendata.dwd.de@other.invalid/file.hdf5",
        RV.download_url(),
    ],
)
async def test_download_rejects_untrusted_url(url):
    """Reject unexpected destinations before making an HTTP request."""
    session = _FakeSession()
    fetcher = _fetcher(session)

    with pytest.raises(ValueError, match="Unexpected DWD download URL"):
        await fetcher._async_download(RW, url)

    assert session.calls == []


@pytest.mark.parametrize(
    "filename",
    [
        "../raa01-rw_10000-2608291410-dwd---bin.hdf5",
        "%2e%2e/raa01-rw_10000-2608291410-dwd---bin.hdf5",
        "nested/raa01-rw_10000-2608291410-dwd---bin.hdf5",
        "raa01-rw_10000-2608291410-dwd---bin.hdf5?query=1",
        "raa01-rw_10000-2608291410-dwd---bin.hdf5#fragment",
        "raa01-rw_10000-2608291410-dwd---bin.hdf5.exe",
        "raa01-sf_10000-2608291410-dwd---bin.hdf5",
        "unrelated-2608291410-dwd---bin.hdf5",
        RW.latest_filename + "?query=1",
        "raa01-rw_10000-2613991410-dwd---bin.hdf5",
    ],
)
async def test_download_rejects_unexpected_filename(filename):
    """Reject malformed filenames before making an HTTP request."""
    session = _FakeSession()
    fetcher = _fetcher(session)

    with pytest.raises(ValueError):
        await fetcher._async_download(
            RW,
            f"{RW.directory_url()}/{filename}",
        )

    assert session.calls == []


@pytest.mark.parametrize(
    ("product", "filename"),
    [
        (RW, "raa01-rw_10000-2608291410-dwd---bin.hdf5"),
        (RS, "composite_rs_20260829_1410.tar"),
        (RV, "composite_rv_20260829_1410.tar"),
    ],
)
async def test_download_accepts_official_historical_filename(
    product, filename,
):
    """Allow the official historical filenames over verified HTTPS."""
    session = _FakeSession(
        _FakeResponse(status=200, data=b"historical"),
    )
    fetcher = _fetcher(session)
    url = f"{product.directory_url()}/{filename}"

    result = await fetcher._async_download(product, url)

    assert result.data == b"historical"
    assert session.calls[0][0] == url
    assert session.calls[0][1]["ssl"] is True
    assert session.calls[0][1]["allow_redirects"] is False


async def test_download_accepts_hymec_latest():
    """Keep the original HymecNG download URL available."""
    session = _FakeSession(
        _FakeResponse(status=200, data=b"hymec"),
    )
    fetcher = _fetcher(session)

    result = await fetcher._async_download(
        HYMEC,
        HYMEC.download_url(),
    )

    assert result.data == b"hymec"


def test_rejects_unsupported_historical_product():
    """Historical HymecNG retrieval is not supported."""
    fetcher = object.__new__(Fetcher)

    with pytest.raises(ValueError, match="Unable to parse timestamp"):
        fetcher._parse_remote_timestamp(
            HYMEC,
            "composite_HymecNG_20260829_1410_000-hd5",
        )


async def test_rejects_modified_product_definition():
    """Reject a product definition with a non-DWD base URL."""
    product = replace(
        RW,
        base_url="https://example.invalid",
    )

    session = _FakeSession()
    fetcher = _fetcher(session)

    with pytest.raises(ValueError, match="Untrusted DWD product"):
        await fetcher._async_download(
            product,
            product.download_url(),
        )

    with pytest.raises(ValueError, match="Untrusted DWD product"):
        await fetcher.async_list_remote_products(
            product,
            datetime(2026, 8, 29, tzinfo=UTC),
        )

    assert session.calls == []


@pytest.mark.parametrize("status", [301, 302, 307, 308])
async def test_download_rejects_redirects(status):
    """Never consume or follow a redirected product response."""
    response = _FakeResponse(
        status=status,
        headers={"Location": "https://example.invalid/file.hdf5"},
    )
    session = _FakeSession(response)
    fetcher = _fetcher(session)

    with pytest.raises(ValueError, match="Unexpected DWD HTTP status"):
        await fetcher._async_download(RW, RW.download_url())

    assert len(session.calls) == 1
    assert session.calls[0][1]["allow_redirects"] is False
    assert response.read_calls == 0


@pytest.mark.parametrize("status", [204, 301, 302, 304, 307, 308])
async def test_connection_check_rejects_unexpected_status(status):
    """A directory must return HTTP 200 without redirects."""
    response = _FakeResponse(status=status)
    session = _FakeSession(response)
    fetcher = _fetcher(session)

    with pytest.raises(ClientError, match="Unexpected DWD directory"):
        await fetcher.async_check_connection()

    assert len(session.calls) == 1
    assert response.read_calls == 0


@pytest.mark.parametrize("status", [204, 301, 302, 304, 307, 308])
async def test_directory_listing_rejects_unexpected_status(status):
    """Do not cache redirected or incomplete directory responses."""
    response = _FakeResponse(status=status)
    session = _FakeSession(response)
    fetcher = _fetcher(session)

    with pytest.raises(ClientError, match="Unexpected DWD directory"):
        await fetcher.async_list_remote_products(
            RW,
            datetime(2026, 8, 29, tzinfo=UTC),
        )

    assert len(session.calls) == 1
    assert response.read_calls == 0
    assert fetcher._directory_cache == {}


@pytest.mark.parametrize(
    ("product", "expected"),
    [
        (RW, 16 * 1024 * 1024),
        (HYMEC, 16 * 1024 * 1024),
        (RS, 192 * 1024 * 1024),
        (RV, 192 * 1024 * 1024),
    ],
)
def test_product_payload_size_limits(product, expected):
    """Use the documented generous product-specific limits."""
    assert product_size_limit(product) == expected


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Content-Length": "8"},
        {"Content-Encoding": "identity"},
        {"Content-Encoding": "Identity"},
    ],
)
async def test_bounded_read_accepts_exact_limit(headers, monkeypatch):
    """Accept an uncompressed response exactly at its limit."""
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.fetcher._READ_CHUNK_BYTES",
        4,
    )

    response = _FakeResponse(
        data=b"12345678",
        headers=headers,
    )

    assert await _async_read_limited(response, 8) == b"12345678"
    assert response.chunk_count == 2


async def test_bounded_read_rejects_oversized_content_length():
    """Reject an oversized declared length before reading any data."""
    response = _FakeResponse(
        data=b"123456789",
        headers={"Content-Length": "9"},
    )

    with pytest.raises(ClientPayloadError, match="exceeds size limit"):
        await _async_read_limited(response, 8)

    assert response.read_calls == 0
    assert response.chunk_count == 0


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"Content-Length": "3"},
        {"Content-Length": "8"},
    ],
)
async def test_bounded_read_rejects_stream_overflow(headers, monkeypatch):
    """Enforce the actual limit independently of the declared length."""
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.fetcher._READ_CHUNK_BYTES",
        4,
    )

    response = _FakeResponse(
        data=b"1234567890123456",
        headers=headers,
    )

    with pytest.raises(ClientPayloadError, match="exceeds size limit"):
        await _async_read_limited(response, 8)

    assert response.read_calls == 1
    assert response.chunk_count == 3


@pytest.mark.parametrize(
    "encoding",
    ["gzip", "deflate", "br", "zstd", "identity, gzip", ""],
)
async def test_bounded_read_rejects_http_compression(encoding):
    """Reject unexpected HTTP content encodings before reading."""
    response = _FakeResponse(
        data=b"compressed",
        headers={"Content-Encoding": encoding},
    )

    with pytest.raises(
        ClientPayloadError,
        match="Unexpected DWD HTTP content encoding",
    ):
        await _async_read_limited(response, 100)

    assert response.read_calls == 0


async def test_bounded_read_rejects_duplicate_content_encodings():
    """Do not accept an ambiguous content encoding declaration."""
    response = _FakeResponse(
        headers={"Content-Encoding": "identity"},
    )
    response.headers.add("Content-Encoding", "gzip")

    with pytest.raises(
        ClientPayloadError,
        match="Unexpected DWD HTTP content encoding",
    ):
        await _async_read_limited(response, 100)

    assert response.read_calls == 0


async def test_product_download_enforces_payload_limit(monkeypatch):
    """Reject oversized radar products without returning HTTP validators."""
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.fetcher.product_size_limit",
        lambda product: 8,
    )

    response = _FakeResponse(
        data=b"123456789",
        headers={"ETag": '"oversized-product"'},
    )
    session = _FakeSession(response)
    fetcher = _fetcher(session)

    with pytest.raises(ClientPayloadError, match="exceeds size limit"):
        await fetcher.async_download(
            RW,
            ProductMetadata(etag='"previous-valid-product"'),
            force=True,
        )

    assert RW.key in fetcher._last_remote_checks
    assert len(session.calls) == 1
    assert session.calls[0][1]["auto_decompress"] is False
    assert session.calls[0][1]["headers"]["Accept-Encoding"] == "identity"


async def test_connection_check_enforces_directory_limit(monkeypatch):
    """Apply the directory limit even during initial connection checks."""
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.fetcher.MAX_DIRECTORY_BYTES",
        8,
    )

    response = _FakeResponse(data=b"123456789")
    fetcher = _fetcher(_FakeSession(response))

    with pytest.raises(ClientPayloadError, match="exceeds size limit"):
        await fetcher.async_check_connection()


async def test_directory_overflow_does_not_update_cache(monkeypatch):
    """Never cache an oversized or incomplete directory response."""
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.fetcher.MAX_DIRECTORY_BYTES",
        8,
    )

    response = _FakeResponse(data=b"123456789")
    fetcher = _fetcher(_FakeSession(response))

    with pytest.raises(ClientPayloadError, match="exceeds size limit"):
        await fetcher.async_list_remote_products(
            RW,
            datetime(2026, 8, 29, tzinfo=UTC),
        )

    assert fetcher._directory_cache == {}


async def test_not_modified_response_does_not_read_payload():
    """Keep normal conditional-request semantics for HTTP 304."""
    response = _FakeResponse(
        status=304,
        headers={
            "Content-Length": str(1024 * 1024 * 1024),
            "Content-Encoding": "gzip",
        },
    )

    fetcher = _fetcher(_FakeSession(response))
    metadata = ProductMetadata(etag='"previous"')

    result = await fetcher._async_download(
        RW,
        RW.download_url(),
        metadata,
    )

    assert result.downloaded is False
    assert result.data is None
    assert result.metadata == metadata
    assert response.read_calls == 0


async def test_download_metrics_preserve_last_valid_payload(monkeypatch):
    """Retain the last successful payload size after a rejected download."""
    monkeypatch.setattr(
        "custom_components.dwd_rainradar.fetcher.product_size_limit",
        lambda product: 8,
    )

    session = _FakeSession(
        _FakeResponse(
            status=200,
            data=b"12345678",
            headers={"ETag": '"valid-product"'},
        ),
        _FakeResponse(
            status=200,
            data=b"123456789",
            headers={"ETag": '"oversized-product"'},
        ),
    )
    fetcher = _fetcher(session)

    result = await fetcher.async_download(RW, force=True)

    assert result.downloaded is True
    assert result.data == b"12345678"
    assert result.metadata.etag == '"valid-product"'

    operation = fetcher._metrics.snapshot()["rw.download"]

    assert operation["calls"] == 1
    assert operation["errors"] == 0
    assert operation["last_payload_bytes"] == 8

    with pytest.raises(ClientPayloadError, match="exceeds size limit"):
        await fetcher.async_download(
            RW,
            result.metadata,
            force=True,
        )

    operation = fetcher._metrics.snapshot()["rw.download"]

    assert operation["calls"] == 2
    assert operation["errors"] == 1
    assert operation["last_error_type"] == "ClientPayloadError"
    assert operation["last_payload_bytes"] == 8
    assert result.metadata.etag == '"valid-product"'


@pytest.mark.parametrize("metadata", [None, ProductMetadata(), ProductMetadata(etag="invalid", last_modified="invalid")])
async def test_rejects_unconditional_304(metadata):
    response = _FakeResponse(status=304)
    session = _FakeSession(response)
    with pytest.raises(ClientPayloadError, match="Unexpected DWD HTTP 304"):
        await _fetcher(session)._async_download(RW, RW.download_url(), metadata)
    assert session.calls[0][1]["headers"] == {"Accept-Encoding": "identity"}
    assert response.read_calls == 0


async def test_304_keeps_only_sent_validators():
    modified = "Sun, 13 Dec 2026 21:55:38 GMT"
    response = _FakeResponse(status=304, headers={"ETag": '"different"', "Last-Modified": "invalid"})
    session = _FakeSession(response)
    result = await _fetcher(session)._async_download(
        RW, RW.download_url(), ProductMetadata(etag="invalid", last_modified=modified),
    )
    assert result.metadata == ProductMetadata(last_modified=modified)
    assert session.calls[0][1]["headers"] == {"Accept-Encoding": "identity", "If-Modified-Since": modified}
    assert response.read_calls == 0


async def test_200_discards_invalid_response_validators():
    response = _FakeResponse(data=b"new", headers={"ETag": "invalid", "Last-Modified": "invalid"})
    result = await _fetcher(_FakeSession(response))._async_download(
        RW, RW.download_url(), ProductMetadata(etag='"previous"'),
    )
    assert result.downloaded and result.data == b"new"
    assert result.metadata == ProductMetadata()


async def test_directory_parsed_once_off_event_loop(monkeypatch, caplog):
    """Reuse a unique parsed listing and aggregate malformed filename warnings."""
    from custom_components.dwd_rainradar.directory import DirectoryParser

    valid = "raa01-rw_10000-2608291400-dwd---bin.hdf5"
    links = [valid, valid, "broken.hdf5", "other.hdf5", "broken.hdf5"]
    listing = "".join(f'<a href="{name}">link</a>' for name in links)
    session = _FakeSession(_FakeResponse(text=listing), _FakeResponse(text=listing))
    fetcher = _fetcher(session)
    parse = DirectoryParser.parse
    thread_ids = []

    def record(html):
        thread_ids.append(get_ident())
        return parse(html)

    monkeypatch.setattr(DirectoryParser, "parse", record)
    since = datetime(2026, 8, 29, tzinfo=UTC)
    products = await fetcher.async_list_remote_products(RW, since)
    assert [item.filename for item in products] == [valid]
    products.clear()  # Callers cannot mutate the cached tuple.
    assert len(await fetcher.async_list_remote_products(RW, since)) == 1
    assert await fetcher.async_list_remote_products(RW, since + timedelta(days=1)) == []
    assert len(thread_ids) == 1
    assert thread_ids[0] != get_ident()
    assert len(session.calls) == 1
    assert [record.getMessage() for record in caplog.records] == [
        "Ignoring 2 unexpected rw filenames"
    ]

    cached_at, entries = fetcher._directory_cache[RW.key]
    fetcher._directory_cache[RW.key] = (cached_at - timedelta(seconds=60), entries)
    assert len(await fetcher.async_list_remote_products(RW, since)) == 1
    assert len(thread_ids) == 2
    assert len(session.calls) == 2


async def test_directory_rechecks_future_boundary_on_cache_hit(monkeypatch):
    """Use the same clock tolerance as the decoder, even for cached listings."""
    class Clock(datetime):
        current = datetime(2026, 8, 29, 14, 0, 30, tzinfo=UTC)

        @classmethod
        def now(cls, tz=None):
            return cls.current.astimezone(tz)

    monkeypatch.setattr("custom_components.dwd_rainradar.fetcher.datetime", Clock)
    timestamps = ["2608291359", "2608291402", "2608291403", "2608301400"]
    listing = "".join(
        f'<a href="raa01-rw_10000-{timestamp}-dwd---bin.hdf5">link</a>'
        for timestamp in timestamps
    )
    session = _FakeSession(_FakeResponse(text=listing))
    fetcher = _fetcher(session)
    since = Clock.current - timedelta(hours=1)
    products = await fetcher.async_list_remote_products(RW, since)
    assert [item.timestamp.minute for item in products] == [59, 2]
    Clock.current += timedelta(seconds=29)
    assert await fetcher.async_list_remote_products(RW, since) == products
    # Cross the future boundary before the cache expires.
    Clock.current += timedelta(seconds=1)
    products = await fetcher.async_list_remote_products(RW, since)
    assert [item.timestamp.minute for item in products] == [59, 2, 3]
    assert len(session.calls) == 1
