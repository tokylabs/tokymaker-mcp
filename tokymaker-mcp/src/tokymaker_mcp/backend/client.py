"""HTTP client to the Tokymaker compile backend.

Endpoints (per backend-api.md §2):

- ``GET {url}/sendCode?code=<urlencoded C++>`` → returns a hex token
  (plain text body), or 201 with empty body on backend error.
- ``GET {url}/getHex?hexa=<token>`` → returns the patch.bin bytes.

Robustness (robustness-spec §6):

- URL-length preflight at 7.8 KB (8 KB Express default with safety margin)
- Per-request timeouts (sendCode 30 s; getHex 10 s)
- 2 retries with [1, 2] s backoff for 5xx / connection errors
- Circuit breaker: 5 consecutive failures trips for 30 s
- Referer header forced so the backend picks ``back_v5`` on disk
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Optional, Sequence

import httpx

from .circuit_breaker import CircuitBreaker
from .url_safety import encoded_url_length

log = logging.getLogger(__name__)


class BackendError(RuntimeError):
    def __init__(self, code: str, message: str, *, status: int | None = None):
        super().__init__(message)
        self.code = code
        self.status = status


@dataclass
class CompileResult:
    patch_bin: bytes
    token: str
    sendcode_latency_ms: float
    gethex_latency_ms: float


@dataclass
class BackendClient:
    base_url: str = "https://create.tokylabs.com"
    referer: str = "https://create.tokylabs.com/v5/"
    sendcode_timeout_s: float = 30.0
    gethex_timeout_s: float = 10.0
    retry_backoff_seconds: Sequence[float] = (1.0, 2.0)
    url_safety_limit_bytes: int = 7800
    breaker: CircuitBreaker = field(default_factory=CircuitBreaker)
    transport: Optional[httpx.AsyncBaseTransport] = None  # injectable for tests

    def _client(self, timeout: float) -> httpx.AsyncClient:
        kwargs = {"timeout": timeout, "headers": {"Referer": self.referer}}
        if self.transport is not None:
            kwargs["transport"] = self.transport
        return httpx.AsyncClient(**kwargs)

    async def compile(self, cpp_source: str) -> CompileResult:
        """End-to-end: preflight → /sendCode → /getHex → bytes."""
        self.breaker.ensure_closed()

        # URL-length preflight (raises BackendError early).
        n = encoded_url_length(self.base_url, cpp_source)
        if n > self.url_safety_limit_bytes:
            raise BackendError(
                "url_too_long",
                f"/sendCode URL would be {n} bytes (> {self.url_safety_limit_bytes} cap).",
            )

        token, sendcode_ms = await self._sendcode(cpp_source)
        if not token:
            self.breaker.on_failure()
            raise BackendError("compile_failed", "/sendCode returned empty/201.")

        patch, gethex_ms = await self._gethex(token)
        if not patch:
            self.breaker.on_failure()
            raise BackendError(
                "compile_succeeded_download_failed",
                f"/getHex returned empty bytes for token {token}.",
            )

        self.breaker.on_success()
        return CompileResult(
            patch_bin=patch,
            token=token,
            sendcode_latency_ms=sendcode_ms,
            gethex_latency_ms=gethex_ms,
        )

    async def _sendcode(self, cpp_source: str) -> tuple[str, float]:
        url = f"{self.base_url.rstrip('/')}/sendCode"
        params = {"code": cpp_source}
        start = time.monotonic()
        async with self._client(self.sendcode_timeout_s) as client:
            resp = await self._with_retry(
                lambda: client.get(url, params=params),
                op="sendCode",
            )
        elapsed_ms = (time.monotonic() - start) * 1000.0
        if resp.status_code == 201:
            # Backend's idiosyncratic error sentinel (see backend-api.md §2.2 #1).
            raise BackendError("compile_failed", "sendCode returned 201 (backend error sentinel).", status=201)
        if 200 <= resp.status_code < 300:
            token = resp.text.strip()
            log.info(
                "backend: /sendCode ok status=%d token=%s elapsed=%.0fms size=%d",
                resp.status_code, token[:8] + "…" if len(token) > 8 else token,
                elapsed_ms, len(token),
            )
            return token, elapsed_ms
        raise BackendError(
            f"backend_{resp.status_code // 100}xx",
            f"sendCode failed status={resp.status_code}",
            status=resp.status_code,
        )

    async def _gethex(self, token: str) -> tuple[bytes, float]:
        url = f"{self.base_url.rstrip('/')}/getHex"
        params = {"hexa": token}
        start = time.monotonic()
        async with self._client(self.gethex_timeout_s) as client:
            resp = await self._with_retry(
                lambda: client.get(url, params=params),
                op="getHex",
            )
        elapsed_ms = (time.monotonic() - start) * 1000.0
        if 200 <= resp.status_code < 300:
            body = resp.content
            log.info(
                "backend: /getHex ok status=%d bytes=%d elapsed=%.0fms",
                resp.status_code, len(body), elapsed_ms,
            )
            return body, elapsed_ms
        raise BackendError(
            "compile_succeeded_download_failed",
            f"getHex failed status={resp.status_code}",
            status=resp.status_code,
        )

    async def _with_retry(self, request_fn, *, op: str):
        last_exc: Exception | None = None
        for attempt in range(len(self.retry_backoff_seconds) + 1):
            try:
                resp = await request_fn()
            except (httpx.ConnectError, httpx.ReadTimeout, httpx.RemoteProtocolError) as exc:
                last_exc = exc
                if attempt < len(self.retry_backoff_seconds):
                    backoff = self.retry_backoff_seconds[attempt]
                    log.warning(
                        "backend: %s attempt %d failed with %s; retrying in %.1fs",
                        op, attempt + 1, exc.__class__.__name__, backoff,
                    )
                    await asyncio.sleep(backoff)
                    continue
                self.breaker.on_failure()
                if isinstance(exc, httpx.ReadTimeout):
                    raise BackendError("backend_timeout", f"{op} timed out.") from exc
                if isinstance(exc, httpx.ConnectError):
                    raise BackendError(
                        "backend_connection_refused", f"{op} could not connect: {exc}."
                    ) from exc
                raise BackendError("backend_invalid_response", str(exc)) from exc

            if resp.status_code >= 500 and attempt < len(self.retry_backoff_seconds):
                backoff = self.retry_backoff_seconds[attempt]
                log.warning(
                    "backend: %s got %d; retrying in %.1fs", op, resp.status_code, backoff,
                )
                await asyncio.sleep(backoff)
                continue
            return resp

        # Should not be reachable; keep mypy/coverage happy.
        if last_exc:
            raise BackendError("backend_invalid_response", str(last_exc))
        raise BackendError("backend_invalid_response", "no response after retries")
