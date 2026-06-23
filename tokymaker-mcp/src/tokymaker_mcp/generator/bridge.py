"""Python <-> Node subprocess bridge for the Blockly Arduino generator.

The Node script lives at ``node_wrapper/generate.mjs``. It reads XML from
stdin and prints generated C++ to stdout.

Concurrency: bounded per-process LRU cache keyed by the SHA-256 of the
input XML, so a typical validate→preview→compile loop only spawns Node
once.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional

log = logging.getLogger(__name__)


class NodeBridgeError(RuntimeError):
    """Generic generator failure (subprocess returned non-zero)."""

    def __init__(self, message: str, *, code: str = "generator_failed", stderr: str = ""):
        super().__init__(message)
        self.code = code
        self.stderr = stderr


class NodeBridgeTimeout(NodeBridgeError):
    def __init__(self, timeout_ms: int):
        super().__init__(
            f"Node generator timed out after {timeout_ms} ms.",
            code="generator_timeout",
        )


class NodeNotFound(NodeBridgeError):
    def __init__(self, node_path: str):
        super().__init__(
            f"Node executable not found at '{node_path}'. Install Node ≥20 and "
            f"update `node_path` in ~/.tokymaker-mcp/config.toml.",
            code="node_not_found",
        )


_CACHE: dict[str, str] = {}
_CACHE_MAX = 32


def clear_cache() -> None:
    _CACHE.clear()


def _wrapper_path() -> Path:
    return Path(__file__).parent / "node_wrapper" / "generate.mjs"


def _resolve_node(node_path: str) -> str:
    """Return an absolute path to the node binary, or raise NodeNotFound."""
    if os.path.sep in node_path or node_path.startswith("."):
        p = Path(node_path).expanduser().resolve()
        if not p.exists():
            raise NodeNotFound(node_path)
        return str(p)
    found = shutil.which(node_path)
    if not found:
        raise NodeNotFound(node_path)
    return found


def _load_blockly_path() -> str:
    """Resolve where the vendored Blockly fork lives."""
    from .. import paths

    override = os.environ.get("TOKYMAKER_MCP_BLOCKLY_ROOT")
    if override:
        return str(Path(override).expanduser())
    # When running inside the .app bundle, the Blockly fork lives at
    # Contents/Resources/blockly/.
    bundle = paths.app_bundle_root()
    if bundle is not None:
        bundled = bundle / "Contents" / "Resources" / "blockly"
        if bundled.exists():
            return str(bundled)
    # Default: <kb_root>/blockly
    candidate = paths.kb_root() / "blockly"
    return str(candidate)


def xml_to_arduino_sync(
    xml: str,
    *,
    node_path: str = "node",
    timeout_ms: int = 5000,
    blockly_path: Optional[str] = None,
) -> str:
    """Synchronous variant — used from tests and from threaded callers.

    The MCP tool layer wraps this in :func:`asyncio.to_thread` via the
    async helper :func:`xml_to_arduino` so it doesn't block the event loop.
    """
    if not xml or not xml.strip():
        raise NodeBridgeError("Empty XML input.", code="xml_parse_failed")

    key = hashlib.sha256(xml.encode("utf-8")).hexdigest()
    if key in _CACHE:
        return _CACHE[key]

    node_bin = _resolve_node(node_path)
    blockly_root = blockly_path or _load_blockly_path()
    script = _wrapper_path()
    if not script.exists():
        raise NodeBridgeError(
            f"generate.mjs missing at {script}", code="generator_failed"
        )

    env = os.environ.copy()
    env["TOKYMAKER_BLOCKLY_ROOT"] = blockly_root

    log.info(
        "generator: spawning node %s (blockly=%s, timeout=%dms)",
        script, blockly_root, timeout_ms,
    )

    try:
        proc = subprocess.run(  # noqa: S603 - args fixed, shell=False
            [node_bin, str(script)],
            input=xml.encode("utf-8"),
            capture_output=True,
            timeout=timeout_ms / 1000.0,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise NodeBridgeTimeout(timeout_ms) from exc
    except FileNotFoundError as exc:
        raise NodeNotFound(node_path) from exc

    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace")
        # If the Node script wrote a JSON envelope to stderr, pull its message.
        msg = stderr.strip().splitlines()[-1] if stderr else f"exit {proc.returncode}"
        try:
            env_msg = json.loads(stderr.strip().splitlines()[-1])
            msg = env_msg.get("message") or msg
        except Exception:
            pass
        raise NodeBridgeError(msg, code="generator_failed", stderr=stderr)

    out = proc.stdout.decode("utf-8", errors="replace")
    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.pop(next(iter(_CACHE)))
    _CACHE[key] = out
    return out


async def xml_to_arduino(
    xml: str,
    *,
    node_path: str = "node",
    timeout_ms: int = 5000,
    blockly_path: Optional[str] = None,
) -> str:
    """Async wrapper. Runs the blocking subprocess in a thread to avoid
    starving the event loop."""
    return await asyncio.to_thread(
        xml_to_arduino_sync,
        xml,
        node_path=node_path,
        timeout_ms=timeout_ms,
        blockly_path=blockly_path,
    )
