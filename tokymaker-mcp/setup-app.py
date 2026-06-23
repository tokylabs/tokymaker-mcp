"""py2app build for tokymaker-mcp.app.

Produces a macOS .app bundle whose Info.plist declares
``NSBluetoothAlwaysUsageDescription`` so that the bundled Python (the
process actually calling CoreBluetooth via bleak) can claim TCC's
Bluetooth entitlement when the user clicks Allow on the consent prompt.

Build:
    source .venv/bin/activate
    python setup-app.py py2app

Then codesign ad-hoc (py2app's default sig may be stale after we copy
data files in):
    codesign --force --deep -s - dist/tokymaker-mcp.app

Verify:
    codesign --verify --deep --verbose dist/tokymaker-mcp.app
    plutil -p dist/tokymaker-mcp.app/Contents/Info.plist | grep -i bluetooth
    ./dist/tokymaker-mcp.app/Contents/MacOS/tokymaker-mcp version
"""

from __future__ import annotations

from pathlib import Path

from setuptools import setup


HERE = Path(__file__).parent.resolve()
# When invoked from app-build/ subdirectory (workaround for py2app +
# pyproject.toml install_requires conflict), the package root is HERE.parent.
PKG_ROOT = HERE.parent if HERE.name == "app-build" else HERE
KB = PKG_ROOT.parent  # Tokymaker Knowledge base/
BLOCKLY = KB / "blockly"


def _kb_file(name: str) -> str:
    p = KB / name
    if not p.exists():
        raise SystemExit(f"setup-app: missing KB file: {p}")
    return str(p)


# Knowledge-base markdown + JSON that the package consumes via paths.kb_root().
# Copied into Contents/Resources/kb/ on the built app.
KB_FILES = [
    "block-dictionary.md",
    "blocks.json",
    "hardware-map.md",
    "patterns.md",
    "mcp-tool-spec-v2.md",
    "agent-architecture.md",
    "validated-facts.md",
    "firmware-api.md",
    "backend-api.md",
    "pipeline.md",
    "MCP-OVERVIEW.md",
    "README.md",
]

# Blockly fork — the 5 files generate.mjs actually loads. Total ~1 MB.
# Keeps the bundle independent of the external 125 MB checkout.
BLOCKLY_FILES_ROOT = [
    "blockly_compressed.js",
    "blocks_compressed.js",
    "arduino_compressed.js",
]
BLOCKLY_FILES_MSG = ["msg/js/en.js"]
BLOCKLY_FILES_GEN = ["generators/arduino.js"]


def _blockly_file(rel: str) -> str:
    p = BLOCKLY / rel
    if not p.exists():
        raise SystemExit(f"setup-app: missing Blockly file: {p}")
    return str(p)


DATA_FILES = [
    ("kb", [_kb_file(n) for n in KB_FILES]),
    ("kb/projects", [_kb_file("projects/MANIFEST.json"), _kb_file("projects/INDEX.md")]),
    ("blockly", [_blockly_file(n) for n in BLOCKLY_FILES_ROOT]),
    ("blockly/msg/js", [_blockly_file(n) for n in BLOCKLY_FILES_MSG]),
    ("blockly/generators", [_blockly_file(n) for n in BLOCKLY_FILES_GEN]),
]


APP = [str(PKG_ROOT / "app_entry.py")]


OPTIONS = {
    "argv_emulation": False,
    "plist": {
        "CFBundleIdentifier": "com.tokylabs.tokymaker-mcp",
        # Note: py2app uses CFBundleName for the .app directory name as well.
        # We want "tokymaker-mcp.app" per the packaging spec, so use the short
        # slug here. CFBundleDisplayName carries the human-readable name that
        # macOS shows in the Bluetooth permission dialog and About panels.
        "CFBundleName": "tokymaker-mcp",
        "CFBundleDisplayName": "Tokymaker MCP",
        "CFBundleExecutable": "tokymaker-mcp",
        "CFBundleVersion": "0.1.0",
        "CFBundleShortVersionString": "0.1.0",
        # LSUIElement (not LSBackgroundOnly) is the right key for a CLI/agent:
        # it suppresses the Dock icon but still lets the process display TCC
        # consent prompts and other system dialogs. LSBackgroundOnly would
        # block the Bluetooth permission prompt from ever appearing.
        "LSUIElement": True,
        "NSHighResolutionCapable": True,
        "NSBluetoothAlwaysUsageDescription": (
            "Used by tokymaker-mcp to discover and control Tokymaker boards "
            "over Bluetooth."
        ),
        "NSBluetoothPeripheralUsageDescription": (
            "Used by tokymaker-mcp to discover and control Tokymaker boards "
            "over Bluetooth."
        ),
    },
    # Force py2app to walk these as packages so all submodules + data
    # files come along. mcp's transport layer uses dynamic imports that
    # modulegraph misses without an explicit listing.
    "packages": [
        "tokymaker_mcp",
        "bleak",
        "mcp",
        "httpx",
        "httpx_sse",
        "lxml",
        "pydantic",
        "pydantic_core",
        "rich",
        "platformdirs",
        "anyio",
        "certifi",
        "h11",
        "idna",
        # bridge sidecar runs FastAPI/uvicorn. uvicorn uses dynamic imports
        # for its event loops + protocols which modulegraph misses; pulling
        # in the whole package fixes ModuleNotFoundError: uvicorn.loops.
        "uvicorn",
        "fastapi",
        "starlette",
        "click",  # uvicorn CLI deps; we don't call it but importlib walks it
        "sniffio",
    ],
    "includes": [
        "asyncio",
        # pyobjc subframeworks bleak depends on; py2app sometimes drops them
        "objc",
        "CoreBluetooth",
        "Foundation",
        "libdispatch",
    ],
    "frameworks": [],
    "excludes": [
        # GUI / scientific
        "tkinter", "matplotlib", "numpy", "PIL", "scipy",
        # Build tooling — not needed at runtime
        "pytest", "py2app",
        "setuptools", "pip", "wheel", "_distutils_hack", "pkg_resources",
        "modulegraph", "macholib", "altgraph", "distutils",
        # Stdlib heavyweights we never call
        "test", "unittest", "pydoc_data", "pydoc", "idlelib",
        "lib2to3", "ensurepip", "venv", "turtle", "turtledemo",
        "sqlite3", "xmlrpc", "xml.dom",
        # bleak doesn't need any pyobjc framework other than the three we
        # explicitly include (CoreBluetooth + Foundation + libdispatch).
        # Keep everything else out.
        "AppKit", "AddressBook", "AVFoundation", "AVKit", "Cocoa",
        "Contacts", "CoreData", "CoreLocation", "CoreText", "CoreWLAN",
        "EventKit", "GameController", "GameKit", "HealthKit", "IOBluetooth",
        "MapKit", "MediaPlayer", "Metal", "MetricKit", "ModelIO",
        "NaturalLanguage", "Network", "PhotoKit", "Quartz", "SceneKit",
        "Security", "Social", "SpriteKit", "StoreKit", "SystemConfiguration",
        "UserNotifications", "Vision", "WebKit",
        # bleak's only crypto path is the OS — pip's `cryptography` pulls
        # 23 MB of libssl artefacts we never invoke.
        "cryptography", "cffi", "_cffi_backend",
        # `rich` uses pygments only for code highlighting in tracebacks —
        # the bundle's CLI surface is JSON-RPC / MCP, never colorized source.
        "pygments",
    ],
    "optimize": 0,
    "site_packages": True,
    # py2app's strip mangles pyobjc dylibs — leave them intact.
    "strip": False,
}


if __name__ == "__main__":
    # py2app rejects the `install_requires` field that setuptools auto-populates
    # from pyproject.toml's [project.dependencies]. We don't want runtime resolution
    # here — we want py2app to freeze whatever is in the active venv — so blank it.
    import setuptools.dist as _sd

    _orig_finalize = _sd.Distribution.finalize_options

    def _patched_finalize(self):
        _orig_finalize(self)
        self.install_requires = []

    _sd.Distribution.finalize_options = _patched_finalize

    setup(
        name="tokymaker-mcp",
        app=APP,
        data_files=DATA_FILES,
        options={"py2app": OPTIONS},
        setup_requires=["py2app"],
    )
