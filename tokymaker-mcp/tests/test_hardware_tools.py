"""Hardware tools — each Tier 3 tool exercised against the VirtualBoard.

We replace the active client with a fresh VirtualBoard per test via the
``virtual_board`` fixture.
"""

from __future__ import annotations

import asyncio
import base64
import struct

import pytest

from tokymaker_mcp import runtime
from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.ble.virtual import VirtualBoard
from tokymaker_mcp.tools import hardware as hw


@pytest.fixture
def virtual_board():
    runtime.reset_for_tests()
    runtime.set_demo_mode(True)
    vb = VirtualBoard(sensor_frame_rate_hz=20.0)
    runtime.set_active_client(vb)
    yield vb
    # Best-effort cleanup
    async def _close():
        try:
            await vb.disconnect()
        except Exception:
            pass
    try:
        asyncio.get_event_loop().run_until_complete(_close())
    except Exception:
        pass
    runtime.reset_for_tests()


def _make_patch_b64(n: int = 8) -> str:
    body = b"".join(struct.pack("<I", i + 1) for i in range(n))
    body += struct.pack("<I", F.xor_checksum(body))
    return base64.b64encode(body).decode("ascii")


# ---------------------------------------------------------------------------
# list_boards
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_list_boards_demo(virtual_board):
    res = await hw.list_boards(scan_timeout_s=0.1)
    assert res["ok"] is True
    assert res["count"] == 1
    assert res["simulated"] is True


@pytest.mark.asyncio
async def test_list_boards_invalid_timeout(virtual_board):
    res = await hw.list_boards(scan_timeout_s=0)
    assert res["ok"] is False
    assert res["code"] == "invalid_filter"


# ---------------------------------------------------------------------------
# connect / disconnect / get_state
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_connect_disconnect(virtual_board):
    r = await hw.connect_board()
    assert r["ok"] is True
    assert r["board"]["address"]
    r2 = await hw.get_state()
    assert r2["connected"] is True
    r3 = await hw.disconnect_board()
    assert r3["ok"] is True


@pytest.mark.asyncio
async def test_get_state_no_connection(virtual_board):
    r = await hw.get_state()
    assert r["ok"] is True
    assert r["connected"] is False


# ---------------------------------------------------------------------------
# upload_program
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_upload_program_b64(virtual_board):
    await hw.connect_board()
    res = await hw.upload_program(patch_bin_b64=_make_patch_b64(16))
    assert res["ok"] is True
    assert res["bytes_sent"] > 0
    assert res["chunks"] >= 1
    assert res["simulated"] is True


@pytest.mark.asyncio
async def test_upload_program_invalid_b64(virtual_board):
    await hw.connect_board()
    res = await hw.upload_program(patch_bin_b64="!!!not-base64@@@")
    assert res["ok"] is False
    assert res["code"] in ("invalid_filter",)


@pytest.mark.asyncio
async def test_upload_program_no_inputs(virtual_board):
    await hw.connect_board()
    res = await hw.upload_program()
    assert res["ok"] is False
    assert res["code"] == "invalid_filter"


@pytest.mark.asyncio
async def test_upload_program_xml_falls_back_when_tier2_missing(virtual_board, monkeypatch):
    await hw.connect_board()

    async def _raise_unavailable(_xml):
        raise hw._CompileNotAvailable("authoring.compile_xml not available in this test")

    monkeypatch.setattr(hw, "_compile_xml_via_tier2", _raise_unavailable)
    res = await hw.upload_program(xml="<xml></xml>")
    assert res["ok"] is False
    assert res["code"] in ("compile_unavailable", "compile_failed")


@pytest.mark.asyncio
async def test_upload_program_too_large(virtual_board):
    await hw.connect_board()
    # 16 KB + 4 bytes = oversize
    huge = b"\x00" * (F.PATCH_MAX_LEN + 4)
    res = await hw.upload_program(patch_bin_b64=base64.b64encode(huge).decode("ascii"))
    assert res["ok"] is False
    assert res["code"] == "patch_too_large"


@pytest.mark.asyncio
async def test_upload_program_when_disconnected(virtual_board):
    res = await hw.upload_program(patch_bin_b64=_make_patch_b64(4))
    assert res["ok"] is False
    assert res["code"] == "board_not_connected"


# ---------------------------------------------------------------------------
# stop_program
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_stop_program(virtual_board):
    await hw.connect_board()
    res = await hw.stop_program()
    assert res["ok"] is True


# ---------------------------------------------------------------------------
# tail_console
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_tail_console_returns_xml_lines(virtual_board):
    await hw.connect_board()
    xml = "<xml><block type=\"console_print\"><field name=\"TEXT\">helo</field></block></xml>"
    virtual_board.set_last_xml(xml)
    res = await hw.tail_console(duration_s=0.5)
    assert res["ok"] is True
    assert any("helo" in l for l in res["lines"])


@pytest.mark.asyncio
async def test_tail_console_until_match(virtual_board):
    await hw.connect_board()
    xml = "<xml><block type=\"console_print\"><field name=\"TEXT\">stop</field></block></xml>"
    virtual_board.set_last_xml(xml)
    res = await hw.tail_console(duration_s=2.0, until_match="stop")
    assert res["ok"] is True
    assert res["matched"] is True


# ---------------------------------------------------------------------------
# read_logs
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_read_logs_virtual(virtual_board):
    await hw.connect_board()
    res = await hw.read_logs(max_lines=10)
    assert res["ok"] is True


# ---------------------------------------------------------------------------
# slider_write
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_slider_write_ok(virtual_board):
    await hw.connect_board()
    res = await hw.slider_write(0, 100)
    assert res["ok"] is True
    assert virtual_board.slider_value(0) == 100


@pytest.mark.asyncio
async def test_slider_write_bad_value(virtual_board):
    await hw.connect_board()
    res = await hw.slider_write(0, 300)
    assert res["ok"] is False


@pytest.mark.asyncio
async def test_slider_write_bad_slot(virtual_board):
    await hw.connect_board()
    res = await hw.slider_write(5, 100)
    assert res["ok"] is False


@pytest.mark.asyncio
async def test_slider_write_string_slot(virtual_board):
    await hw.connect_board()
    res = await hw.slider_write("1", 50)
    assert res["ok"] is True


@pytest.mark.asyncio
async def test_slider_write_unknown_name(virtual_board):
    await hw.connect_board()
    res = await hw.slider_write("nonexistent", 50)
    assert res["ok"] is False
    assert res["code"] == "unknown_slider"


# ---------------------------------------------------------------------------
# sensor_subscribe
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_sensor_subscribe_collects(virtual_board):
    await hw.connect_board()
    res = await hw.sensor_subscribe(duration_s=0.3)
    assert res["ok"] is True
    assert res["count"] > 0


@pytest.mark.asyncio
async def test_sensor_subscribe_filtered(virtual_board):
    await hw.connect_board()
    await hw.slider_write(0, 77)
    res = await hw.sensor_subscribe(name_or_slot=0, duration_s=0.3)
    assert res["ok"] is True
    assert all(s["name"] == "slider0" for s in res["samples"])


# ---------------------------------------------------------------------------
# inject_button
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_inject_button_by_name(virtual_board):
    await hw.connect_board()
    res = await hw.inject_button("a", True)
    assert res["ok"] is True
    assert res["button_id"] == 0


@pytest.mark.asyncio
async def test_inject_button_by_int_string(virtual_board):
    await hw.connect_board()
    res = await hw.inject_button("5", False)
    assert res["ok"] is True


@pytest.mark.asyncio
async def test_inject_button_unknown(virtual_board):
    await hw.connect_board()
    res = await hw.inject_button("zoom", True)
    assert res["ok"] is False
    assert res["code"] == "unknown_button"


# ---------------------------------------------------------------------------
# emergency_stop
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_emergency_stop_when_connected(virtual_board):
    await hw.connect_board()
    res = await hw.emergency_stop()
    assert res["ok"] is True
    assert res["stopped"] is True


@pytest.mark.asyncio
async def test_emergency_stop_when_not_connected(virtual_board):
    res = await hw.emergency_stop()
    assert res["ok"] is True


@pytest.mark.asyncio
async def test_emergency_stop_resets_sliders(virtual_board):
    await hw.connect_board()
    await hw.slider_write(0, 200)
    await hw.emergency_stop()
    # Demo: emergency_stop_simulated zeros the slider store.
    assert virtual_board.slider_value(0) == 0


# ---------------------------------------------------------------------------
# no_ble mode
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_no_ble_mode_blocks_tools(virtual_board):
    runtime.set_no_ble(True)
    runtime.set_active_client(None)
    res = await hw.list_boards()
    assert res["ok"] is False
    assert res["code"] == "ble_disabled"
