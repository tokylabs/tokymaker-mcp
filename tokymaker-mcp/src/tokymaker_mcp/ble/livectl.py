"""Live-control helpers: 0x81 slider, 0x83 sensor demux, 0x80 button inject.

Each helper expects a client object with the same interface as
``BleClient`` / ``VirtualBoard`` (``write_frame``, ``subscribe``,
``unsubscribe``, ``gatt_lock``).
"""

from __future__ import annotations

import asyncio
import logging
from typing import Awaitable, Callable, Optional, Protocol

from .frames import (
    FUNC_SENSOR,
    decode_frame,
    decode_sensor_frame,
    make_button_inject_frame,
    make_slider_write_frame,
)
from .lock import GattLock

log = logging.getLogger(__name__)


class _LiveCapable(Protocol):
    gatt_lock: GattLock

    async def write_frame(self, frame: bytes, *, timeout_s: float | None = None) -> None: ...
    def subscribe(self, callback) -> None: ...
    def unsubscribe(self, callback) -> None: ...


# ---------------------------------------------------------------------------
# 0x81 — slider
# ---------------------------------------------------------------------------


async def slider_write(client: _LiveCapable, slot: int, value: int) -> None:
    """Encode and write a single slider-set frame.

    Per robustness-spec §2 lock table: ``slider_write`` declares a 2 s timeout.
    """
    frame = make_slider_write_frame(slot, value)
    async with client.gatt_lock.section("slider_write", op_timeout_s=2.0):
        await client.write_frame(frame, timeout_s=2.0)


# ---------------------------------------------------------------------------
# 0x80 — button inject
# ---------------------------------------------------------------------------


async def inject_button(client: _LiveCapable, button_id: int, pressed: bool) -> None:
    frame = make_button_inject_frame(button_id, 1 if pressed else 0)
    async with client.gatt_lock.section("inject_button", op_timeout_s=2.0):
        await client.write_frame(frame, timeout_s=2.0)


# ---------------------------------------------------------------------------
# 0x83 — sensor stream
# ---------------------------------------------------------------------------


SensorCallback = Callable[[str, int], Awaitable[None] | None]


def sensor_subscribe(client: _LiveCapable, callback: SensorCallback) -> Callable[[], None]:
    """Register ``callback(name, value)`` for inbound 0x83 frames.

    Returns an ``unsubscribe()`` function. The client itself receives RAW
    notification bytes; we attach a thin demuxer that filters for 0x83
    frames and parses the variable name + 16-bit value.
    """

    def _demux(payload: bytes) -> None:
        # Some firmwares emit a bare 0x83 frame; others nest payloads. Try
        # decoding as a wrapped frame first, fall back to raw demux on the
        # opening byte.
        body: Optional[bytes] = None
        try:
            frame = decode_frame(payload)
            if frame.func_id == FUNC_SENSOR:
                body = frame.payload
        except Exception:
            body = None
        if body is None and payload and payload[0] == FUNC_SENSOR:
            # Unwrapped: header-less stream of [name\0][lo][hi]
            body = payload[1:]
        if body is None:
            return
        try:
            name, value = decode_sensor_frame(body)
        except Exception:
            return
        try:
            res = callback(name, value)
            if asyncio.iscoroutine(res):
                asyncio.create_task(res)
        except Exception:  # pragma: no cover
            log.exception("sensor_subscribe user callback raised")

    client.subscribe(_demux)
    return lambda: client.unsubscribe(_demux)
