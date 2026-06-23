"""HTTP client to the tokymaker-bridge sidecar (Phase 6f).

The MCP server (which cannot get macOS Bluetooth TCC permission because it's
spawned by Claude Code) talks to a long-running bridge process that the user
launches from their Terminal. The bridge inherits Terminal's Bluetooth
permission and owns the bleak BLE primitives.

Public entry point: :class:`BridgeClient`.
"""

from .client import BridgeClient, get_default_client, reset_default_client
from .exceptions import (
    BridgeAuthFailed,
    BridgeError,
    BridgeNotImplemented,
    BridgeTimeout,
    BridgeUnavailable,
)

__all__ = [
    "BridgeClient",
    "BridgeAuthFailed",
    "BridgeError",
    "BridgeNotImplemented",
    "BridgeTimeout",
    "BridgeUnavailable",
    "get_default_client",
    "reset_default_client",
]
