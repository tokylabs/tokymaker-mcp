"""Smoke tests for the py2app-built .app bundle.

These run only when ``TOKYMAKER_TEST_APP_BUNDLE=1`` is set in the
environment — the bundle is a separate build artifact, not a pytest
target. Run them after ``make app`` to verify the bundle is intact.

The BLE self-test (``--self-test-ble``) is skipped automatically when
launched as a child of an app that hasn't been granted Bluetooth on
this Mac, because macOS TCC attributes the access request to the
**responsible** parent process (per macOS 14+ behaviour). Run the
self-test from a regular terminal session for the consent prompt.
"""

from __future__ import annotations

import os
import plistlib
import subprocess
from pathlib import Path

import pytest


pytestmark = pytest.mark.skipif(
    os.environ.get("TOKYMAKER_TEST_APP_BUNDLE") != "1",
    reason="App-bundle smoke tests opt-in via TOKYMAKER_TEST_APP_BUNDLE=1.",
)


PKG_ROOT = Path(__file__).resolve().parent.parent
BUNDLE = PKG_ROOT / "dist" / "tokymaker-mcp.app"
LAUNCHER = BUNDLE / "Contents" / "MacOS" / "tokymaker-mcp"
INFO_PLIST = BUNDLE / "Contents" / "Info.plist"


def test_bundle_exists() -> None:
    assert BUNDLE.is_dir(), f"Expected app bundle at {BUNDLE} (run `make app`)."
    assert LAUNCHER.is_file(), "Bundle launcher binary missing."
    assert os.access(LAUNCHER, os.X_OK), "Launcher is not executable."


def test_info_plist_has_bluetooth_keys() -> None:
    info = plistlib.loads(INFO_PLIST.read_bytes())
    assert info["CFBundleIdentifier"] == "com.tokylabs.tokymaker-mcp"
    assert info["CFBundleName"] == "tokymaker-mcp"
    assert info["CFBundleShortVersionString"] == "0.1.0"
    assert "NSBluetoothAlwaysUsageDescription" in info, (
        "Without this key, macOS TCC kills the process before bleak ever sees CoreBluetooth."
    )
    assert info["NSBluetoothAlwaysUsageDescription"]
    # LSUIElement (not LSBackgroundOnly) is required so TCC consent dialogs can appear.
    assert info.get("LSUIElement") is True
    assert info.get("LSBackgroundOnly") is not True


def test_codesign_valid() -> None:
    res = subprocess.run(
        ["codesign", "--verify", "--deep", str(BUNDLE)],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert res.returncode == 0, f"codesign verify failed:\n{res.stderr}"


def test_launcher_version() -> None:
    res = subprocess.run(
        [str(LAUNCHER), "version"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert res.returncode == 0, f"launcher exited {res.returncode}:\n{res.stderr}"
    assert "0.1.0" in res.stdout


@pytest.mark.skipif(
    os.environ.get("TOKYMAKER_TEST_APP_BLE") != "1",
    reason="BLE self-test opt-in via TOKYMAKER_TEST_APP_BLE=1; requires a "
           "Mac with a Bluetooth adapter, must NOT run from inside a process "
           "responsibility-chained to an app that lacks NSBluetoothAlwaysUsageDescription.",
)
def test_self_test_ble() -> None:
    res = subprocess.run(
        [str(LAUNCHER), "serve", "--self-test-ble"],
        capture_output=True,
        text=True,
        timeout=15,
    )
    # Exit 0 means BLE scan succeeded. Exit 134/SIGABRT means TCC denied
    # (responsibility-chain issue — see module docstring).
    assert res.returncode == 0, (
        f"BLE self-test exited {res.returncode}; stdout={res.stdout!r} stderr={res.stderr!r}"
    )
    assert "BLE OK" in res.stdout
