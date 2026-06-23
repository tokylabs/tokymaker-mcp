"""Bridge HTTP server tests (Phase 6f).

Exercises every endpoint against an in-process ASGI app in --demo mode.
"""

from __future__ import annotations

import base64
import os
import stat
import struct

import pytest
from httpx import ASGITransport, AsyncClient

from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.bridge import auth as auth_mod
from tokymaker_mcp.bridge.server import build_app


def _make_patch() -> bytes:
    body = b"".join(struct.pack("<I", i + 1) for i in range(8))
    body += struct.pack("<I", F.xor_checksum(body))
    return body


@pytest.fixture
def app_and_token():
    app, state, tok = build_app(demo=True)
    # Also exercise the on-disk path
    auth_mod.write_token(tok)
    yield app, tok, state
    auth_mod.delete_token()


@pytest.fixture
async def client(app_and_token):
    app, tok, _ = app_and_token
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c, tok


# ----------------------------------------------------------- token / file mode

def test_token_generation_is_unique():
    a, b = auth_mod.generate_token(), auth_mod.generate_token()
    assert a != b
    assert len(a) == 64  # 32 bytes hex


def test_token_file_mode_0600(tmp_path, monkeypatch):
    monkeypatch.setenv("TOKYMAKER_MCP_USER_DIR", str(tmp_path))
    tok = auth_mod.generate_token()
    p = auth_mod.write_token(tok)
    assert p.exists()
    if os.name != "nt":
        mode = stat.S_IMODE(p.stat().st_mode)
        assert mode == 0o600


# ----------------------------------------------------------------------- /healthz

@pytest.mark.asyncio
async def test_healthz_no_auth_required(client):
    c, _ = client
    r = await c.get("/healthz")
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True
    assert "version" in j


# ----------------------------------------------------------------------- auth

@pytest.mark.asyncio
async def test_state_requires_auth(client):
    c, _ = client
    r = await c.get("/state")
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_state_bad_token(client):
    c, _ = client
    r = await c.get("/state", headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_state_ok(client):
    c, tok = client
    r = await c.get("/state", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True
    assert j["demo"] is True
    assert j["connected"] is False


# ------------------------------------------------------------------ scan

@pytest.mark.asyncio
async def test_scan(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    r = await c.post("/scan", json={"timeout_s": 0.1}, headers=h)
    assert r.status_code == 200
    j = r.json()
    assert j["count"] == 1
    assert j["boards"][0]["name"].startswith("Tokymaker")


@pytest.mark.asyncio
async def test_scan_validation(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    r = await c.post("/scan", json={"timeout_s": 999}, headers=h)
    assert r.status_code == 422


# ------------------------------------------------------------------ connect/disconnect

@pytest.mark.asyncio
async def test_connect_disconnect(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    r = await c.post("/connect", json={"name_or_address": None}, headers=h)
    assert r.status_code == 200
    assert r.json()["connected"] is True
    r = await c.get("/state", headers=h)
    assert r.json()["connected"] is True
    r = await c.post("/disconnect", json={}, headers=h)
    assert r.json()["disconnected"] is True


# ------------------------------------------------------------------ upload

@pytest.mark.asyncio
async def test_upload_requires_connect(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    b64 = base64.b64encode(_make_patch()).decode("ascii")
    r = await c.post("/upload", json={"patch_b64": b64}, headers=h)
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_upload_full_path(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    b64 = base64.b64encode(_make_patch()).decode("ascii")
    r = await c.post("/upload", json={"patch_b64": b64}, headers=h)
    assert r.status_code == 200
    j = r.json()
    assert j["ok"] is True
    assert j["bytes_sent"] > 0


@pytest.mark.asyncio
async def test_upload_bad_b64(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.post("/upload", json={"patch_b64": "!!!notb64"}, headers=h)
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_upload_too_large(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    big = base64.b64encode(b"\x00" * (17 * 1024)).decode("ascii")
    r = await c.post("/upload", json={"patch_b64": big}, headers=h)
    assert r.status_code == 413


# ------------------------------------------------------------------ slider / button

@pytest.mark.asyncio
async def test_slider(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.post("/slider", json={"slot": 1, "value": 200}, headers=h)
    assert r.status_code == 200
    assert r.json()["slot"] == 1


@pytest.mark.asyncio
async def test_slider_validation(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.post("/slider", json={"slot": 9, "value": 50}, headers=h)
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_button(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.post("/button", json={"id": "a", "pressed": True}, headers=h)
    assert r.status_code == 200
    assert r.json()["button_id"] == 0
    r = await c.post("/button", json={"id": "zzz", "pressed": True}, headers=h)
    assert r.status_code == 400


# ------------------------------------------------------------------ stop / emergency_stop

@pytest.mark.asyncio
async def test_stop(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.post("/stop", json={}, headers=h)
    assert r.status_code == 200
    assert r.json()["stopped"] is True


@pytest.mark.asyncio
async def test_emergency_stop_without_connect(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    r = await c.post("/emergency_stop", json={}, headers=h)
    assert r.status_code == 200
    assert r.json()["stopped"] is True


@pytest.mark.asyncio
async def test_emergency_stop_after_connect(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.post("/emergency_stop", json={}, headers=h)
    assert r.status_code == 200
    assert r.json()["stopped"] is True


# ------------------------------------------------------------------ logs

@pytest.mark.asyncio
async def test_logs_demo(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    r = await c.get("/logs?max_lines=20", headers=h)
    assert r.status_code == 200
    j = r.json()
    assert j["source"] == "virtual_console"


# ------------------------------------------------------------------ SSE

@pytest.mark.asyncio
async def test_sse_sensors_emits_events(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    events: list[str] = []
    async with c.stream(
        "GET", "/sse/sensors?duration_s=0.5", headers=h, timeout=5.0
    ) as r:
        assert r.status_code == 200
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                events.append(line)
                if len(events) >= 2:
                    break
    assert len(events) >= 1


@pytest.mark.asyncio
async def test_sse_console_emits_events(client):
    c, tok = client
    h = {"Authorization": f"Bearer {tok}"}
    await c.post("/connect", json={"name_or_address": None}, headers=h)
    # Upload to seed console output
    b64 = base64.b64encode(_make_patch()).decode("ascii")
    await c.post("/upload", json={"patch_b64": b64}, headers=h)
    events: list[str] = []
    async with c.stream(
        "GET", "/sse/console?duration_s=0.5", headers=h, timeout=5.0
    ) as r:
        assert r.status_code == 200
        async for line in r.aiter_lines():
            if line.startswith("data:"):
                events.append(line)
                if len(events) >= 2:
                    break
    assert len(events) >= 1


@pytest.mark.asyncio
async def test_sse_requires_auth(client):
    c, _ = client
    r = await c.get("/sse/sensors?duration_s=0.1")
    assert r.status_code == 401
