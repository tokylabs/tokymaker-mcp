"""Tier 5 — onboarding helpers (mcp-tool-spec-v2 §3.5).

Phase 6c ships ``name_board(address, name)`` per onboarding-spec §7.
Phase 6k adds ``install_tokymaker_first_run`` and
``uninstall_tokymaker_first_run`` — the macOS one-click setup that
copies the signed .app to /Applications/, wires a LaunchAgent for the
BLE bridge sidecar, and triggers the Bluetooth permission dialog so
the user never has to open Terminal.
"""

from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import time
from pathlib import Path
from typing import Any

from .. import boards as boards_store
from .. import paths, runtime
from ..state import check_state, load_state, save_state

log = logging.getLogger(__name__)


def _err(code: str, message: str, **ctx: Any) -> dict[str, Any]:
    return {
        "ok": False,
        "code": code,
        "severity": "error",
        "recover": "llm_action",
        "message": message,
        "context": ctx,
        "simulated": runtime.is_demo_mode(),
    }


def _ok(payload: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, **payload, "simulated": runtime.is_demo_mode()}


_NAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_\-]{0,31}$")


def name_board(address: str, name: str) -> dict[str, Any]:
    gate = check_state("name_board")
    if gate is not None:
        return gate
    if not address or not isinstance(address, str):
        return _err("invalid_filter", "address is required", param="address")
    if not name or not _NAME_RE.match(name):
        return _err(
            "invalid_filter",
            "name must match [a-zA-Z0-9][a-zA-Z0-9_-]{0,31} (1..32 chars, "
            "alphanumeric + underscore + dash, start alphanumeric).",
            param="name",
        )
    rec = boards_store.set_friendly_name(address, name)
    return _ok({"board": rec})


# ---------------------------------------------------------------------------
# Phase 6k — install_tokymaker_first_run / uninstall_tokymaker_first_run
# ---------------------------------------------------------------------------

LAUNCHAGENT_LABEL = "com.tokylabs.tokymaker-bridge"
BRIDGE_PORT = 8765
BRIDGE_HEALTHZ_URL = f"http://127.0.0.1:{BRIDGE_PORT}/healthz"
BRIDGE_HEALTH_TIMEOUT_S = 10.0


def _candidate_app_paths() -> list[Path]:
    """Locations to search for the built .app, in priority order."""
    home = Path.home()
    # Dev build lives at <pkg>/dist/tokymaker-mcp.app — where the package
    # source is.
    pkg_root = paths.package_root()
    # walk up to package root containing dist/
    dev = None
    for parent in [pkg_root] + list(pkg_root.parents):
        cand = parent / "dist" / "tokymaker-mcp.app"
        if cand.exists():
            dev = cand
            break
    out: list[Path] = []
    if dev is not None:
        out.append(dev)
    out.append(Path("/Applications/Tokymaker MCP.app"))
    out.append(home / "Applications" / "Tokymaker MCP.app")
    # The user can override with TOKYMAKER_APP_BUNDLE for tests.
    override = os.environ.get("TOKYMAKER_APP_BUNDLE")
    if override:
        out.insert(0, Path(override).expanduser())
    return out


def _find_app_bundle() -> Path | None:
    for p in _candidate_app_paths():
        if p.exists() and (p / "Contents" / "Info.plist").exists():
            return p
    return None


def _install_target() -> tuple[Path, str]:
    """Where we want the installed .app to live.

    Returns (path, scope) — scope is "system" for /Applications or
    "user" for ~/Applications. We prefer /Applications/ but fall back to
    ~/Applications/ if /Applications/ isn't writable (rare; happens with
    locked-down corp Macs).
    """
    system = Path("/Applications/Tokymaker MCP.app")
    if os.access("/Applications", os.W_OK):
        return system, "system"
    user = Path.home() / "Applications" / "Tokymaker MCP.app"
    user.parent.mkdir(parents=True, exist_ok=True)
    return user, "user"


def _launchagent_path() -> Path:
    p = Path.home() / "Library" / "LaunchAgents" / f"{LAUNCHAGENT_LABEL}.plist"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _log_path() -> Path:
    p = Path.home() / "Library" / "Logs" / "tokymaker-bridge.log"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def _launchagent_xml(app_bundle: Path, log_file: Path) -> str:
    """Render the LaunchAgent plist for the bridge sidecar."""
    exe = app_bundle / "Contents" / "MacOS" / "tokymaker-mcp"
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" '
        '"http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n'
        "<dict>\n"
        f"  <key>Label</key><string>{LAUNCHAGENT_LABEL}</string>\n"
        "  <key>ProgramArguments</key><array>\n"
        f"    <string>{exe}</string>\n"
        "    <string>bridge</string>\n"
        "  </array>\n"
        "  <key>RunAtLoad</key><true/>\n"
        "  <key>KeepAlive</key><true/>\n"
        f"  <key>StandardOutPath</key><string>{log_file}</string>\n"
        f"  <key>StandardErrorPath</key><string>{log_file}</string>\n"
        "</dict>\n"
        "</plist>\n"
    )


def _run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess:
    """subprocess.run wrapper with shell=False and merged stderr."""
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        check=False,
        **kwargs,
    )


def _uid() -> int:
    return os.getuid()


def _launchctl_bootout(label: str) -> None:
    """Unload a LaunchAgent. Ignore errors (idempotent)."""
    _run(["launchctl", "bootout", f"gui/{_uid()}/{label}"])


def _launchctl_bootstrap(plist_path: Path) -> subprocess.CompletedProcess:
    return _run(["launchctl", "bootstrap", f"gui/{_uid()}", str(plist_path)])


def _bridge_healthy(timeout_s: float = BRIDGE_HEALTH_TIMEOUT_S) -> bool:
    """Poll the bridge healthz endpoint; return True if it comes up in time."""
    import urllib.request

    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(BRIDGE_HEALTHZ_URL, timeout=0.5) as r:
                if 200 <= r.status < 300:
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def _strip_quarantine(path: Path) -> None:
    """Best-effort xattr removal; ignore if attribute missing."""
    _run(["xattr", "-dr", "com.apple.quarantine", str(path)])


def _set_first_run_completed(value: bool) -> None:
    s = load_state()
    s["first_run_completed"] = bool(value)
    save_state(s)


def install_tokymaker_first_run(force_reinstall: bool = False) -> dict[str, Any]:
    """First-time macOS setup (Phase 6k).

    Idempotent. Locates the signed .app, copies it to /Applications/
    (or ~/Applications/), writes a LaunchAgent so the BLE bridge
    auto-starts on login, loads it, and polls the bridge's healthz
    endpoint. On the very first launch macOS shows the Bluetooth
    permission dialog — if the bridge hasn't come up after 10s we
    assume the dialog is awaiting a click and return stage=
    "awaiting_permission".
    """
    bundle = _find_app_bundle()
    if bundle is None:
        return _err(
            "app_not_built",
            "Could not find the signed Tokymaker MCP .app bundle. "
            "Run `make app` in the tokymaker-mcp package directory first, "
            "then call install_tokymaker_first_run again.",
            searched=[str(p) for p in _candidate_app_paths()],
        )

    target, scope = _install_target()

    # Copy to /Applications/ (or ~/Applications/) if not already there.
    needs_copy = force_reinstall or (bundle.resolve() != target.resolve())
    if needs_copy:
        try:
            if target.exists():
                shutil.rmtree(target)
            shutil.copytree(bundle, target, symlinks=True)
            _strip_quarantine(target)
        except PermissionError:
            # Try user-scope fallback.
            user_target = Path.home() / "Applications" / "Tokymaker MCP.app"
            user_target.parent.mkdir(parents=True, exist_ok=True)
            try:
                if user_target.exists():
                    shutil.rmtree(user_target)
                shutil.copytree(bundle, user_target, symlinks=True)
                _strip_quarantine(user_target)
                target, scope = user_target, "user"
            except Exception as e2:
                return _err(
                    "install_copy_failed",
                    f"Could not copy .app to /Applications/ or "
                    f"~/Applications/: {e2}",
                    source=str(bundle),
                    target=str(target),
                )
        except Exception as e:
            return _err(
                "install_copy_failed",
                f"Could not copy .app bundle: {e}",
                source=str(bundle),
                target=str(target),
            )

    # Write LaunchAgent.
    plist_path = _launchagent_path()
    log_file = _log_path()
    plist_path.write_text(_launchagent_xml(target, log_file), encoding="utf-8")

    # Reload — bootout first if reinstalling, then bootstrap.
    if force_reinstall:
        _launchctl_bootout(LAUNCHAGENT_LABEL)
    res = _launchctl_bootstrap(plist_path)
    if res.returncode != 0 and "already" not in (res.stderr or "").lower():
        # Try bootout + bootstrap once.
        _launchctl_bootout(LAUNCHAGENT_LABEL)
        res2 = _launchctl_bootstrap(plist_path)
        if res2.returncode != 0:
            return _err(
                "launchctl_failed",
                f"launchctl bootstrap returned {res2.returncode}: "
                f"{(res2.stderr or res2.stdout or '').strip()}",
                plist=str(plist_path),
            )

    # Poll bridge.
    healthy = _bridge_healthy()
    if healthy:
        _set_first_run_completed(True)
        return _ok({
            "stage": "ready",
            "message": "Setup complete. Real hardware is ready.",
            "bundle_path": str(target),
            "launchagent_path": str(plist_path),
            "log_path": str(log_file),
            "scope": scope,
        })

    return _ok({
        "stage": "awaiting_permission",
        "message": (
            "Tokymaker MCP installed. Please click Allow on the macOS "
            "Bluetooth dialog."
        ),
        "next_step": (
            "User must click Allow on the 'Tokymaker MCP wants to use "
            "Bluetooth' dialog. Then call install_tokymaker_first_run "
            "again (or list_boards) to verify the bridge came up."
        ),
        "bundle_path": str(target),
        "launchagent_path": str(plist_path),
        "log_path": str(log_file),
        "scope": scope,
    })


def uninstall_tokymaker_first_run() -> dict[str, Any]:
    """Reverse install_tokymaker_first_run.

    Idempotent — calling it when nothing is installed still succeeds.
    """
    # 1. Unload LaunchAgent.
    _launchctl_bootout(LAUNCHAGENT_LABEL)

    removed: list[str] = []

    # 2. Remove the plist.
    plist_path = _launchagent_path()
    if plist_path.exists():
        try:
            plist_path.unlink()
            removed.append(str(plist_path))
        except Exception as e:
            log.warning("could not remove %s: %s", plist_path, e)

    # 3. Remove the installed .app from both locations.
    for cand in (
        Path("/Applications/Tokymaker MCP.app"),
        Path.home() / "Applications" / "Tokymaker MCP.app",
    ):
        if cand.exists():
            try:
                shutil.rmtree(cand)
                removed.append(str(cand))
            except PermissionError:
                log.warning("permission denied removing %s; skipping", cand)
            except Exception as e:
                log.warning("could not remove %s: %s", cand, e)

    # 4. Clear the first-run flag.
    _set_first_run_completed(False)

    return _ok({
        "message": "Uninstalled.",
        "removed": removed,
    })


def register_onboarding_tools(mcp) -> None:
    @mcp.tool(description=(
        "Give the board at `address` a friendly `name` so the user can refer "
        "to it later (e.g. 'connect to kitchen-toky'). Persists to "
        "~/.tokymaker-mcp/boards.json. Name must be 1..32 chars, alphanumeric "
        "+ underscore + dash."
    ))
    def name_board_tool(address: str, name: str) -> dict[str, Any]:
        return name_board(address, name)

    @mcp.tool(description=(
        "First-time macOS setup. Installs the signed Tokymaker MCP app to "
        "/Applications, sets it to auto-start on login, and triggers the "
        "macOS Bluetooth permission dialog. User clicks Allow once. After "
        "that, no Terminal ever needed. Idempotent — safe to call "
        "repeatedly. Returns stage='awaiting_permission' if waiting for "
        "user, stage='ready' if fully set up."
    ))
    def install_tokymaker_first_run_tool(force_reinstall: bool = False) -> dict[str, Any]:
        return install_tokymaker_first_run(force_reinstall=force_reinstall)

    @mcp.tool(description=(
        "Reverse install_tokymaker_first_run. Unloads the LaunchAgent and "
        "removes the installed .app. Safe to call even if not previously "
        "installed (idempotent)."
    ))
    def uninstall_tokymaker_first_run_tool() -> dict[str, Any]:
        return uninstall_tokymaker_first_run()
