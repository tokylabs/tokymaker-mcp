"""VirtualBoard — demo-mode emulator.

Implements robustness-spec §7. Exposes the *same async interface* as
``BleClient`` so callers can be agnostic. Every response that came from the
virtual board carries ``simulated: true`` metadata at the tool layer.

Key features:
  * Synthetic discovery returns ``Tokymaker_virtual-DEMO``.
  * Connect always succeeds.
  * Upload simulates a 3-second progress arc and returns success.
  * Sliders accept 0..255, store the value, and bleed it into the synthetic
    sensor stream so live-control loops feel responsive.
  * Sensor subscribe emits frames at a configurable rate (default 5 Hz).
  * ``tail_console`` parses the most recently uploaded XML (best-effort) and
    emits synthetic console lines (``console_print``), buzzer tone, and
    NeoPixel events.
  * ``emergency_stop`` always succeeds.
"""

from __future__ import annotations

import asyncio
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Optional

from .client import BoardCandidate
from .frames import (
    FUNC_BTN,
    FUNC_SLIDER,
    FUNC_UPLOAD,
    decode_frame,
    encode_sensor_frame,
)
from .lock import GattLock

log = logging.getLogger(__name__)


VIRTUAL_NAME = "Tokymaker_virtual-DEMO"
VIRTUAL_ADDRESS = "00:00:00:00:DE:M0"


@dataclass
class VirtualBoard:
    """Demo-mode stand-in for ``BleClient``."""

    sensor_frame_rate_hz: float = 5.0
    op_timeout_ms: int = 5000
    simulated: bool = True
    name: str = VIRTUAL_NAME
    address: str = VIRTUAL_ADDRESS

    _subscribers: list[Callable[[bytes], Awaitable[None] | None]] = field(default_factory=list)
    gatt_lock: GattLock = field(default_factory=lambda: GattLock(board_id="virtual"))

    _connected: bool = False
    _slider_values: dict[int, int] = field(default_factory=lambda: {0: 0, 1: 0, 2: 0})
    _last_xml: Optional[str] = None
    _last_upload_at: Optional[float] = None
    _console_lines: list[str] = field(default_factory=list)
    _sensor_task: Optional[asyncio.Task] = None
    _console_task: Optional[asyncio.Task] = None
    # Streaming parser state for 0xF1 uploads (mirrors firmware DataFrame_t).
    # When an upload begins (first chunk starts with 0xF1 header), we track
    # how many more payload bytes to expect across subsequent raw chunks.
    _upload_remaining: int = 0
    _upload_total: int = 0

    # ----------------------------------------------------------- discovery

    async def discover(self, timeout_s: float = 3.0) -> list[BoardCandidate]:
        # No real scan — emit our synthetic candidate.
        await asyncio.sleep(min(timeout_s, 0.1))
        return [BoardCandidate(name=self.name, address=self.address, rssi=-42)]

    # ------------------------------------------------------------- connect

    async def connect(self, address: str | None = None) -> None:
        log.info("VirtualBoard connect address=%s", address)
        self._connected = True
        self.gatt_lock.start_watchdog()
        if self._sensor_task is None or self._sensor_task.done():
            self._sensor_task = asyncio.create_task(
                self._sensor_loop(), name="virtual_sensor_loop"
            )

    async def disconnect(self) -> None:
        self._connected = False
        if self._sensor_task is not None:
            self._sensor_task.cancel()
            try:
                await self._sensor_task
            except (Exception, asyncio.CancelledError):
                pass
            self._sensor_task = None
        if self._console_task is not None:
            self._console_task.cancel()
            try:
                await self._console_task
            except Exception:
                pass
            self._console_task = None
        await self.gatt_lock.stop_watchdog()

    @property
    def is_connected(self) -> bool:
        return self._connected

    # ------------------------------------------------------ outbound writes

    async def write_frame(self, frame: bytes, *, timeout_s: float | None = None) -> None:
        if not self._connected:
            raise RuntimeError("VirtualBoard not connected")
        # Quick sanity tick to give the watchdog a chance to fire if we're
        # being deliberately stalled by tests.
        await asyncio.sleep(0)
        # Continuation chunk of an in-flight 0xF1 upload? Browser parity:
        # only the first chunk has a [0xF1][len][~len] header; remaining
        # chunks are raw patch bytes. Account for them and skip frame decode.
        if self._upload_remaining > 0:
            consumed = min(self._upload_remaining, len(frame))
            self._upload_remaining -= consumed
            self._console_lines.append(f"[upload] continuation {consumed} B accepted")
            if self._upload_remaining == 0:
                self._console_lines.append(
                    f"[upload] complete ({self._upload_total} B payload)"
                )
            return
        # Header-aware demux. A 0xF1 upload first chunk declares the total
        # patch payload length in the header; the frame body is sliced across
        # multiple BLE writes so the chunk itself does NOT contain the full
        # payload. Handle that case before falling through to decode_frame
        # (which requires the full payload to be present).
        if (
            len(frame) >= 5
            and frame[0] == FUNC_UPLOAD
            and ((~frame[1]) & 0xFF) == frame[3]
            and ((~frame[2]) & 0xFF) == frame[4]
        ):
            declared = (frame[1] << 8) | frame[2]
            payload_in_this_chunk = len(frame) - 5
            self._upload_total = declared
            if payload_in_this_chunk >= declared:
                # Whole patch in one BLE write — synthesize the complete frame
                # so the existing FUNC_UPLOAD branch handles it.
                pass  # fall through to decode_frame below
            else:
                self._upload_remaining = declared - payload_in_this_chunk
                self._console_lines.append(
                    f"[upload] start, declared {declared} B "
                    f"(first chunk carries {payload_in_this_chunk} B)"
                )
                return
        try:
            f = decode_frame(frame)
        except Exception:
            return
        if f.func_id == FUNC_SLIDER and len(f.payload) >= 2:
            slot, value = f.payload[0], f.payload[1]
            self._slider_values[slot] = value
            # Echo to console for observability.
            self._console_lines.append(f"[slider] slot {slot} = {value}")
        elif f.func_id == FUNC_BTN and len(f.payload) >= 2:
            btn, state = f.payload[0], f.payload[1]
            self._console_lines.append(f"[button] id={btn} state={state}")
        elif f.func_id == FUNC_UPLOAD:
            # Simulate a 3-second arc only on "real" patches (size > 8 ⇒ not
            # the empty-stop). Empty-stop returns instantly.
            if len(f.payload) <= 8:
                self._console_lines.append("[upload] empty-stop accepted")
            else:
                # Don't actually sleep here — callers chunk by themselves and
                # we want write_frame to be fast for ack purposes. We track the
                # upload completion time for the simulated progress arc.
                self._last_upload_at = time.monotonic()
                self._console_lines.append(f"[upload] chunk {len(f.payload)} B accepted")

    # ------------------------------------------------------ subscriptions

    def subscribe(self, callback: Callable[[bytes], Awaitable[None] | None]) -> None:
        self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[[bytes], Awaitable[None] | None]) -> None:
        try:
            self._subscribers.remove(callback)
        except ValueError:
            pass

    def set_disconnect_handler(self, fn) -> None:  # parity with BleClient
        pass

    # ------------------------------------------------------- demo-only API

    def set_last_xml(self, xml: str | None) -> None:
        self._last_xml = xml
        # Pre-bake some console lines from the XML so tail_console has work.
        self._console_lines.extend(_parse_xml_console_lines(xml or ""))

    async def emit_sensor(self, name: str, value: int) -> None:
        frame = encode_sensor_frame(name, value)
        await self._dispatch(frame)

    def slider_value(self, slot: int) -> int:
        return self._slider_values.get(slot, 0)

    async def emergency_stop_simulated(self) -> None:
        """Always succeeds. Resets sliders and clears any running program."""
        self._slider_values = {0: 0, 1: 0, 2: 0}
        self._console_lines.append("[emergency_stop] simulated stop accepted")

    async def drain_console(self, max_lines: int = 100) -> list[str]:
        lines = self._console_lines[-max_lines:]
        return list(lines)

    # ------------------------------------------------------------ internals

    async def _dispatch(self, frame: bytes) -> None:
        for cb in list(self._subscribers):
            try:
                res = cb(frame)
                if asyncio.iscoroutine(res):
                    await res
            except Exception:  # pragma: no cover
                log.exception("VirtualBoard subscriber raised")

    async def _sensor_loop(self) -> None:
        try:
            period = 1.0 / max(0.5, self.sensor_frame_rate_hz)
            t = 0.0
            while True:
                await asyncio.sleep(period)
                # Synthetic: emit sliderEcho frames so the LLM can verify
                # round-trip live control.
                for slot, value in self._slider_values.items():
                    try:
                        await self.emit_sensor(f"slider{slot}", value)
                    except Exception:
                        pass
                # Also emit a synthetic "heartbeat" counter.
                try:
                    await self.emit_sensor("uptime_s", int(t) & 0xFFFF)
                except Exception:
                    pass
                t += period
        except asyncio.CancelledError:
            return


# ---------------------------------------------------------------------------
# Tiny XML → console interpreter (best-effort, demo only).
# ---------------------------------------------------------------------------


_CONSOLE_RE = re.compile(
    r'<block[^>]*type=\"console_print\"[^>]*>.*?<field name=\"TEXT\">([^<]*)</field>',
    re.DOTALL,
)
_PLAYNOTE_RE = re.compile(r'<block[^>]*type=\"(playnote|playtone)\"', re.DOTALL)
_RGB_RE = re.compile(r'<block[^>]*type=\"setserialrgb\"', re.DOTALL)
_WEBAPP_SEND_RE = re.compile(
    r'<block[^>]*type=\"webApp_send\"[^>]*>.*?<field name=\"NAME\">([^<]*)</field>',
    re.DOTALL,
)


def _parse_xml_console_lines(xml: str) -> list[str]:
    out: list[str] = []
    for m in _CONSOLE_RE.finditer(xml):
        out.append(f"[console] {m.group(1)}")
    for _m in _PLAYNOTE_RE.finditer(xml):
        out.append("[buzzer] note 4 on pin 23")
    for _m in _RGB_RE.finditer(xml):
        out.append("[neopixel] idx 1 R=255 G=0 B=0")
    for m in _WEBAPP_SEND_RE.finditer(xml):
        out.append(f"[webapp_send] name={m.group(1)}")
    if not out and xml.strip():
        out.append("[console] (program uploaded; no console blocks detected)")
    return out
