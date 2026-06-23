"""VirtualBoard — discover, connect, upload, tail, slider, emergency_stop."""

from __future__ import annotations

import asyncio
import struct

import pytest

from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.ble.upload import upload_patch
from tokymaker_mcp.ble.virtual import VirtualBoard, VIRTUAL_NAME


def _make_patch(n: int = 16) -> bytes:
    body = b"".join(struct.pack("<I", i + 1) for i in range(n))
    body += struct.pack("<I", F.xor_checksum(body))
    return body


@pytest.mark.asyncio
async def test_discover_returns_synthetic():
    vb = VirtualBoard()
    cands = await vb.discover(timeout_s=0.1)
    assert len(cands) == 1
    assert cands[0].name == VIRTUAL_NAME


@pytest.mark.asyncio
async def test_connect_disconnect():
    vb = VirtualBoard()
    assert not vb.is_connected
    await vb.connect("virtual")
    assert vb.is_connected
    await vb.disconnect()
    assert not vb.is_connected


@pytest.mark.asyncio
async def test_slider_write_stored():
    vb = VirtualBoard()
    await vb.connect("virtual")
    try:
        frame = F.make_slider_write_frame(1, 200)
        await vb.write_frame(frame)
        assert vb.slider_value(1) == 200
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_upload_simulates_success():
    vb = VirtualBoard()
    await vb.connect("virtual")
    try:
        patch = _make_patch(32)
        result = await upload_patch(vb, patch, chunk_size=64, per_chunk_timeout_s=1.0, simulated=True)
        assert result.bytes_sent == len(patch)
        assert result.simulated
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_sensor_frames_emit():
    vb = VirtualBoard(sensor_frame_rate_hz=20.0)  # 50ms
    received: list[tuple[str, int]] = []

    def cb(payload: bytes) -> None:
        try:
            frame = F.decode_frame(payload)
            if frame.func_id == F.FUNC_SENSOR:
                name, value = F.decode_sensor_frame(frame.payload)
                received.append((name, value))
        except Exception:
            pass

    vb.subscribe(cb)
    await vb.connect("virtual")
    try:
        await asyncio.sleep(0.25)
        assert received
        names = {n for n, _ in received}
        assert "uptime_s" in names
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_slider_round_trips_to_sensor_stream():
    vb = VirtualBoard(sensor_frame_rate_hz=20.0)
    received: dict[str, int] = {}

    def cb(payload: bytes) -> None:
        try:
            frame = F.decode_frame(payload)
            if frame.func_id == F.FUNC_SENSOR:
                n, v = F.decode_sensor_frame(frame.payload)
                received[n] = v
        except Exception:
            pass

    vb.subscribe(cb)
    await vb.connect("virtual")
    try:
        await vb.write_frame(F.make_slider_write_frame(0, 137))
        # Wait a couple of sensor ticks.
        await asyncio.sleep(0.2)
        assert received.get("slider0") == 137
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_tail_console_from_xml():
    vb = VirtualBoard()
    await vb.connect("virtual")
    try:
        xml = (
            "<xml>"
            "<block type=\"console_print\"><field name=\"TEXT\">hi</field></block>"
            "<block type=\"setserialrgb\"></block>"
            "</xml>"
        )
        vb.set_last_xml(xml)
        lines = await vb.drain_console(max_lines=10)
        assert any("hi" in l for l in lines)
        assert any("neopixel" in l for l in lines)
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_emergency_stop_simulated_resets_sliders():
    vb = VirtualBoard()
    await vb.connect("virtual")
    try:
        await vb.write_frame(F.make_slider_write_frame(2, 99))
        assert vb.slider_value(2) == 99
        await vb.emergency_stop_simulated()
        assert vb.slider_value(2) == 0
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_write_frame_when_disconnected_raises():
    vb = VirtualBoard()
    with pytest.raises(RuntimeError):
        await vb.write_frame(F.make_slider_write_frame(0, 0))


@pytest.mark.asyncio
async def test_subscribe_unsubscribe():
    vb = VirtualBoard(sensor_frame_rate_hz=20.0)
    hits = []

    def cb(payload: bytes) -> None:
        hits.append(payload)

    vb.subscribe(cb)
    await vb.connect("virtual")
    try:
        await asyncio.sleep(0.15)
        before = len(hits)
        vb.unsubscribe(cb)
        await asyncio.sleep(0.15)
        # No new hits after unsubscribe.
        assert len(hits) == before
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_drain_console_caps_length():
    vb = VirtualBoard()
    for _ in range(200):
        vb._console_lines.append("noise")
    lines = await vb.drain_console(max_lines=10)
    assert len(lines) == 10


@pytest.mark.asyncio
async def test_inject_button_logged():
    vb = VirtualBoard()
    await vb.connect("virtual")
    try:
        frame = F.make_button_inject_frame(3, 1)
        await vb.write_frame(frame)
        lines = await vb.drain_console(max_lines=50)
        assert any("button" in l.lower() for l in lines)
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_full_demo_flow():
    """End-to-end: discover → connect → upload → tail → slider → disconnect."""
    vb = VirtualBoard(sensor_frame_rate_hz=20.0)
    cands = await vb.discover(timeout_s=0.05)
    assert cands
    await vb.connect(cands[0].address)
    try:
        xml = "<xml><block type=\"console_print\"><field name=\"TEXT\">go</field></block></xml>"
        vb.set_last_xml(xml)
        result = await upload_patch(vb, _make_patch(8), chunk_size=64, simulated=True)
        assert result.bytes_sent > 0
        await vb.write_frame(F.make_slider_write_frame(0, 200))
        await asyncio.sleep(0.15)
        assert vb.slider_value(0) == 200
        lines = await vb.drain_console(max_lines=20)
        assert any("go" in l for l in lines)
    finally:
        await vb.disconnect()


@pytest.mark.asyncio
async def test_xml_with_no_blocks_logs_fallback():
    vb = VirtualBoard()
    vb.set_last_xml("<xml></xml>")
    # Empty xml → no synthetic lines (the parser ignores it).
    # Non-empty but no blocks → fallback message.
    vb.set_last_xml("<xml>hi</xml>")
    lines = await vb.drain_console(max_lines=20)
    assert any("no console blocks" in l for l in lines)
