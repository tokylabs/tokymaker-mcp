"""Exceptions raised by :class:`BridgeClient`.

These are caught at the tool layer (``tools/hardware.py``) and translated
into structured ``{ok: false, code, message, fix_hint}`` payloads for the
LLM.
"""

from __future__ import annotations


class BridgeError(RuntimeError):
    """Base class for bridge-client failures."""

    code: str = "bridge_error"
    fix_hint: str | None = None


class BridgeUnavailable(BridgeError):
    """The bridge process isn't reachable (not running, refused conn, etc.)."""

    code = "bridge_unavailable"
    fix_hint = (
        "Open your Terminal and run: tokymaker-bridge\n"
        "(This grants BLE access by inheriting Terminal's Bluetooth permission.)"
    )


class BridgeAuthFailed(BridgeError):
    """Token mismatch (HTTP 401)."""

    code = "bridge_auth_failed"
    fix_hint = (
        "The bridge token on disk doesn't match the running bridge. "
        "Restart the bridge in Terminal and retry."
    )


class BridgeTimeout(BridgeError):
    """A request to the bridge timed out."""

    code = "bridge_timeout"


class BridgeNotImplemented(BridgeError):
    """The bridge replied with a not_implemented error."""

    code = "bridge_not_implemented"
