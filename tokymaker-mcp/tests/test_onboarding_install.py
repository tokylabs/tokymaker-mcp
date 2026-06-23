"""Phase 6k tests — install_tokymaker_first_run / uninstall_tokymaker_first_run.

Heavy mocking: we never actually call launchctl, codesign, or touch
/Applications/. We DO write to a tmp path that stands in for the user
home (TOKYMAKER_MCP_USER_DIR is already pointed at a tmp path by
conftest, and we monkeypatch Path.home() to a per-test tmpdir).
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from tokymaker_mcp import state
from tokymaker_mcp.tools import onboarding_helpers as onb


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def _make_fake_app(root: Path) -> Path:
    """Create a minimal directory tree that looks like a .app bundle."""
    app = root / "Tokymaker MCP.app"
    (app / "Contents" / "MacOS").mkdir(parents=True)
    (app / "Contents" / "Info.plist").write_text("<plist/>")
    (app / "Contents" / "MacOS" / "tokymaker-mcp").write_text("#!/bin/sh\nexit 0\n")
    return app


@pytest.fixture
def fake_home(tmp_path, monkeypatch):
    """Redirect Path.home() to a tmpdir for the duration of the test."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: home))
    return home


@pytest.fixture
def stub_app(tmp_path, monkeypatch):
    """Provide a fake .app bundle and point _find_app_bundle at it."""
    app = _make_fake_app(tmp_path)
    monkeypatch.setenv("TOKYMAKER_APP_BUNDLE", str(app))
    return app


@pytest.fixture
def patch_subprocess():
    """Replace subprocess.run inside onboarding_helpers with a recorder."""
    calls: list[list[str]] = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    with patch.object(onb, "_run", side_effect=fake_run):
        yield calls


@pytest.fixture
def force_user_install(monkeypatch, fake_home):
    """Force fallback to ~/Applications/ so we don't touch /Applications/."""
    # _install_target() checks os.access("/Applications", os.W_OK). Pretend
    # not writable so we always pick ~/Applications/.
    real_access = os.access

    def fake_access(p, mode):
        if str(p) == "/Applications":
            return False
        return real_access(p, mode)

    monkeypatch.setattr(os, "access", fake_access)


# ---------------------------------------------------------------------------
# install_tokymaker_first_run
# ---------------------------------------------------------------------------


def test_install_returns_app_not_built_when_no_bundle(monkeypatch, fake_home):
    monkeypatch.delenv("TOKYMAKER_APP_BUNDLE", raising=False)
    # Stub _find_app_bundle to None by ensuring no candidate paths exist.
    monkeypatch.setattr(onb, "_find_app_bundle", lambda: None)

    result = onb.install_tokymaker_first_run()
    assert result["ok"] is False
    assert result["code"] == "app_not_built"
    assert "make app" in result["message"]


def test_install_writes_launchagent_plist(
    stub_app, fake_home, force_user_install, patch_subprocess
):
    # Bridge never comes up (no real server); we'll get awaiting_permission.
    with patch.object(onb, "_bridge_healthy", return_value=True):
        result = onb.install_tokymaker_first_run()
    assert result["ok"] is True
    plist_path = fake_home / "Library" / "LaunchAgents" / "com.tokylabs.tokymaker-bridge.plist"
    assert plist_path.exists()
    content = plist_path.read_text()
    assert "com.tokylabs.tokymaker-bridge" in content
    assert "<key>RunAtLoad</key><true/>" in content
    assert "<key>KeepAlive</key><true/>" in content
    assert "bridge" in content  # subcommand
    assert "/Tokymaker MCP.app/Contents/MacOS/tokymaker-mcp" in content


def test_install_stage_ready_when_bridge_healthy(
    stub_app, fake_home, force_user_install, patch_subprocess
):
    with patch.object(onb, "_bridge_healthy", return_value=True):
        result = onb.install_tokymaker_first_run()
    assert result["ok"] is True
    assert result["stage"] == "ready"
    assert "bundle_path" in result
    assert "launchagent_path" in result
    # state flag persisted
    s = state.load_state()
    assert s.get("first_run_completed") is True


def test_install_stage_awaiting_permission_when_bridge_times_out(
    stub_app, fake_home, force_user_install, patch_subprocess
):
    with patch.object(onb, "_bridge_healthy", return_value=False):
        result = onb.install_tokymaker_first_run()
    assert result["ok"] is True
    assert result["stage"] == "awaiting_permission"
    assert "Bluetooth" in result["message"]
    assert "next_step" in result
    # First-run flag NOT set yet (still waiting on Allow).
    s = state.load_state()
    assert s.get("first_run_completed") is not True


def test_install_launchctl_invoked(
    stub_app, fake_home, force_user_install, patch_subprocess
):
    with patch.object(onb, "_bridge_healthy", return_value=True):
        onb.install_tokymaker_first_run()
    # launchctl bootstrap should be in the recorded calls.
    bootstrap_calls = [c for c in patch_subprocess if c[:2] == ["launchctl", "bootstrap"]]
    assert bootstrap_calls, f"expected launchctl bootstrap, got {patch_subprocess}"


# ---------------------------------------------------------------------------
# uninstall_tokymaker_first_run
# ---------------------------------------------------------------------------


def test_uninstall_idempotent_when_nothing_installed(fake_home, patch_subprocess):
    # Nothing has been installed; should still succeed.
    result = onb.uninstall_tokymaker_first_run()
    assert result["ok"] is True
    assert result["message"] == "Uninstalled."
    # Flag set to False.
    s = state.load_state()
    assert s.get("first_run_completed") is False


def test_uninstall_removes_launchagent_and_user_app(
    stub_app, fake_home, force_user_install, patch_subprocess
):
    # First install (with bridge healthy) so there's something to remove.
    with patch.object(onb, "_bridge_healthy", return_value=True):
        onb.install_tokymaker_first_run()

    plist_path = fake_home / "Library" / "LaunchAgents" / "com.tokylabs.tokymaker-bridge.plist"
    user_app = fake_home / "Applications" / "Tokymaker MCP.app"
    assert plist_path.exists()
    assert user_app.exists()

    result = onb.uninstall_tokymaker_first_run()
    assert result["ok"] is True
    assert not plist_path.exists()
    assert not user_app.exists()
    s = state.load_state()
    assert s.get("first_run_completed") is False


# ---------------------------------------------------------------------------
# tool registration
# ---------------------------------------------------------------------------


def test_register_onboarding_tools_includes_both_install_tools():
    """Both new tools should appear when register_onboarding_tools is called."""
    registered: list[str] = []

    class FakeMCP:
        def tool(self, **_kw):
            def deco(fn):
                registered.append(fn.__name__)
                return fn
            return deco

    onb.register_onboarding_tools(FakeMCP())
    assert "install_tokymaker_first_run_tool" in registered
    assert "uninstall_tokymaker_first_run_tool" in registered
    assert "name_board_tool" in registered  # pre-existing
