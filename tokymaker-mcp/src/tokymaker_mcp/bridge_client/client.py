"""HTTP wrapper around the tokymaker-bridge sidecar.

Reads its bearer token from ``~/.tokymaker-mcp/bridge.token`` (mode 0600,
written by the bridge on startup). All methods are async and translate HTTP
errors into typed exceptions from :mod:`.exceptions`.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import os
import time
from typing import Any, AsyncIterator, Optional

import httpx

from .. import paths
from ..config import load_config
from .exceptions import (
    BridgeAuthFailed,
    BridgeError,
    BridgeNotImplemented,
    BridgeTimeout,
    BridgeUnavailable,
)

log = logging.getLogger(__name__)

# Timeout policy (seconds)
T_SCAN = 10.0
T_CONNECT = 30.0
T_UPLOAD = 30.0
T_LIVE = 2.0
T_STATE = 2.0


# Health-check cache TTL
_HEALTH_TTL_S = 5.0


def token_path() -> "os.PathLike[str]":
    return paths.user_dir() / "bridge.token"


def read_token() -> str:
    p = token_path()
    if not p.exists():
        raise BridgeUnavailable(
            f"Bridge token file not found at {p}. "
            "Start the bridge from your Terminal: tokymaker-bridge"
        )
    try:
        return p.read_text(encoding="ascii").strip()
    except OSError as exc:
        raise BridgeUnavailable(f"Cannot read bridge token file: {exc!r}") from exc


def bridge_url() -> str:
    cfg = load_config()
    extra = getattr(cfg, "bridge", None) or {}
    url = extra.get("url") if isinstance(extra, dict) else None
    if url:
        return str(url).rstrip("/")
    port = 8765
    if isinstance(extra, dict):
        port = int(extra.get("port", 8765))
    return f"http://127.0.0.1:{port}"


class BridgeClient:
    """Async HTTP client to the tokymaker-bridge sidecar.

    Methods mirror the bridge endpoints. The client is safe to instantiate
    repeatedly; the underlying :class:`httpx.AsyncClient` is created lazily
    on first call and reused.
    """

    def __init__(
        self,
        url: Optional[str] = None,
        *,
        token: Optional[str] = None,
        http_client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        self._url = (url or bridge_url()).rstrip("/")
        self._token_override = token
        self._client: Optional[httpx.AsyncClient] = http_client
        self._owns_client = http_client is None
        self._healthy_until: float = 0.0

    # --------------------------------------------------------------- lifecycle

    async def aclose(self) -> None:
        if self._client is not None and self._owns_client:
            await self._client.aclose()
        self._client = None

    def _ensure_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(base_url=self._url, timeout=T_STATE)
            self._owns_client = True
        return self._client

    def _headers(self) -> dict[str, str]:
        token = self._token_override if self._token_override is not None else read_token()
        return {"Authorization": f"Bearer {token}"}

    # --------------------------------------------------------------- requests

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json: Any = None,
        params: Any = None,
        timeout: float = T_STATE,
        auth: bool = True,
    ) -> dict[str, Any]:
        client = self._ensure_client()
        headers = self._headers() if auth else {}
        try:
            r = await client.request(
                method,
                path,
                json=json,
                params=params,
                headers=headers,
                timeout=timeout,
            )
        except httpx.ConnectError as exc:
            raise BridgeUnavailable(
                f"Cannot reach the bridge at {self._url}: {exc}. "
                "Start the bridge from your Terminal: tokymaker-bridge"
            ) from exc
        except httpx.TimeoutException as exc:
            raise BridgeTimeout(f"Bridge request {method} {path} timed out: {exc}") from exc
        except httpx.HTTPError as exc:
            raise BridgeUnavailable(f"Bridge HTTP error: {exc!r}") from exc

        if r.status_code == 401:
            raise BridgeAuthFailed(
                "Bridge rejected our token (HTTP 401). The bridge may have "
                "been restarted; refresh by restarting the bridge."
            )
        if r.status_code == 501:
            try:
                body = r.json()
            except Exception:
                body = {}
            raise BridgeNotImplemented(body.get("message") or "bridge: not implemented")
        if r.status_code >= 400:
            try:
                body = r.json()
            except Exception:
                body = {"detail": r.text[:200]}
            raise BridgeError(f"Bridge HTTP {r.status_code}: {body}")

        try:
            return r.json()
        except Exception as exc:
            raise BridgeError(f"Bridge returned non-JSON body: {exc!r}") from exc

    # ----------------------------------------------------------------- health

    async def health(self) -> dict[str, Any]:
        return await self._request("GET", "/healthz", auth=False, timeout=2.0)

    async def healthy(self) -> bool:
        """Cached health probe (TTL ~5s)."""
        now = time.monotonic()
        if now < self._healthy_until:
            return True
        try:
            await self.health()
        except BridgeError:
            self._healthy_until = 0.0
            return False
        self._healthy_until = now + _HEALTH_TTL_S
        return True

    # -------------------------------------------------------- endpoint wrappers

    async def state(self) -> dict[str, Any]:
        return await self._request("GET", "/state", timeout=T_STATE)

    async def scan(self, timeout_s: float = 3.0) -> dict[str, Any]:
        return await self._request(
            "POST", "/scan", json={"timeout_s": float(timeout_s)}, timeout=T_SCAN
        )

    async def connect(self, name_or_address: Optional[str] = None) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/connect",
            json={"name_or_address": name_or_address},
            timeout=T_CONNECT,
        )

    async def disconnect(self) -> dict[str, Any]:
        return await self._request("POST", "/disconnect", timeout=T_LIVE)

    async def upload(self, patch_bin: bytes) -> dict[str, Any]:
        b64 = base64.b64encode(patch_bin).decode("ascii")
        return await self._request(
            "POST", "/upload", json={"patch_b64": b64}, timeout=T_UPLOAD
        )

    async def stop(self) -> dict[str, Any]:
        return await self._request("POST", "/stop", timeout=T_LIVE)

    async def emergency_stop(self) -> dict[str, Any]:
        return await self._request(
            "POST", "/emergency_stop", timeout=T_LIVE
        )

    async def slider(self, slot: int, value: int) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/slider",
            json={"slot": int(slot), "value": int(value)},
            timeout=T_LIVE,
        )

    async def button(self, button_id: str, pressed: bool) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/button",
            json={"id": str(button_id), "pressed": bool(pressed)},
            timeout=T_LIVE,
        )

    async def logs(
        self, since: Optional[str] = None, max_lines: int = 100
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"max_lines": int(max_lines)}
        if since:
            params["since"] = since
        return await self._request("GET", "/logs", params=params, timeout=T_STATE)

    # --------------------------------------------------------------------- SSE

    async def sse_sensors(
        self, name: Optional[str] = None, duration_s: float = 5.0
    ) -> AsyncIterator[dict[str, Any]]:
        """Yield sensor frames until ``duration_s`` elapses or the stream ends."""
        params: dict[str, Any] = {"duration_s": float(duration_s)}
        if name:
            params["name"] = name
        async for ev in self._sse("/sse/sensors", params, total_timeout_s=duration_s + 5.0):
            yield ev

    async def sse_console(
        self, duration_s: float = 5.0, until_match: Optional[str] = None
    ) -> AsyncIterator[dict[str, Any]]:
        params: dict[str, Any] = {"duration_s": float(duration_s)}
        if until_match:
            params["until_match"] = until_match
        async for ev in self._sse("/sse/console", params, total_timeout_s=duration_s + 5.0):
            yield ev

    async def _sse(
        self,
        path: str,
        params: dict[str, Any],
        *,
        total_timeout_s: float,
    ) -> AsyncIterator[dict[str, Any]]:
        client = self._ensure_client()
        headers = self._headers()
        # Use a streaming response.
        try:
            async with client.stream(
                "GET",
                path,
                params=params,
                headers=headers,
                timeout=httpx.Timeout(total_timeout_s, read=None),
            ) as r:
                if r.status_code == 401:
                    raise BridgeAuthFailed("Bridge rejected our token (HTTP 401)")
                if r.status_code == 501:
                    raise BridgeNotImplemented(
                        "Bridge SSE stream not implemented on this firmware"
                    )
                if r.status_code >= 400:
                    raise BridgeError(f"Bridge SSE HTTP {r.status_code}")
                async for ev in _parse_sse(r):
                    yield ev
        except httpx.ConnectError as exc:
            raise BridgeUnavailable(
                f"Cannot reach the bridge SSE endpoint: {exc}"
            ) from exc
        except httpx.TimeoutException:
            return


async def _parse_sse(r: httpx.Response) -> AsyncIterator[dict[str, Any]]:
    import json as _json

    buf: list[str] = []
    async for line in r.aiter_lines():
        if line == "":
            if buf:
                # Process event block
                event_type = "message"
                data_lines: list[str] = []
                for ln in buf:
                    if ln.startswith("event:"):
                        event_type = ln[6:].strip()
                    elif ln.startswith("data:"):
                        data_lines.append(ln[5:].lstrip())
                buf = []
                if data_lines:
                    payload = "\n".join(data_lines)
                    try:
                        obj = _json.loads(payload)
                    except Exception:
                        obj = {"raw": payload}
                    if isinstance(obj, dict):
                        obj.setdefault("event", event_type)
                        yield obj
                    else:
                        yield {"event": event_type, "data": obj}
        else:
            if line.startswith(":"):
                continue  # comment
            buf.append(line)


# ---------------------------------------------------------------------------
# Default-singleton accessor (used by tools/hardware.py)
# ---------------------------------------------------------------------------


_default: Optional[BridgeClient] = None


def get_default_client() -> BridgeClient:
    global _default
    if _default is None:
        _default = BridgeClient()
    return _default


def reset_default_client() -> None:
    global _default
    if _default is not None:
        # Best-effort close; not awaited.
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(_default.aclose())
        except Exception:
            pass
    _default = None
