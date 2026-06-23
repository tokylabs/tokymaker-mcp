"""Cross-platform path resolution.

In Phase 6a we do NOT bundle the KB inside the wheel. The KB markdown / JSON
sits at the parent of the package directory (`../`) — i.e. the
"Tokymaker Knowledge base/" folder. Phase 6e will move bundled copies into
`~/.tokymaker-mcp/kb/` via a `setup` subcommand. For now, resolve from the
parent of the package source tree, with an env override for tests.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Optional

from platformdirs import user_data_dir


APP_NAME = "tokymaker-mcp"


def user_dir() -> Path:
    """Return ``~/.tokymaker-mcp/`` (or platform equivalent)."""
    override = os.environ.get("TOKYMAKER_MCP_USER_DIR")
    if override:
        p = Path(override).expanduser()
    else:
        # Per v2 §6.1, the literal `~/.tokymaker-mcp/` path is the contract on
        # Unix; on Windows platformdirs gives `%APPDATA%\tokymaker-mcp\`.
        # We honour the contract on macOS/Linux by using ~/.tokymaker-mcp/
        # directly (platformdirs would give ~/Library/Application Support/...).
        home = Path.home()
        if os.name == "nt":  # pragma: no cover - Windows path
            p = Path(user_data_dir(APP_NAME, appauthor=False, roaming=True))
        else:
            p = home / ".tokymaker-mcp"
    p.mkdir(parents=True, exist_ok=True)
    return p


def config_path() -> Path:
    return user_dir() / "config.toml"


def state_path() -> Path:
    return user_dir() / "state.json"


def boards_path() -> Path:
    return user_dir() / "boards.json"


def memory_dir() -> Path:
    p = user_dir() / "memory"
    p.mkdir(parents=True, exist_ok=True)
    return p


def session_memory_dir(session_id: str) -> Path:
    p = memory_dir() / session_id
    (p / "xml").mkdir(parents=True, exist_ok=True)
    return p


def logs_dir() -> Path:
    override = os.environ.get("TOKYMAKER_MCP_USER_DIR")
    if override:
        p = Path(override).expanduser() / "logs"
    else:
        p = user_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def package_root() -> Path:
    """Directory containing the installed `tokymaker_mcp` package."""
    return Path(__file__).resolve().parent


def app_bundle_root() -> Optional[Path]:
    """If running inside a macOS .app bundle, return the bundle root.

    A bundle root is the path ending in ``.app`` that contains
    ``Contents/Info.plist``. py2app installs site-packages under
    ``Contents/Resources/lib/python3.x/site-packages/`` so we walk up
    from ``__file__`` looking for the ``.app`` directory.
    """
    p = package_root()
    for parent in [p] + list(p.parents):
        if parent.suffix == ".app" and (parent / "Contents" / "Info.plist").exists():
            return parent
    # Also honour sys.executable being inside a bundle (alias mode launches)
    try:
        exe = Path(sys.executable).resolve()
    except OSError:
        return None
    for parent in exe.parents:
        if parent.suffix == ".app" and (parent / "Contents" / "Info.plist").exists():
            return parent
    return None


def kb_root() -> Path:
    """Where Phase 6a resolves KB files from.

    Resolution order:
    1. ``TOKYMAKER_MCP_KB_ROOT`` env var (tests, dev overrides).
    2. ``<bundle>/Contents/Resources/kb/`` — when running inside the
       packaged ``tokymaker-mcp.app`` (Phase 6d).
    3. ``<package>/kb/`` — bundled inside the wheel (pip / uvx install). The
       build step stages the KB here; see ``scripts/build_wheel.sh``.
    4. ``../`` relative to the package — the "Tokymaker Knowledge base/"
       folder when the package is installed via ``pip install -e .`` from
       inside it.
    5. ``~/.tokymaker-mcp/kb/`` — Phase 6e's bundled install path.
    """
    override = os.environ.get("TOKYMAKER_MCP_KB_ROOT")
    if override:
        return Path(override).expanduser()

    bundle = app_bundle_root()
    if bundle is not None:
        bundled_kb = bundle / "Contents" / "Resources" / "kb"
        if (bundled_kb / "blocks.json").exists():
            return bundled_kb

    # Bundled inside the wheel: <site-packages>/tokymaker_mcp/kb/
    in_package = package_root() / "kb"
    if (in_package / "blocks.json").exists():
        return in_package

    # Editable / source checkout: package is at <KB>/tokymaker-mcp/src/tokymaker_mcp/
    # so KB root is three parents up.
    candidate = package_root().parent.parent.parent
    if (candidate / "blocks.json").exists():
        return candidate

    bundled = user_dir() / "kb"
    return bundled


def orientation_md_path() -> Path:
    return package_root() / "resources" / "orientation.md"
