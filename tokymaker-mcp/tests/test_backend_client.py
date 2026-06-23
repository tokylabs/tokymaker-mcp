"""Phase 6b — BackendClient unit tests using httpx MockTransport."""

from __future__ import annotations

import asyncio
import time

import httpx
import pytest

from tokymaker_mcp.backend.circuit_breaker import CircuitBreaker, CircuitOpenError
from tokymaker_mcp.backend.client import BackendClient, BackendError
from tokymaker_mcp.backend.url_safety import encoded_url_length, preflight_url_length


# ---------------------------------------------------------------------------
# url_safety
# ---------------------------------------------------------------------------


def test_encoded_url_length_grows_with_source():
    short = encoded_url_length("https://x", "void setup(){}")
    long = encoded_url_length("https://x", "x" * 10000)
    assert long > short


def test_preflight_raises_when_too_long():
    with pytest.raises(ValueError):
        preflight_url_length("https://create.dev.tokylabs.com", "x" * 20000, safety_limit_bytes=7800)


def test_preflight_ok_when_short():
    n = preflight_url_length("https://create.dev.tokylabs.com", "tiny", safety_limit_bytes=7800)
    assert n > 0


# ---------------------------------------------------------------------------
# CircuitBreaker
# ---------------------------------------------------------------------------


def test_circuit_breaker_trips_after_threshold():
    cb = CircuitBreaker(threshold=3, trip_seconds=10)
    for _ in range(3):
        cb.on_failure()
    assert cb.is_open()
    with pytest.raises(CircuitOpenError):
        cb.ensure_closed()


def test_circuit_breaker_resets_on_success():
    cb = CircuitBreaker(threshold=3)
    cb.on_failure()
    cb.on_failure()
    cb.on_success()
    assert cb.failures == 0


def test_circuit_breaker_recovers_after_trip_window():
    cb = CircuitBreaker(threshold=1, trip_seconds=0.01)
    cb.on_failure()
    assert cb.is_open()
    time.sleep(0.02)
    assert not cb.is_open()


# ---------------------------------------------------------------------------
# BackendClient
# ---------------------------------------------------------------------------


def _make_client(handler, **kwargs):
    transport = httpx.MockTransport(handler)
    return BackendClient(
        base_url="https://create.dev.tokylabs.com",
        sendcode_timeout_s=0.5,
        gethex_timeout_s=0.5,
        retry_backoff_seconds=(0.0, 0.0),
        transport=transport,
        **kwargs,
    )


def test_compile_happy_path():
    counter = {"send": 0, "get": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if "sendCode" in request.url.path:
            counter["send"] += 1
            return httpx.Response(200, text="abc123token")
        if "getHex" in request.url.path:
            counter["get"] += 1
            return httpx.Response(200, content=b"\x01\x02patchbin")
        return httpx.Response(404)

    client = _make_client(handler)
    result = asyncio.run(client.compile("void setup(){}"))
    assert result.token == "abc123token"
    assert result.patch_bin == b"\x01\x02patchbin"
    assert counter["send"] == 1
    assert counter["get"] == 1


def test_compile_url_too_long():
    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover
        return httpx.Response(200, text="x")

    client = _make_client(handler)
    with pytest.raises(BackendError) as exc:
        asyncio.run(client.compile("X" * 12000))
    assert exc.value.code == "url_too_long"


def test_compile_201_is_error_sentinel():
    def handler(request):
        return httpx.Response(201)

    client = _make_client(handler)
    with pytest.raises(BackendError) as exc:
        asyncio.run(client.compile("tiny"))
    assert exc.value.code == "compile_failed"


def test_compile_5xx_retries_then_fails():
    calls = {"n": 0}

    def handler(request):
        calls["n"] += 1
        return httpx.Response(503)

    client = _make_client(handler)
    with pytest.raises(BackendError):
        asyncio.run(client.compile("tiny"))
    # 1 initial + 2 retries
    assert calls["n"] == 3


def test_compile_5xx_then_200_succeeds():
    state = {"n": 0}

    def handler(request):
        if "sendCode" in request.url.path:
            state["n"] += 1
            if state["n"] == 1:
                return httpx.Response(503)
            return httpx.Response(200, text="tok")
        return httpx.Response(200, content=b"bin")

    client = _make_client(handler)
    r = asyncio.run(client.compile("tiny"))
    assert r.token == "tok"


def test_compile_circuit_breaker_open():
    def handler(request):  # pragma: no cover
        return httpx.Response(200, text="tok")

    client = _make_client(handler)
    # Manually trip the breaker.
    for _ in range(5):
        client.breaker.on_failure()
    with pytest.raises(CircuitOpenError):
        asyncio.run(client.compile("tiny"))


def test_compile_gethex_failure_codes():
    def handler(request):
        if "sendCode" in request.url.path:
            return httpx.Response(200, text="tok")
        return httpx.Response(404)

    client = _make_client(handler)
    with pytest.raises(BackendError) as exc:
        asyncio.run(client.compile("tiny"))
    assert exc.value.code == "compile_succeeded_download_failed"


def test_compile_connect_error_translated():
    def handler(request):
        raise httpx.ConnectError("nope")

    client = _make_client(handler)
    with pytest.raises(BackendError) as exc:
        asyncio.run(client.compile("tiny"))
    assert exc.value.code == "backend_connection_refused"
