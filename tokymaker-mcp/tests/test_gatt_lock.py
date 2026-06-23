"""gatt_lock — acquire/release, watchdog, emergency-stop preemption."""

from __future__ import annotations

import asyncio

import pytest

from tokymaker_mcp.ble.lock import (
    CancelledByEmergencyStop,
    CancelledByWatchdog,
    GattLock,
)


@pytest.mark.asyncio
async def test_acquire_release_basic():
    lock = GattLock(board_id="t")
    async with lock.section("op_a", op_timeout_s=2.0):
        assert lock.is_held()
        assert lock.held_op_name() == "op_a"
    assert not lock.is_held()
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_serialization():
    lock = GattLock(board_id="t2")
    order: list[str] = []

    async def op(name: str, hold_s: float):
        async with lock.section(name, op_timeout_s=5.0):
            order.append(f"enter:{name}")
            await asyncio.sleep(hold_s)
            order.append(f"exit:{name}")

    await asyncio.gather(op("a", 0.05), op("b", 0.05))
    # b must wait for a (or vice versa) — never interleaved
    assert order in (
        ["enter:a", "exit:a", "enter:b", "exit:b"],
        ["enter:b", "exit:b", "enter:a", "exit:a"],
    )
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_watchdog_force_releases_overrun():
    lock = GattLock(board_id="t3")
    lock._watchdog_period_s = 0.05

    raised: list[bool] = []

    async def slow_op():
        try:
            async with lock.section("slow", op_timeout_s=0.05):
                await asyncio.sleep(2.0)
        except CancelledByWatchdog:
            raised.append(True)

    # Watchdog should fire within ~150ms (timeout 50ms + 1-2 ticks of 50ms).
    await asyncio.wait_for(slow_op(), timeout=1.5)
    assert raised == [True]
    assert not lock.is_held()
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_emergency_stop_preempts():
    lock = GattLock(board_id="t4")
    lock._watchdog_period_s = 0.05

    raised: list[bool] = []
    started = asyncio.Event()

    async def long_op():
        try:
            async with lock.section("long", op_timeout_s=10.0):
                started.set()
                await asyncio.sleep(5.0)
        except CancelledByEmergencyStop:
            raised.append(True)

    task = asyncio.create_task(long_op())
    await started.wait()
    await lock.force_release_for_emergency_stop()
    await asyncio.wait_for(task, timeout=1.0)
    assert raised == [True]
    assert not lock.is_held()
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_lock_releases_on_exception():
    lock = GattLock(board_id="t5")

    with pytest.raises(RuntimeError):
        async with lock.section("op", op_timeout_s=1.0):
            raise RuntimeError("boom")
    assert not lock.is_held()
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_held_op_name_clears():
    lock = GattLock(board_id="t6")
    async with lock.section("opX", op_timeout_s=1.0):
        assert lock.held_op_name() == "opX"
    assert lock.held_op_name() is None
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_start_watchdog_idempotent():
    lock = GattLock(board_id="t7")
    lock.start_watchdog()
    task1 = lock._watchdog_task
    lock.start_watchdog()
    assert lock._watchdog_task is task1
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_cancel_event_set_by_emergency_stop():
    lock = GattLock(board_id="t8")
    assert not lock.cancel_event.is_set()
    await lock.force_release_for_emergency_stop()
    assert lock.cancel_event.is_set()
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_watchdog_does_not_fire_on_well_behaved():
    lock = GattLock(board_id="t9")
    lock._watchdog_period_s = 0.05
    async with lock.section("op", op_timeout_s=2.0):
        await asyncio.sleep(0.2)
    assert not lock.is_held()
    await lock.stop_watchdog()


@pytest.mark.asyncio
async def test_multiple_sections_after_force_release():
    lock = GattLock(board_id="t10")

    async def overrun():
        try:
            async with lock.section("overrun", op_timeout_s=10.0):
                await asyncio.sleep(5.0)
        except CancelledByEmergencyStop:
            return

    task = asyncio.create_task(overrun())
    await asyncio.sleep(0.05)
    await lock.force_release_for_emergency_stop()
    await asyncio.wait_for(task, timeout=1.0)

    # Lock is now usable again.
    async with lock.section("after", op_timeout_s=1.0):
        assert lock.is_held()
    await lock.stop_watchdog()
