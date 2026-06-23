"""Lazy auto-reconnect helper (robustness-spec §5).

We don't poll. Instead, when a BLE disconnect event fires we mark the board
state ``disconnected_pending_reconnect`` and the next BLE-needing tool call
attempts exactly one reconnect (5 s timeout). On success we proceed
transparently; on failure we return a structured ``board_unreachable``
error.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Awaitable, Callable, Optional

log = logging.getLogger(__name__)


async def attempt_reconnect(
    connect_fn: Callable[[], Awaitable[None]],
    *,
    timeout_s: float = 5.0,
) -> bool:
    """Run ``connect_fn`` with the spec'd lazy-reconnect timeout.

    Returns True on success, False on timeout / failure. Never raises.
    """
    try:
        await asyncio.wait_for(connect_fn(), timeout=timeout_s)
        return True
    except asyncio.TimeoutError:
        log.warning("lazy reconnect timed out after %.1fs", timeout_s)
        return False
    except Exception:
        log.exception("lazy reconnect failed")
        return False
