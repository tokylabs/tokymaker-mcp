"""Config loader/writer for ``~/.tokymaker-mcp/config.toml``.

Phase 6a stays minimal — the full v2 §6.2 surface is staged but only the
keys we actually consume are wired up.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from . import paths

SCHEMA_VERSION = 1

DEFAULT_BLE = {
    "adapter": "default",
    "op_timeout_ms": 5000,
    "scan_timeout_s": 3.0,
    "reconnect_timeout_s": 5.0,
    "upload_chunk_size_bytes": 512,
    "upload_chunk_retry_count": 3,
    "upload_chunk_retry_backoff_ms": [100, 200, 400],
}
DEFAULT_DEMO = {
    "auto_enable_when_no_bluetooth": True,
    "sensor_frame_rate_hz": 5,
}
DEFAULT_HARDWARE = {
    "patch_max_bytes": 16384,
    "dangerous_ops_enabled": False,
}
# Phase 6b sections
DEFAULT_BACKEND_SECTION = {
    "url": "https://create.tokylabs.com",
    "sendcode_timeout_s": 30,
    "gethex_timeout_s": 10,
    "retry_attempts": 2,
    "retry_backoff_seconds": [1, 2],
    "circuit_breaker_threshold": 5,
    "circuit_breaker_trip_seconds": 30,
    "url_safety_limit_bytes": 7800,
}
DEFAULT_GENERATOR = {
    "node_path": "node",
    "node_timeout_ms": 5000,
    "blockly_path": "../../blockly",
}
DEFAULT_AUTHORING = {
    "agents_dir": "~/Tokymaker/agents",
}
DEFAULT_BRIDGE = {
    "url": "http://127.0.0.1:8765",
    "port": 8765,
    "client_timeout_default_s": 10,
    "client_timeout_upload_s": 30,
    "auth_token_file": "~/.tokymaker-mcp/bridge.token",
}

DEFAULTS = {
    "schema_version": SCHEMA_VERSION,
    "backend_url": "https://create.tokylabs.com",
    "node_path": "node",
    "log_level": "INFO",
    "demo_mode": False,
    "ble": DEFAULT_BLE,
    "memory": {"max_programs": 32},
    "demo": DEFAULT_DEMO,
    "hardware": DEFAULT_HARDWARE,
    "backend": DEFAULT_BACKEND_SECTION,
    "generator": DEFAULT_GENERATOR,
    "authoring": DEFAULT_AUTHORING,
    "bridge": DEFAULT_BRIDGE,
}

DEFAULT_TOML = """schema_version = 1
backend_url = "https://create.tokylabs.com"
node_path = "node"
log_level = "INFO"
demo_mode = false

[ble]
adapter = "default"
op_timeout_ms = 5000
scan_timeout_s = 3.0
reconnect_timeout_s = 5.0
upload_chunk_size_bytes = 512
upload_chunk_retry_count = 3
upload_chunk_retry_backoff_ms = [100, 200, 400]

[memory]
max_programs = 32

[demo]
auto_enable_when_no_bluetooth = true
sensor_frame_rate_hz = 5

[hardware]
patch_max_bytes = 16384
dangerous_ops_enabled = false

# Phase 6b — authoring layer

[backend]
url = "https://create.tokylabs.com"
sendcode_timeout_s = 30
gethex_timeout_s = 10
retry_attempts = 2
retry_backoff_seconds = [1, 2]
circuit_breaker_threshold = 5
circuit_breaker_trip_seconds = 30
url_safety_limit_bytes = 7800

[generator]
node_path = "node"
node_timeout_ms = 5000
blockly_path = "../../blockly"

[authoring]
agents_dir = "~/Tokymaker/agents"

# Phase 6f — BLE bridge sidecar

[bridge]
url = "http://127.0.0.1:8765"
port = 8765
client_timeout_default_s = 10
client_timeout_upload_s = 30
auth_token_file = "~/.tokymaker-mcp/bridge.token"
"""


def _merge(default: dict[str, Any], override: dict[str, Any] | None) -> dict[str, Any]:
    out = dict(default)
    if override:
        out.update(override)
    return out


@dataclass
class Config:
    schema_version: int = SCHEMA_VERSION
    backend_url: str = "https://create.tokylabs.com"
    node_path: str = "node"
    log_level: str = "INFO"
    demo_mode: bool = False
    ble: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_BLE))
    memory: dict[str, Any] = field(default_factory=lambda: {"max_programs": 32})
    demo: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_DEMO))
    hardware: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_HARDWARE))
    # Phase 6b — authoring layer config sections.
    backend_section: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_BACKEND_SECTION))
    generator: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_GENERATOR))
    authoring: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_AUTHORING))
    bridge: dict[str, Any] = field(default_factory=lambda: dict(DEFAULT_BRIDGE))

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "Config":
        return cls(
            schema_version=int(d.get("schema_version", SCHEMA_VERSION)),
            backend_url=str(d.get("backend_url", cls.backend_url)),
            node_path=str(d.get("node_path", cls.node_path)),
            log_level=str(d.get("log_level", cls.log_level)),
            demo_mode=bool(d.get("demo_mode", False)),
            ble=_merge(DEFAULT_BLE, d.get("ble") or {}),
            memory=_merge({"max_programs": 32}, d.get("memory") or {}),
            demo=_merge(DEFAULT_DEMO, d.get("demo") or {}),
            hardware=_merge(DEFAULT_HARDWARE, d.get("hardware") or {}),
            backend_section=_merge(DEFAULT_BACKEND_SECTION, d.get("backend") or {}),
            generator=_merge(DEFAULT_GENERATOR, d.get("generator") or {}),
            authoring=_merge(DEFAULT_AUTHORING, d.get("authoring") or {}),
            bridge=_merge(DEFAULT_BRIDGE, d.get("bridge") or {}),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "backend_url": self.backend_url,
            "node_path": self.node_path,
            "log_level": self.log_level,
            "demo_mode": self.demo_mode,
            "ble": self.ble,
            "memory": self.memory,
            "demo": self.demo,
            "hardware": self.hardware,
            "backend": self.backend_section,
            "generator": self.generator,
            "authoring": self.authoring,
            "bridge": self.bridge,
        }


def ensure_config() -> Path:
    """Write the default config.toml if it doesn't exist; return the path."""
    p = paths.config_path()
    if not p.exists():
        p.write_text(DEFAULT_TOML, encoding="utf-8")
    return p


def load_config() -> Config:
    """Read config.toml, falling back to defaults on any error."""
    p = ensure_config()
    try:
        with p.open("rb") as f:
            data = tomllib.load(f)
        return Config.from_dict(data)
    except Exception:
        return Config()


def reset_config() -> Path:
    p = paths.config_path()
    p.write_text(DEFAULT_TOML, encoding="utf-8")
    return p
