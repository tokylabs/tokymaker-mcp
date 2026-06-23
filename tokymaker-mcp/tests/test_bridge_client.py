"""BridgeClient tests (Phase 6f).

Uses an in-process ASGI app via ``httpx.ASGITransport`` rather than the
network so we don't depend on a real port. Also exercises the
``bridge_unavailable`` and ``bridge_auth_failed`` error paths.
"""

from __future__ import annotations

import base64
import struct

import httpx
import pytest

from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.bridge import auth as auth_mod
from tokymaker_mcp.bridge.server import build_app
from tokymaker_mcp.bridge_client import (
    BridgeAuthFailed,
    BridgeClient,
    BridgeUnavailable,
)


def _patch() -> bytes:
    body = b"".join(struct.pack("<I", i + 1) for i in range(8))
    body += struct.pack("<I", F.xor_checksum(body))
    return body


@pytest.fixture
async def bridge_pair():
    """An (ASGI-backed BridgeClient, token) pair."""
    app, _state, tok = build_app(demo=True)
    auth_mod.write_token(tok)
    transport = httpx.ASGITransport(app=app)
    http_client = httpx.AsyncClient(transport=transport, base_url="http://bridge")
    bc = BridgeClient(url="http://bridge", token=tok, http_client=http_client)
    yield bc, tok
    await http_client.aclose()
    auth_mod.delete_token()


@pytest.mark.asyncio
async def test_health(bridge_pair):
    bc, _ = bridge_pair
    j = await bc.health()
    assert j["ok"] is True


@pytest.mark.asyncio
async def test_state(bridge_pair):
    bc, _ = bridge_pair
    j = await bc.state()
    assert j["ok"] is True
    assert j["connected"] is False


@pytest.mark.asyncio
async def test_scan(bridge_pair):
    bc, _ = bridge_pair
    j = await bc.scan(timeout_s=0.1)
    assert j["count"] == 1
    assert j["boards"][0]["name"].startswith("Tokymaker")


@pytest.mark.asyncio
async def test_connect_upload_slider_disconnect(bridge_pair):
    bc, _ = bridge_pair
    j = await bc.connect(None)
    assert j["connected"] is True
    j = await bc.upload(_patch())
    assert j["ok"] is True
    assert j["bytes_sent"] > 0
    j = await bc.slider(0, 200)
    assert j["slot"] == 0
    j = await bc.disconnect()
    assert j["ok"] is True


@pytest.mark.asyncio
async def test_button(bridge_pair):
    bc, _ = bridge_pair
    await bc.connect(None)
    j = await bc.button("a", True)
    assert j["button_id"] == 0


@pytest.mark.asyncio
async def test_logs(bridge_pair):
    bc, _ = bridge_pair
    await bc.connect(None)
    j = await bc.logs(max_lines=10)
    assert j["ok"] is True


@pytest.mark.asyncio
async def test_emergency_stop(bridge_pair):
    bc, _ = bridge_pair
    j = await bc.emergency_stop()
    assert j["ok"] is True


@pytest.mark.asyncio
async def test_auth_failed():
    app, _state, real_tok = build_app(demo=True)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://b") as h:
        bc = BridgeClient(url="http://b", token="wrong-token", http_client=h)
        with pytest.raises(BridgeAuthFailed):
            await bc.state()


@pytest.mark.asyncio
async def test_bridge_unavailable_no_token_file(tmp_path, monkeypatch):
    monkeypatch.setenv("TOKYMAKER_MCP_USER_DIR", str(tmp_path))
    # Ensure no token file
    from tokymaker_mcp.bridge_client.client import token_path

    tp = token_path()
    if tp.exists():
        tp.unlink()
    bc = BridgeClient(url="http://127.0.0.1:1")  # no token override
    with pytest.raises(BridgeUnavailable):
        await bc.state()


@pytest.mark.asyncio
async def test_bridge_unavailable_connection_refused():
    bc = BridgeClient(url="http://127.0.0.1:1", token="x")
    with pytest.raises(BridgeUnavailable):
        await bc.health()


@pytest.mark.asyncio
async def test_sse_sensors_stream(bridge_pair):
    bc, _ = bridge_pair
    await bc.connect(None)
    events = []
    async for ev in bc.sse_sensors(duration_s=0.5):
        events.append(ev)
        if len(events) >= 2:
            break
    assert len(events) >= 1
