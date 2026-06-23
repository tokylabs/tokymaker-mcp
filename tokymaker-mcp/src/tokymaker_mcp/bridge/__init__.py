"""Tokymaker BLE bridge (Phase 6f).

A long-running FastAPI sidecar process that owns the bleak BLE primitives.
The MCP server talks to this bridge over HTTP on localhost so that BLE
permission (macOS TCC) can be granted to the user's Terminal — which spawns
the bridge — instead of Claude Code, which spawns the MCP.
"""

from .auth import generate_token, write_token, read_token, token_path
from .server import build_app, run, BridgeState

__all__ = [
    "build_app",
    "run",
    "BridgeState",
    "generate_token",
    "write_token",
    "read_token",
    "token_path",
]
