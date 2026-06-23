"""Tier 4 — lifecycle tools (mcp-tool-spec-v2 §3.4).

Four tools: flash_firmware, reset_board, clear_upload_lock, doctor.

Phase 6c scope:
  * flash_firmware: gated behind ``hardware.dangerous_ops_enabled`` config.
    v1 returns ``dangerous_op_disabled`` when off, ``not_implemented`` when on
    (no esptool wrapper yet — out of scope for this phase).
  * reset_board: soft reset via emergency_stop + reconnect.
  * clear_upload_lock: gated; documented in firmware-api §10 #2 (resets
    EEPROM addr 4). v1 stubs the actual reset because it needs ``0xF1``-style
    custom payloads that aren't part of the public protocol yet.
  * doctor: STUB. Phase 6d ships the full health check. Returns the surface
    so the LLM can see what's coming.
"""

from __future__ import annotations

import logging
from typing import Any

from .. import config as config_mod
from .. import runtime
from .. import state as state_mod
from ..state import check_state
from . import hardware as hw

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


# ---------------------------------------------------------------------------
# flash_firmware
# ---------------------------------------------------------------------------


async def flash_firmware(firmware_path: str | None = None) -> dict[str, Any]:
    gate = check_state("flash_firmware", requires_doctor=True)
    if gate is not None:
        return gate
    cfg = config_mod.load_config()
    if not cfg.hardware.get("dangerous_ops_enabled", False):
        return _err(
            "dangerous_op_disabled",
            "flash_firmware is disabled by default. To enable, set "
            "`hardware.dangerous_ops_enabled = true` in ~/.tokymaker-mcp/config.toml "
            "AND understand that a failed flash can brick your board. USB cable required.",
        )
    return _err(
        "not_implemented",
        "flash_firmware is enabled in config but the esptool wrapper is not "
        "shipped in this build. Use the Tokymaker WebApp's flash flow for now, "
        "or run `esptool.py --chip esp32 --port <PORT> write_flash …` manually.",
        firmware_path=firmware_path,
    )


# ---------------------------------------------------------------------------
# reset_board
# ---------------------------------------------------------------------------


async def reset_board() -> dict[str, Any]:
    gate = check_state("reset_board")
    if gate is not None:
        return gate
    # Soft reset: emergency_stop + brief disconnect/reconnect cycle.
    r1 = await hw.emergency_stop()
    if not r1.get("ok"):
        return r1
    c = runtime.get_active_client()
    if c is None or not getattr(c, "is_connected", False):
        return _ok({"reset": True, "reconnect": "skipped (no connection)"})
    address = getattr(c, "address", None)
    try:
        await c.disconnect()
    except Exception:
        pass
    try:
        await c.connect(address)
    except Exception as exc:
        return _err("reset_reconnect_failed", f"{exc!r}")
    return _ok({"reset": True, "reconnect": "ok"})


# ---------------------------------------------------------------------------
# clear_upload_lock
# ---------------------------------------------------------------------------


async def clear_upload_lock(confirm: bool = False) -> dict[str, Any]:
    """Reset the EEPROM ``disable_upload`` flag (firmware-api §10 #2).

    Requires explicit ``confirm=True`` because it's both rare and irreversible
    in the sense that it overrides a deliberate firmware-level kill switch.
    """
    gate = check_state("clear_upload_lock", requires_doctor=True)
    if gate is not None:
        return gate
    cfg = config_mod.load_config()
    if not cfg.hardware.get("dangerous_ops_enabled", False):
        return _err(
            "dangerous_op_disabled",
            "clear_upload_lock is gated. Set `hardware.dangerous_ops_enabled = true` "
            "and re-run with `confirm=True`.",
        )
    if not confirm:
        return _err(
            "confirmation_required",
            "Pass confirm=True to clear EEPROM addr 4 (the disable_upload flag). "
            "Per firmware-api §10 #2 this re-enables BLE program uploads after "
            "a deliberate lock.",
        )
    return _err(
        "not_implemented",
        "clear_upload_lock is enabled but the EEPROM-write opcode is not yet "
        "wired in this build. Track Phase 6d.",
    )


# ---------------------------------------------------------------------------
# doctor (stub — Phase 6d ships the real one)
# ---------------------------------------------------------------------------


async def doctor(verbose: bool = False) -> dict[str, Any]:
    """Phase 6c stub: surface the contract; status is ``not_implemented``.

    Marks doctor_last_status='ok' for demo mode so subsequent tools don't
    keep returning ``please_run_doctor``.
    """
    checks = [
        {"name": "python_version", "status": "not_implemented"},
        {"name": "config_writable", "status": "not_implemented"},
        {"name": "kb_present", "status": "not_implemented"},
        {"name": "node_present", "status": "not_implemented"},
        {"name": "bluetooth_present", "status": "not_implemented"},
        {"name": "bluetooth_permission", "status": "not_implemented"},
        {"name": "backend_reachable", "status": "not_implemented"},
        {"name": "demo_mode_active", "status": "ok" if runtime.is_demo_mode() else "not_applicable"},
    ]
    # Don't block hardware tools in tests/demo: mark ok if demo, else degraded.
    overall = "ok" if runtime.is_demo_mode() else "degraded"
    state_mod.mark_doctor_result(overall)
    return _ok({"checks": checks, "overall": overall, "verbose": verbose})


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register_lifecycle_tools(mcp) -> None:
    @mcp.tool(description=(
        "Flash the ESP32 firmware over USB (esptool). DANGEROUS: a failed "
        "flash can brick the board. Disabled by default — set "
        "`hardware.dangerous_ops_enabled = true` in config to allow."
    ))
    async def flash_firmware_tool(firmware_path: str | None = None) -> dict[str, Any]:
        return await flash_firmware(firmware_path)

    @mcp.tool(description=(
        "Soft-reset the connected board: emergency_stop, disconnect, and one "
        "reconnect attempt. Use when the board feels stuck."
    ))
    async def reset_board_tool() -> dict[str, Any]:
        return await reset_board()

    @mcp.tool(description=(
        "Reset the EEPROM disable_upload flag (firmware-api §10 #2). Gated: "
        "requires `hardware.dangerous_ops_enabled = true` AND `confirm=True`."
    ))
    async def clear_upload_lock_tool(confirm: bool = False) -> dict[str, Any]:
        return await clear_upload_lock(confirm)

    @mcp.tool(description=(
        "Run the MCP health check (Python, Node, KB, Bluetooth, permissions, "
        "backend). Phase 6c ships a SURFACE STUB; the full doctor lands in "
        "Phase 6d."
    ))
    async def doctor_tool(verbose: bool = False) -> dict[str, Any]:
        return await doctor(verbose)
