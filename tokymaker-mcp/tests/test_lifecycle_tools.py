"""Lifecycle tools — flash_firmware (gated), reset_board, clear_upload_lock, doctor."""

from __future__ import annotations

import pytest

from tokymaker_mcp import config as config_mod
from tokymaker_mcp import paths, runtime
from tokymaker_mcp.ble.virtual import VirtualBoard
from tokymaker_mcp.tools import lifecycle as lc
from tokymaker_mcp.tools import hardware as hw


@pytest.fixture(autouse=True)
def _reset_runtime():
    runtime.reset_for_tests()
    runtime.set_demo_mode(True)
    yield
    runtime.reset_for_tests()


@pytest.fixture
def gated_off(tmp_path, monkeypatch):
    # Make sure dangerous_ops_enabled is False.
    p = paths.config_path()
    p.write_text(config_mod.DEFAULT_TOML, encoding="utf-8")
    yield


@pytest.mark.asyncio
async def test_doctor_stub_returns_surface():
    res = await lc.doctor()
    assert res["ok"] is True
    assert res["overall"] in ("ok", "degraded")
    assert isinstance(res["checks"], list)
    assert any(c["name"] == "bluetooth_present" for c in res["checks"])


@pytest.mark.asyncio
async def test_flash_firmware_gated_off(gated_off):
    res = await lc.flash_firmware()
    assert res["ok"] is False
    assert res["code"] == "dangerous_op_disabled"


@pytest.mark.asyncio
async def test_clear_upload_lock_gated_off(gated_off):
    res = await lc.clear_upload_lock(confirm=True)
    assert res["ok"] is False
    assert res["code"] == "dangerous_op_disabled"


@pytest.mark.asyncio
async def test_clear_upload_lock_requires_confirm(tmp_path):
    # Enable dangerous ops, then call without confirm.
    p = paths.config_path()
    p.write_text(
        config_mod.DEFAULT_TOML.replace(
            "dangerous_ops_enabled = false", "dangerous_ops_enabled = true"
        ),
        encoding="utf-8",
    )
    res = await lc.clear_upload_lock(confirm=False)
    assert res["ok"] is False
    assert res["code"] == "confirmation_required"


@pytest.mark.asyncio
async def test_flash_firmware_enabled_returns_not_implemented():
    p = paths.config_path()
    p.write_text(
        config_mod.DEFAULT_TOML.replace(
            "dangerous_ops_enabled = false", "dangerous_ops_enabled = true"
        ),
        encoding="utf-8",
    )
    res = await lc.flash_firmware()
    assert res["ok"] is False
    assert res["code"] == "not_implemented"


@pytest.mark.asyncio
async def test_reset_board_no_connection():
    res = await lc.reset_board()
    assert res["ok"] is True
    assert "skipped" in res["reconnect"]


@pytest.mark.asyncio
async def test_reset_board_with_connection():
    vb = VirtualBoard()
    runtime.set_active_client(vb)
    await hw.connect_board()
    res = await lc.reset_board()
    assert res["ok"] is True
    assert res["reconnect"] == "ok"
    await vb.disconnect()


@pytest.mark.asyncio
async def test_doctor_marks_state():
    from tokymaker_mcp import state

    await lc.doctor()
    s = state.load_state()
    assert s.get("doctor_last_status") in ("ok", "degraded")
