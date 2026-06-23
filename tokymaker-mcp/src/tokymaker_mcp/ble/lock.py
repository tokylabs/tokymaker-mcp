"""gatt_lock — per-board GATT serialization primitive.

Implements gatt_lock per robustness-spec §2: a per-board ``asyncio.Lock``
whose holder is supervised by a watchdog that forcibly releases the lock and
cancels the holder if the declared op timeout elapses.

The reference implementation in the spec uses an async context manager.
``GattLock.section(op_name, op_timeout_s)`` returns one.

Key invariants:
  - exactly one op may hold the lock; queued waiters block on the asyncio.Lock
  - the watchdog runs every 1 s; if the in-flight op exceeds its declared
    timeout, the holder is cancelled with ``CancelledError``, the lock is
    force-released, and queued waiters get woken (they then proceed normally;
    *they* are responsible for declaring their own timeouts)
  - ``cancel_event`` is set by ``emergency_stop`` to preempt everything (§3);
    cooperating ops periodically await this event so cancellation propagates
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
from dataclasses import dataclass, field
from typing import AsyncIterator, Optional

log = logging.getLogger(__name__)


class CancelledByWatchdog(Exception):
    """Raised inside the holder when the watchdog force-releases the lock."""


class CancelledByEmergencyStop(Exception):
    """Raised inside the holder when emergency_stop preempts (robustness §3)."""


@dataclass
class _HeldOp:
    op_name: str
    timeout_s: float
    started_at: float
    task: asyncio.Task
    cause: Optional[str] = None  # "watchdog_timeout" | "emergency_stop_preempted"


@dataclass
class GattLock:
    """Per-board GATT lock with a 1 s watchdog tick.

    Use ``async with lock.section("op_name", op_timeout_s=...): ...``.
    """

    board_id: str = "default"
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _held: Optional[_HeldOp] = None
    _watchdog_task: Optional[asyncio.Task] = None
    _watchdog_period_s: float = 1.0
    cancel_event: asyncio.Event = field(default_factory=asyncio.Event)
    _stopped: bool = False

    # ------------------------------------------------------------------ API

    def start_watchdog(self) -> None:
        """Idempotent: spin up the watchdog task if not already running."""
        if self._watchdog_task is None or self._watchdog_task.done():
            self._stopped = False
            self._watchdog_task = asyncio.create_task(
                self._watchdog_loop(),
                name=f"gatt_lock_watchdog[{self.board_id}]",
            )

    async def stop_watchdog(self) -> None:
        self._stopped = True
        if self._watchdog_task is not None and not self._watchdog_task.done():
            self._watchdog_task.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await self._watchdog_task
        self._watchdog_task = None

    def is_held(self) -> bool:
        return self._held is not None

    def held_op_name(self) -> Optional[str]:
        return self._held.op_name if self._held else None

    @contextlib.asynccontextmanager
    async def section(
        self, op_name: str, op_timeout_s: float
    ) -> AsyncIterator["GattLock"]:
        """Acquire the lock for ``op_name``; release on exit.

        While held the watchdog supervises the elapsed time. If the holder
        runs past ``op_timeout_s``, the watchdog cancels the holder task,
        and the holder sees ``CancelledByWatchdog`` re-raised.
        """
        # The watchdog must be alive while we hold the lock.
        self.start_watchdog()
        log.info("gatt_lock acquire begin op=%s board=%s", op_name, self.board_id)
        await self._lock.acquire()
        try:
            current = asyncio.current_task()
            assert current is not None, "section() must run inside a Task"
            self._held = _HeldOp(
                op_name=op_name,
                timeout_s=float(op_timeout_s),
                started_at=time.monotonic(),
                task=current,
            )
            log.info("gatt_lock acquired op=%s timeout=%.1fs", op_name, op_timeout_s)
            try:
                yield self
            except asyncio.CancelledError:
                # Watchdog or emergency_stop killed us. Translate.
                cause = self._held.cause if self._held else None
                if cause == "watchdog_timeout":
                    log.warning(
                        "gatt_lock op=%s cancelled by watchdog after %.2fs",
                        op_name, time.monotonic() - self._held.started_at,
                    )
                    raise CancelledByWatchdog(
                        f"op '{op_name}' exceeded {op_timeout_s:.1f}s; force-released"
                    )
                if cause == "emergency_stop_preempted":
                    log.warning("gatt_lock op=%s preempted by emergency_stop", op_name)
                    raise CancelledByEmergencyStop(
                        f"op '{op_name}' cancelled by emergency_stop"
                    )
                raise
        finally:
            self._held = None
            if self._lock.locked():
                self._lock.release()
            log.info("gatt_lock released op=%s board=%s", op_name, self.board_id)

    async def force_release_for_emergency_stop(self) -> None:
        """Robustness-spec §3: cancel any holder and clear the lock.

        Does NOT acquire the lock — emergency_stop bypasses queueing. After
        this returns the holder will (very shortly) see
        ``CancelledByEmergencyStop``.
        """
        self.cancel_event.set()
        held = self._held
        if held is not None:
            held.cause = "emergency_stop_preempted"
            held.task.cancel()
            log.warning(
                "gatt_lock force-release (emergency_stop) op=%s",
                held.op_name,
            )
        # The holder's finally will release the asyncio.Lock; we don't fiddle
        # with internals.

    # ------------------------------------------------------------ internals

    async def _watchdog_loop(self) -> None:
        try:
            while not self._stopped:
                await asyncio.sleep(self._watchdog_period_s)
                held = self._held
                if held is None:
                    continue
                elapsed = time.monotonic() - held.started_at
                if elapsed > held.timeout_s:
                    held.cause = "watchdog_timeout"
                    log.warning(
                        "gatt_lock watchdog firing on op=%s after %.2fs (limit %.2fs)",
                        held.op_name, elapsed, held.timeout_s,
                    )
                    held.task.cancel()
                    # Give the holder one tick to unwind and release.
        except asyncio.CancelledError:
            return
