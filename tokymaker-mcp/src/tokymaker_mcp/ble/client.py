"""BleClient — real-board BLE wrapper around ``bleak``.

Used when not in demo mode. Implements the same async interface as
``VirtualBoard`` so callers (the hardware tools) are agnostic.

Profile B (firmware-api §3): service 0x00EE, characteristic 0xEE01
(read/write/notify). Profile A (0x00FF/0xFF01) is legacy and not used here.

bleak is imported lazily so the package still loads when bleak/bluetooth is
absent (CI, demo-only deployments).
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Awaitable, Callable, Optional

from .lock import GattLock

log = logging.getLogger(__name__)


# Profile B (active, modern). UUIDs spelled out for bleak.
PROFILE_B_SERVICE = "000000ee-0000-1000-8000-00805f9b34fb"
PROFILE_B_CHAR = "0000ee01-0000-1000-8000-00805f9b34fb"


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BoardCandidate:
    name: str
    address: str
    rssi: Optional[int]


# ---------------------------------------------------------------------------
# BleClient
# ---------------------------------------------------------------------------


class BleNotAvailable(RuntimeError):
    """Raised when bleak / bluetooth stack isn't usable on this machine."""


class BlePermissionDenied(RuntimeError):
    """macOS Bluetooth permission specifically."""


@dataclass
class BleClient:
    """Thin wrapper around ``bleak.BleakClient``.

    Stateful: holds the active connection. One instance per active board.
    Public methods are all async.
    """

    adapter: str = "default"
    address: Optional[str] = None
    name: Optional[str] = None
    op_timeout_ms: int = 5000
    _bleak_client: object = None
    _subscribers: list[Callable[[bytes], Awaitable[None] | None]] = field(default_factory=list)
    gatt_lock: GattLock = field(default_factory=lambda: GattLock(board_id="ble"))
    simulated: bool = False
    _connected: bool = False
    _on_disconnect: Optional[Callable[[], None]] = None

    # --------------------------------------------------------------- helpers

    def _import_bleak(self):
        try:
            import bleak  # type: ignore  # noqa: F401
            from bleak import BleakClient, BleakScanner  # type: ignore
            return bleak, BleakClient, BleakScanner
        except Exception as exc:  # pragma: no cover - environment-dependent
            raise BleNotAvailable(
                f"bleak is not importable: {exc!r}. "
                "Install with `pip install bleak`, or run with --demo to use the virtual board."
            ) from exc

    # ------------------------------------------------------------- discovery

    async def discover(self, timeout_s: float = 3.0) -> list[BoardCandidate]:
        """Scan for advertising boards. Returns candidates whose name looks
        like a Tokymaker. Caller may also pass an explicit address to
        ``connect`` later regardless of advertising name.
        """
        _, _, BleakScanner = self._import_bleak()
        try:
            devices = await BleakScanner.discover(timeout=timeout_s)
        except PermissionError as exc:  # pragma: no cover
            raise BlePermissionDenied(str(exc)) from exc
        except Exception as exc:  # pragma: no cover
            # macOS frequently raises BleakError("Bluetooth device is turned off")
            msg = str(exc).lower()
            if "permission" in msg or "not authorized" in msg:
                raise BlePermissionDenied(str(exc)) from exc
            raise

        out: list[BoardCandidate] = []
        for d in devices:
            name = (getattr(d, "name", None) or "").strip()
            if not name:
                continue
            if not _looks_like_tokymaker(name):
                continue
            rssi = getattr(d, "rssi", None)
            out.append(BoardCandidate(name=name, address=getattr(d, "address", ""), rssi=rssi))
        return out

    # -------------------------------------------------------- connect / IO

    async def connect(self, address: str) -> None:
        _, BleakClient, _ = self._import_bleak()
        log.info("BleClient connecting address=%s adapter=%s", address, self.adapter)
        client = BleakClient(address, disconnected_callback=self._handle_disconnect_cb)
        await client.connect()
        if not client.is_connected:
            raise RuntimeError(f"BLE connect failed: not connected after connect() to {address}")
        # Subscribe to inbound notifications on the Profile B characteristic.
        await client.start_notify(PROFILE_B_CHAR, self._notify_dispatch)
        self._bleak_client = client
        self.address = address
        self._connected = True
        self.gatt_lock.start_watchdog()

    async def disconnect(self) -> None:
        if self._bleak_client is None:
            self._connected = False
            return
        try:
            await self._bleak_client.stop_notify(PROFILE_B_CHAR)
        except Exception:  # pragma: no cover
            pass
        try:
            await self._bleak_client.disconnect()
        except Exception:  # pragma: no cover
            pass
        self._bleak_client = None
        self._connected = False
        await self.gatt_lock.stop_watchdog()

    @property
    def is_connected(self) -> bool:
        return self._connected and self._bleak_client is not None

    async def write_frame(self, frame: bytes, *, timeout_s: float | None = None) -> None:
        """Write a single frame to char 0xEE01 with response.

        The caller is expected to hold ``gatt_lock.section(...)`` already
        (or this is happening inside such a section). Watchdog will catch
        runaway holds.
        """
        if not self.is_connected:
            raise RuntimeError("BLE not connected")
        t = (timeout_s or self.op_timeout_ms / 1000.0)
        await asyncio.wait_for(
            self._bleak_client.write_gatt_char(PROFILE_B_CHAR, frame, response=True),
            timeout=t,
        )

    def subscribe(self, callback: Callable[[bytes], Awaitable[None] | None]) -> None:
        """Register a notification callback. Multiple subscribers OK."""
        self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[[bytes], Awaitable[None] | None]) -> None:
        try:
            self._subscribers.remove(callback)
        except ValueError:
            pass

    # ------------------------------------------------------------ callbacks

    def _notify_dispatch(self, _sender: int, data: bytearray) -> None:
        payload = bytes(data)
        for cb in list(self._subscribers):
            try:
                res = cb(payload)
                if asyncio.iscoroutine(res):
                    asyncio.create_task(res)
            except Exception:  # pragma: no cover
                log.exception("BleClient subscriber raised")

    def _handle_disconnect_cb(self, _client) -> None:
        log.warning("BleClient: disconnect callback fired for %s", self.address)
        self._connected = False
        if self._on_disconnect is not None:
            try:
                self._on_disconnect()
            except Exception:  # pragma: no cover
                log.exception("on_disconnect handler raised")

    def set_disconnect_handler(self, fn: Callable[[], None]) -> None:
        self._on_disconnect = fn


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _looks_like_tokymaker(name: str) -> bool:
    n = name.strip().lower()
    return (
        n.startswith("tokymaker")
        or n.startswith("toky")
        or n.startswith("ottoky")
    )
