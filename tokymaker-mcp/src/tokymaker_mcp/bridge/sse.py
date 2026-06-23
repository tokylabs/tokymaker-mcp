"""SSE endpoints — sensor & console streams.

Both endpoints emit ``data: {json}\\n\\n`` lines per the SSE spec. Sensor
frames come from the live BLE notification dispatcher (which the
``ble.livectl.sensor_subscribe`` helper demuxes); console events are
derived from inbound raw ASCII payloads.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from typing import Any, AsyncIterator, Optional

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import StreamingResponse

from ..ble.livectl import sensor_subscribe as livectl_sensor_subscribe
from .endpoints import BridgeState, make_auth_dep

log = logging.getLogger(__name__)


def _sse_event(obj: dict[str, Any]) -> bytes:
    payload = json.dumps(obj, separators=(",", ":"))
    return f"data: {payload}\n\n".encode("utf-8")


def build_sse_router(state: BridgeState, get_token) -> APIRouter:
    auth_dep = make_auth_dep(get_token)
    router = APIRouter()

    @router.get("/sse/sensors", dependencies=[Depends(auth_dep)])
    async def sensors(
        request: Request,
        name: Optional[str] = Query(default=None),
        duration_s: float = Query(default=5.0, gt=0, le=300),
    ):
        async def gen() -> AsyncIterator[bytes]:
            c = state.client
            if c is None or not getattr(c, "is_connected", False):
                yield _sse_event({"event": "error", "code": "board_not_connected"})
                return
            q: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=512)

            def _on(s_name: str, value: int) -> None:
                if name and s_name != name:
                    return
                try:
                    q.put_nowait({"event": "data", "name": s_name, "value": value, "ts": time.time()})
                except asyncio.QueueFull:
                    pass

            unsub = livectl_sensor_subscribe(c, _on)
            yield _sse_event({"event": "open", "name": name, "duration_s": duration_s})
            deadline = time.monotonic() + duration_s
            try:
                while True:
                    if await request.is_disconnected():
                        break
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    try:
                        ev = await asyncio.wait_for(
                            q.get(), timeout=min(remaining, 1.0)
                        )
                    except asyncio.TimeoutError:
                        # keepalive comment line
                        yield b": keepalive\n\n"
                        continue
                    yield _sse_event(ev)
            finally:
                try:
                    unsub()
                except Exception:
                    pass
            yield _sse_event({"event": "close"})

        return StreamingResponse(gen(), media_type="text/event-stream")

    @router.get("/sse/console", dependencies=[Depends(auth_dep)])
    async def console(
        request: Request,
        duration_s: float = Query(default=30.0, gt=0, le=600),
        until_match: Optional[str] = Query(default=None),
    ):
        async def gen() -> AsyncIterator[bytes]:
            c = state.client
            if c is None or not getattr(c, "is_connected", False):
                yield _sse_event({"event": "error", "code": "board_not_connected"})
                return
            yield _sse_event({"event": "open", "duration_s": duration_s})

            if state.is_virtual():
                deadline = time.monotonic() + min(duration_s, 30.0)
                last_count = 0
                while time.monotonic() < deadline:
                    if await request.is_disconnected():
                        break
                    lines = await c.drain_console(max_lines=500)
                    for line in lines[last_count:]:
                        yield _sse_event({"event": "data", "line": line, "ts": time.time()})
                        if until_match and until_match in line:
                            yield _sse_event({"event": "matched"})
                            yield _sse_event({"event": "close"})
                            return
                    last_count = len(lines)
                    await asyncio.sleep(0.2)
                yield _sse_event({"event": "close"})
                return

            # Real-board path: subscribe to inbound notifications & decode ASCII
            q: asyncio.Queue[str] = asyncio.Queue(maxsize=512)

            def _on(payload: bytes) -> None:
                try:
                    line = payload.decode("ascii", errors="replace").strip()
                except Exception:
                    return
                if line:
                    try:
                        q.put_nowait(line)
                    except asyncio.QueueFull:
                        pass

            c.subscribe(_on)
            deadline = time.monotonic() + duration_s
            try:
                while True:
                    if await request.is_disconnected():
                        break
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        break
                    try:
                        line = await asyncio.wait_for(
                            q.get(), timeout=min(remaining, 1.0)
                        )
                    except asyncio.TimeoutError:
                        yield b": keepalive\n\n"
                        continue
                    yield _sse_event({"event": "data", "line": line, "ts": time.time()})
                    if until_match and until_match in line:
                        yield _sse_event({"event": "matched"})
                        break
            finally:
                try:
                    c.unsubscribe(_on)
                except Exception:
                    pass
            yield _sse_event({"event": "close"})

        return StreamingResponse(gen(), media_type="text/event-stream")

    return router
