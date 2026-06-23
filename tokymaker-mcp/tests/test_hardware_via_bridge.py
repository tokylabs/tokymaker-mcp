"""Hardware tools — routed through the bridge sidecar (Phase 6f).

Verifies that with ``runtime.set_bridge_required(True)`` and no active
in-process client, every Tier 3 tool routes its work through the
``BridgeClient`` (which is itself backed by an in-process ASGI app).
"""

from __future__ import annotations

import base64
import struct

import httpx
import pytest

import tokymaker_mcp.bridge_client.client as bc_module
from tokymaker_mcp import runtime
from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.bridge import auth as auth_mod
from tokymaker_mcp.bridge.server import build_app
from tokymaker_mcp.bridge_client import BridgeClient
from tokymaker_mcp.tools import hardware as hw


def _patch() -> bytes:
    body = b"".join(struct.pack("<I", i + 1) for i in range(8))
    body += struct.pack("<I", F.xor_checksum(body))
    return body


@pytest.fixture
async def bridge_routed():
    app, _state, tok = build_app(demo=True)
    auth_mod.write_token(tok)
    transport = httpx.ASGITransport(app=app)
    http_client = httpx.AsyncClient(transport=transport, base_url="http://bridge")
    client = BridgeClient(url="http://bridge", token=tok, http_client=http_client)

    # Force tools/hardware.py to talk to our test client
    bc_module._default = client
    runtime.reset_for_tests()
    runtime.set_bridge_required(True)
    try:
        yield client
    finally:
        await http_client.aclose()
        bc_module._default = None
        runtime.reset_for_tests()
        auth_mod.delete_token()


@pytest.mark.asyncio
async def test_list_boards_via_bridge(bridge_routed):
    r = await hw.list_boards(scan_timeout_s=0.1)
    assert r["ok"] is True
    assert r["count"] == 1
    assert r["simulated"] is True


@pytest.mark.asyncio
async def test_connect_via_bridge(bridge_routed):
    r = await hw.connect_board()
    assert r["ok"] is True
    assert r["board"]["address"]


@pytest.mark.asyncio
async def test_upload_via_bridge(bridge_routed):
    await hw.connect_board()
    b64 = base64.b64encode(_patch()).decode("ascii")
    r = await hw.upload_program(patch_bin_b64=b64)
    assert r["ok"] is True
    assert r["bytes_sent"] > 0


@pytest.mark.asyncio
async def test_slider_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.slider_write(0, 200)
    assert r["ok"] is True
    assert r["slot"] == 0


@pytest.mark.asyncio
async def test_button_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.inject_button("a", True)
    assert r["ok"] is True


@pytest.mark.asyncio
async def test_stop_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.stop_program()
    assert r["ok"] is True


@pytest.mark.asyncio
async def test_emergency_stop_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.emergency_stop()
    assert r["ok"] is True


@pytest.mark.asyncio
async def test_disconnect_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.disconnect_board()
    assert r["ok"] is True


@pytest.mark.asyncio
async def test_get_state_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.get_state()
    assert r["ok"] is True
    assert r["connected"] is True


@pytest.mark.asyncio
async def test_sensor_subscribe_via_bridge(bridge_routed):
    await hw.connect_board()
    r = await hw.sensor_subscribe(duration_s=0.5)
    assert r["ok"] is True


# -------------------------------------------------------------- error surface


@pytest.mark.asyncio
async def test_bridge_unavailable_error_surface(tmp_path, monkeypatch):
    """When bridge_required is set and no bridge is reachable, hardware tools
    must surface ``bridge_unavailable`` with the actionable fix_hint."""
    monkeypatch.setenv("TOKYMAKER_MCP_USER_DIR", str(tmp_path))
    # Re-prime state inside the new dir
    from tokymaker_mcp import state

    state.save_state({
        "schema_version": 1,
        "first_run": False,
        "first_run_ts": "2026-01-01T00:00:00Z",
        "doctor_last_run": "2026-01-01T00:00:00Z",
        "doctor_last_status": "ok",
        "demo_mode": False,
        "current_board": None,
    })
    bc_module._default = BridgeClient(url="http://127.0.0.1:1", token="x")
    runtime.reset_for_tests()
    runtime.set_bridge_required(True)
    try:
        r = await hw.list_boards(scan_timeout_s=0.1)
        assert r["ok"] is False
        assert r["code"] == "bridge_unavailable"
        assert "tokymaker-bridge" in r.get("fix_hint", "")
    finally:
        bc_module._default = None
        runtime.reset_for_tests()
