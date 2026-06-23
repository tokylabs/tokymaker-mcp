"""Bridge auth — bearer-token generation + verification.

A fresh 32-byte hex token is generated when the bridge starts and written
to ``~/.tokymaker-mcp/bridge.token`` with mode 0600. The MCP-side client
reads the same file. Token is deleted on bridge shutdown.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path

from .. import paths


def token_path() -> Path:
    return paths.user_dir() / "bridge.token"


def generate_token() -> str:
    """Return a fresh 64-hex-char (32-byte) token."""
    return secrets.token_hex(32)


def write_token(token: str) -> Path:
    """Write ``token`` to the token file with mode 0600. Returns the path."""
    p = token_path()
    p.write_text(token, encoding="ascii")
    try:
        os.chmod(p, 0o600)
    except OSError:  # pragma: no cover - Windows fallback
        pass
    return p


def read_token() -> str | None:
    """Read the token file. Returns None if missing/unreadable."""
    p = token_path()
    if not p.exists():
        return None
    try:
        return p.read_text(encoding="ascii").strip() or None
    except OSError:
        return None


def delete_token() -> None:
    p = token_path()
    try:
        if p.exists():
            p.unlink()
    except OSError:  # pragma: no cover
        pass


def verify_bearer(header_value: str | None, expected: str) -> bool:
    """Constant-time comparison of an ``Authorization: Bearer <token>`` header."""
    if not header_value or not expected:
        return False
    parts = header_value.split(None, 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return False
    return secrets.compare_digest(parts[1].strip(), expected.strip())
