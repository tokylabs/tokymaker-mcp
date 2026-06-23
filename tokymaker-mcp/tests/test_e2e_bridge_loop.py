"""End-to-end: spawn ``tokymaker-bridge --demo`` as a real subprocess,
then drive it through the BridgeClient. This proves the full Phase 6f
architecture works with real OS-level process boundaries and real HTTP.
"""

from __future__ import annotations

import asyncio
import base64
import os
import socket
import struct
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.bridge_client import BridgeClient


def _free_port() -> int:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def _patch() -> bytes:
    body = b"".join(struct.pack("<I", i + 1) for i in range(8))
    body += struct.pack("<I", F.xor_checksum(body))
    return body


def _wait_port(port: int, timeout: float = 8.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                return True
        except OSError:
            time.sleep(0.1)
    return False


@pytest.fixture
def bridge_subproc(tmp_path):
    user_dir = tmp_path / "mcp-user"
    user_dir.mkdir()
    env = os.environ.copy()
    env["TOKYMAKER_MCP_USER_DIR"] = str(user_dir)
    port = _free_port()

    # Locate the venv's tokymaker-bridge binary
    bin_path = Path(sys.executable).parent / "tokymaker-bridge"
    if not bin_path.exists():
        pytest.skip(f"tokymaker-bridge not installed at {bin_path}")

    proc = subprocess.Popen(
        [str(bin_path), "--demo", "--port", str(port)],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        if not _wait_port(port):
            proc.terminate()
            stderr = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
            pytest.fail(f"Bridge subprocess didn't open port {port}.\nstderr:\n{stderr}")
        yield port, user_dir
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=3.0)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.mark.asyncio
async def test_bridge_subprocess_roundtrip(bridge_subproc):
    port, user_dir = bridge_subproc
    token_file = user_dir / "bridge.token"
    # The bridge should have written its token
    deadline = time.monotonic() + 3.0
    while not token_file.exists() and time.monotonic() < deadline:
        await asyncio.sleep(0.1)
    assert token_file.exists()
    tok = token_file.read_text(encoding="ascii").strip()

    client = BridgeClient(url=f"http://127.0.0.1:{port}", token=tok)
    try:
        # health
        h = await client.health()
        assert h["ok"] is True
        # state
        s = await client.state()
        assert s["ok"] is True
        # full lifecycle
        sc = await client.scan(timeout_s=0.1)
        assert sc["count"] == 1
        cn = await client.connect(None)
        assert cn["connected"] is True
        up = await client.upload(_patch())
        assert up["ok"] is True
        sl = await client.slider(0, 100)
        assert sl["ok"] is True
        st = await client.stop()
        assert st["ok"] is True
        dc = await client.disconnect()
        assert dc["ok"] is True
    finally:
        await client.aclose()
