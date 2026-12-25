"""Exercise bounded reads through a real local aiohttp connection."""

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from aiohttp import ClientPayloadError, ClientSession, ClientTimeout, web
import pytest
from pytest_socket import socket_allow_hosts

from custom_components.dwd_rainradar.fetcher import _async_read_limited


@pytest.fixture(autouse=True)
def _loopback_sockets(socket_enabled: None) -> None:
    """Use the test framework's socket fixture and permit only IPv4 loopback."""
    socket_allow_hosts(["127.0.0.1"])


@asynccontextmanager
async def _server(
    handler: Callable[[web.Request], Awaitable[web.StreamResponse]],
) -> AsyncIterator[str]:
    app = web.Application()
    app.router.add_get("/radar", handler)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        site = web.TCPSite(runner, "127.0.0.1", 0)
        await site.start()
        port = runner.addresses[0][1]
        yield f"http://127.0.0.1:{port}/radar"
    finally:
        await runner.cleanup()


@pytest.mark.parametrize("chunked", [False, True])
@pytest.mark.parametrize("payload", [b"", b"radar" * 26215], ids=["empty", "multi_chunk"])
async def test_real_http_exact_limit(chunked: bool, payload: bytes) -> None:
    async def handler(request: web.Request) -> web.StreamResponse:
        if not chunked:
            return web.Response(body=payload)
        response = web.StreamResponse()
        response.enable_chunked_encoding()
        await response.prepare(request)
        for start in range(0, len(payload), 16384):
            await response.write(payload[start:start + 16384])
        await response.write_eof()
        return response

    async with _server(handler) as url, ClientSession(timeout=ClientTimeout(total=10)) as session:
        async with session.get(url, auto_decompress=False) as response:
            assert (response.content_length is None) == chunked
            result = await _async_read_limited(response, len(payload))
    assert type(result) is bytes
    assert result == payload


@pytest.mark.parametrize("chunked", [False, True])
async def test_real_http_oversize(chunked: bool) -> None:
    async def handler(request: web.Request) -> web.StreamResponse:
        if not chunked:
            return web.Response(body=b"12345")
        response = web.StreamResponse()
        response.enable_chunked_encoding()
        await response.prepare(request)
        await response.write(b"12345")
        await response.write_eof()
        return response

    async with _server(handler) as url, ClientSession(timeout=ClientTimeout(total=10)) as session:
        async with session.get(url, auto_decompress=False) as response:
            with pytest.raises(ClientPayloadError, match="exceeds size limit"):
                await _async_read_limited(response, 4)


async def test_real_http_content_encoding() -> None:
    async def handler(request: web.Request) -> web.StreamResponse:
        return web.Response(body=b"encoded", headers={"Content-Encoding": "gzip"})

    async with _server(handler) as url, ClientSession(timeout=ClientTimeout(total=10)) as session:
        async with session.get(url, auto_decompress=False) as response:
            with pytest.raises(ClientPayloadError, match="content encoding"):
                await _async_read_limited(response, 64)


async def test_real_http_truncated_body() -> None:
    async def handler(request: web.Request) -> web.StreamResponse:
        response = web.StreamResponse(headers={"Content-Length": "1024"})
        await response.prepare(request)
        await response.write(b"incomplete")
        transport = request.transport
        assert transport is not None
        transport.close()
        return response

    async with _server(handler) as url, ClientSession(timeout=ClientTimeout(total=10)) as session:
        async with session.get(url, auto_decompress=False) as response:
            with pytest.raises(ClientPayloadError):
                await _async_read_limited(response, 1024)
