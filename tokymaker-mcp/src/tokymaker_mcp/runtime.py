"""Per-process runtime singletons (Phase 6c).

We keep one *active* BLE client (real or virtual) and one flag for the
"no-BLE" mode. The hardware tools consult this module rather than holding
state themselves.
"""

from __future__ import annotations

from typing import Optional

# Forward-typed; we don't import to avoid pulling bleak at module load.
_active_client: object | None = None
_demo_mode: bool = False
_no_ble: bool = False
_bridge_required: bool = False  # Phase 6f: when True, hardware tools route to bridge


def set_active_client(client: object | None) -> None:
    global _active_client
    _active_client = client


def get_active_client() -> Optional[object]:
    return _active_client


def set_demo_mode(on: bool) -> None:
    global _demo_mode
    _demo_mode = bool(on)


def is_demo_mode() -> bool:
    return _demo_mode


def set_no_ble(on: bool) -> None:
    global _no_ble
    _no_ble = bool(on)


def is_no_ble() -> bool:
    return _no_ble


def set_bridge_required(on: bool) -> None:
    global _bridge_required
    _bridge_required = bool(on)


def is_bridge_required() -> bool:
    return _bridge_required


def reset_for_tests() -> None:
    global _active_client, _demo_mode, _no_ble, _bridge_required
    _active_client = None
    _demo_mode = False
    _no_ble = False
    _bridge_required = False
