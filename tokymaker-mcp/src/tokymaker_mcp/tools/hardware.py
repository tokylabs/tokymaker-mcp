"""Tier 3 — hardware tools (mcp-tool-spec-v2 §3.3).

Twelve tools that drive the active BLE client (real or virtual):

  list_boards, connect_board, disconnect_board, get_state,
  upload_program, stop_program, tail_console, read_logs,
  slider_write, sensor_subscribe, inject_button, emergency_stop

Every tool returns a dict shaped like Tier 1's helpers: ``{ok: True, ...,
simulated: bool}`` on success or ``{ok: False, code, message, ...}`` on
failure. The ``simulated`` field is True iff the active client is a
``VirtualBoard``.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import time
from datetime import datetime, timezone
from typing import Any, Optional

from mcp.server.fastmcp import Context

from .. import boards as boards_store
from .. import runtime
from .. import state as state_mod
from ..ble.client import BleClient, BleNotAvailable, BlePermissionDenied
from ..ble.frames import PATCH_MAX_LEN
from ..ble.lock import CancelledByEmergencyStop, CancelledByWatchdog
from ..ble.upload import (
    PatchTooLargeError,
    UploadFailedError,
    stop_program as upload_stop_program,
    upload_patch,
)
from ..ble.livectl import inject_button as livectl_inject_button
from ..ble.livectl import sensor_subscribe as livectl_sensor_subscribe
from ..ble.livectl import slider_write as livectl_slider_write
from ..ble.virtual import VirtualBoard
from ..bridge_client import BridgeClient, BridgeError
from ..bridge_client import get_default_client as _get_bridge_client
from ..state import check_state

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Result helpers
# ---------------------------------------------------------------------------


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


def _bridge_err(exc: BridgeError) -> dict[str, Any]:
    """Translate a bridge-client exception to a structured MCP error."""
    out = _err(getattr(exc, "code", "bridge_error"), str(exc))
    hint = getattr(exc, "fix_hint", None)
    if hint:
        out["fix_hint"] = hint
    return out


def _use_bridge() -> bool:
    """True when hardware tools should route through the bridge sidecar.

    - If an in-process client is already wired (VirtualBoard in --demo, or
      BleClient injected by tests), we use it directly. This preserves
      Phase 6c's behavior, all existing tests, and the in-process demo
      mode.
    - If the bridge token file is present, we route through the bridge
      (the user started ``tokymaker-bridge`` in their Terminal).
    - Otherwise fall back to the in-process path so the legacy 6c flow
      (and tests that never wired an active client) still functions.
    """
    if runtime.get_active_client() is not None:
        return False
    if runtime.is_no_ble():
        return False
    # Production MCP serve: route to bridge unconditionally so the
    # `bridge_unavailable` error surfaces when the user hasn't started it.
    if runtime.is_bridge_required():
        return True
    # Otherwise (legacy / tests): only route if a token file exists.
    try:
        from ..bridge_client.client import token_path as _tp

        return _tp().exists()
    except Exception:
        return False


def _bridge_token_present() -> bool:
    try:
        from ..bridge_client.client import token_path as _tp

        return _tp().exists()
    except Exception:
        return False


async def _bridge() -> BridgeClient:
    return _get_bridge_client()


def _ok(payload: dict[str, Any], *, simulated: bool | None = None) -> dict[str, Any]:
    sim = simulated if simulated is not None else _client_is_virtual()
    return {"ok": True, **payload, "simulated": sim}


def _client_is_virtual() -> bool:
    c = runtime.get_active_client()
    return isinstance(c, VirtualBoard)


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _require_client() -> dict[str, Any] | object:
    if runtime.is_no_ble():
        return _err(
            "ble_disabled",
            "BLE is disabled via --no-ble. Restart without that flag to use the board.",
        )
    c = runtime.get_active_client()
    if c is None:
        # Lazily create a real BleClient for tools that need one even before
        # connect (e.g. list_boards). In demo mode this is replaced at boot.
        c = BleClient()
        runtime.set_active_client(c)
    return c


def _require_connected() -> dict[str, Any] | object:
    c = _require_client()
    if isinstance(c, dict):
        return c
    if not getattr(c, "is_connected", False):
        return _err(
            "board_not_connected",
            "No board is currently connected. Call `connect_board` first "
            "(or use `list_boards` to find one).",
        )
    return c


# ---------------------------------------------------------------------------
# Tier 3.1 — list_boards
# ---------------------------------------------------------------------------


async def list_boards(scan_timeout_s: float = 3.0) -> dict[str, Any]:
    gate = check_state("list_boards", requires_doctor=False)
    if gate is not None:
        return gate
    if scan_timeout_s <= 0 or scan_timeout_s > 30:
        return _err("invalid_filter", "scan_timeout_s must be in (0, 30]", param="scan_timeout_s")
    log.info("list_boards scan_timeout_s=%.1f", scan_timeout_s)

    if _use_bridge():
        try:
            res = await (await _bridge()).scan(timeout_s=scan_timeout_s)
        except BridgeError as exc:
            return _bridge_err(exc)
        saved = {b.get("address"): b for b in boards_store.list_boards()}
        out = []
        for b in res.get("boards", []):
            saved_rec = saved.get(b.get("address")) or {}
            out.append({
                "name": b.get("name"),
                "address": b.get("address"),
                "rssi": b.get("rssi"),
                "friendly_name": saved_rec.get("friendly_name"),
                "last_seen_at": saved_rec.get("last_connected_at"),
            })
        return {"ok": True, "boards": out, "count": len(out), "simulated": bool(res.get("simulated"))}

    c = _require_client()
    if isinstance(c, dict):
        return c

    try:
        candidates = await c.discover(timeout_s=scan_timeout_s)
    except BlePermissionDenied as exc:
        return _err(
            "ble_permission_denied",
            f"macOS / OS blocked Bluetooth access: {exc}. "
            "Grant Bluetooth permission to your terminal in "
            "System Settings → Privacy & Security → Bluetooth.",
        )
    except BleNotAvailable as exc:
        return _err("ble_unavailable", str(exc))
    except Exception as exc:  # pragma: no cover
        return _err("ble_scan_failed", f"{exc!r}")

    # Cross-reference with saved boards for friendly_name + last_seen.
    saved = {b.get("address"): b for b in boards_store.list_boards()}
    out = []
    for cand in candidates:
        saved_rec = saved.get(cand.address) or {}
        out.append(
            {
                "name": cand.name,
                "address": cand.address,
                "rssi": cand.rssi,
                "friendly_name": saved_rec.get("friendly_name"),
                "last_seen_at": saved_rec.get("last_connected_at"),
            }
        )
    return _ok({"boards": out, "count": len(out)})


# ---------------------------------------------------------------------------
# Tier 3.2 — connect_board
# ---------------------------------------------------------------------------


async def connect_board(name_or_id: str | None = None) -> dict[str, Any]:
    gate = check_state("connect_board", requires_doctor=False)
    if gate is not None:
        return gate

    if _use_bridge():
        try:
            res = await (await _bridge()).connect(name_or_id)
        except BridgeError as exc:
            return _bridge_err(exc)
        board = res.get("board") or {}
        info = {
            "name": board.get("name"),
            "address": board.get("address"),
            "connected_at": _utcnow(),
            "fw_version": board.get("fw_version"),
            "last_upload_at": None,
            "last_program_id": None,
        }
        state_mod.set_current_board(info)
        if board.get("address"):
            boards_store.remember_board(board["address"], friendly_name=None)
        return {"ok": True, "board": info, "simulated": bool(res.get("simulated"))}

    c = _require_client()
    if isinstance(c, dict):
        return c

    log.info("connect_board name_or_id=%r is_virtual=%s", name_or_id, _client_is_virtual())

    # Resolve address.
    address: Optional[str] = None
    if _client_is_virtual():
        address = name_or_id or "virtual"
    else:
        # 1) exact saved name match
        if name_or_id:
            saved = boards_store.find_by_name_or_address(name_or_id)
            if saved is not None:
                address = saved["address"]
            else:
                address = name_or_id  # treat as raw address
        else:
            # 2) previously connected
            cur = state_mod.load_state().get("current_board") or {}
            address = cur.get("address")
            if not address:
                # 3) best RSSI from a fresh scan
                try:
                    cands = await c.discover(timeout_s=3.0)
                except Exception as exc:
                    return _err("ble_scan_failed", f"{exc!r}")
                if not cands:
                    return _err(
                        "no_boards_found",
                        "No boards advertising. Make sure the Tokymaker is powered on "
                        "and within ~5 m. Try `list_boards` to scan again.",
                    )
                cands.sort(key=lambda x: (x.rssi if x.rssi is not None else -999), reverse=True)
                address = cands[0].address

    try:
        await c.connect(address)
    except BlePermissionDenied as exc:
        return _err("ble_permission_denied", str(exc))
    except BleNotAvailable as exc:
        return _err("ble_unavailable", str(exc))
    except Exception as exc:
        return _err("board_unreachable", f"BLE connect failed: {exc!r}", address=address)

    name = getattr(c, "name", None) or address
    info = {
        "name": name,
        "address": address,
        "connected_at": _utcnow(),
        "fw_version": None,
        "last_upload_at": None,
        "last_program_id": None,
    }
    state_mod.set_current_board(info)
    boards_store.remember_board(address, friendly_name=None)
    return _ok({"board": info})


# ---------------------------------------------------------------------------
# Tier 3.3 — disconnect_board
# ---------------------------------------------------------------------------


async def disconnect_board() -> dict[str, Any]:
    gate = check_state("disconnect_board")
    if gate is not None:
        return gate
    if _use_bridge():
        try:
            res = await (await _bridge()).disconnect()
        except BridgeError as exc:
            return _bridge_err(exc)
        state_mod.set_current_board(None)
        state_mod.set_program_running(False)
        return {"ok": True, "disconnected": True, "simulated": False, **{k: v for k, v in res.items() if k not in ("ok",)}}
    c = runtime.get_active_client()
    if c is None or not getattr(c, "is_connected", False):
        return _ok({"already_disconnected": True})
    try:
        await c.disconnect()
    except Exception as exc:  # pragma: no cover
        return _err("ble_disconnect_failed", f"{exc!r}")
    state_mod.set_current_board(None)
    state_mod.set_program_running(False)
    return _ok({"disconnected": True})


# ---------------------------------------------------------------------------
# Tier 3.4 — get_state
# ---------------------------------------------------------------------------


async def get_state() -> dict[str, Any]:
    s = state_mod.load_state()
    c = runtime.get_active_client()
    connected = bool(c and getattr(c, "is_connected", False))
    simulated = _client_is_virtual()
    bridge_connected: bool | None = None
    if _use_bridge():
        try:
            res = await (await _bridge()).state()
            connected = bool(res.get("connected"))
            bridge_connected = connected
            simulated = bool(res.get("simulated"))
        except BridgeError:
            # Bridge unreachable — report local view, plus flag.
            bridge_connected = False
    out = {
        "current_board": s.get("current_board"),
        "program_running": s.get("program_running", False),
        "last_program_id": s.get("last_program_id"),
        "connected": connected,
        "demo_mode": runtime.is_demo_mode(),
        "no_ble": runtime.is_no_ble(),
    }
    if bridge_connected is not None:
        out["bridge_reachable"] = bridge_connected if connected else (bridge_connected is True)
    return {"ok": True, **out, "simulated": simulated}


# ---------------------------------------------------------------------------
# Tier 3.5 — upload_program
# ---------------------------------------------------------------------------


async def upload_program(
    patch_bin_b64: str | None = None,
    xml: str | None = None,
    on_progress: Optional[Any] = None,
) -> dict[str, Any]:
    async def _emit(stage: float, message: str) -> None:
        if on_progress is None:
            return
        try:
            ret = on_progress(stage, message)
            if asyncio.iscoroutine(ret):
                await ret
        except Exception:  # pragma: no cover - progress is best-effort
            log.exception("upload_program progress callback raised; ignoring")

    gate = check_state("upload_program")
    if gate is not None:
        return gate
    if not _use_bridge():
        c = _require_connected()
        if isinstance(c, dict):
            return c

    if patch_bin_b64 is None and xml is None:
        return _err(
            "invalid_filter",
            "upload_program needs either `patch_bin_b64` (precompiled patch) "
            "or `xml` (source — will be compiled via compile_xml).",
        )

    # Bridge fast-path. We still compile xml locally via Tier-2; only the
    # write-to-board step crosses the wire.
    if _use_bridge():
        bin_bytes: Optional[bytes] = None
        if patch_bin_b64 is not None:
            try:
                bin_bytes = base64.b64decode(patch_bin_b64)
            except Exception as exc:
                return _err("invalid_filter", f"patch_bin_b64 is not valid base64: {exc!r}")
        else:
            await _emit(0.0, "compiling program")
            try:
                bin_bytes = await _compile_xml_via_tier2(xml or "")
            except _CompileNotAvailable as exc:
                return _err("compile_unavailable", str(exc))
            except _CompileFailed as exc:
                return _err("compile_failed", str(exc))
        assert bin_bytes is not None
        if len(bin_bytes) > PATCH_MAX_LEN:
            return _err(
                "patch_too_large",
                f"patch is {len(bin_bytes)} bytes; max is {PATCH_MAX_LEN}",
                patch_bytes=len(bin_bytes),
                limit_bytes=PATCH_MAX_LEN,
            )
        await _emit(1.0, f"flashing {len(bin_bytes)} B to the board over Bluetooth…")
        try:
            res = await (await _bridge()).upload(bin_bytes)
        except BridgeError as exc:
            return _bridge_err(exc)
        state_mod.set_program_running(True)
        cur = state_mod.load_state().get("current_board") or {}
        cur["last_upload_at"] = _utcnow()
        state_mod.set_current_board(cur)
        retries = res.get("retries_used") or 0
        chunks = res.get("chunks")
        await _emit(2.0, f"done — {chunks} chunks, {retries} retries")
        out = {
            "ok": True,
            "bytes_sent": res.get("bytes_sent"),
            "chunks": chunks,
            "retries_used": retries,
            "elapsed_ms": res.get("elapsed_ms"),
            "simulated": bool(res.get("simulated")),
        }
        # Surface a weak-link warning: retries mean the BLE signal was marginal.
        if retries:
            out["note"] = (
                f"{retries} chunk retr{'y' if retries == 1 else 'ies'} were needed — "
                "the Bluetooth link is weak. Move the board closer to the computer "
                "if the flash was slow or failed."
            )
        return out

    patch_bin: Optional[bytes] = None
    if patch_bin_b64 is not None:
        try:
            patch_bin = base64.b64decode(patch_bin_b64)
        except Exception as exc:
            return _err("invalid_filter", f"patch_bin_b64 is not valid base64: {exc!r}")
    else:
        # xml mode: delegate to Phase 6b's compile_xml via tool registry.
        try:
            compiled = await _compile_xml_via_tier2(xml or "")
        except _CompileNotAvailable as exc:
            return _err(
                "compile_unavailable",
                str(exc),
                hint=(
                    "Phase 6b's `compile_xml` tool is not registered. "
                    "Re-run upload_program with `patch_bin_b64` instead, or wait "
                    "for the 6b drop."
                ),
            )
        except _CompileFailed as exc:
            return _err("compile_failed", str(exc))
        patch_bin = compiled

    assert patch_bin is not None
    if len(patch_bin) > PATCH_MAX_LEN:
        return _err(
            "patch_too_large",
            f"patch is {len(patch_bin)} bytes; max is {PATCH_MAX_LEN} bytes ({PATCH_MAX_LEN // 1024} KB).",
            patch_bytes=len(patch_bin),
            limit_bytes=PATCH_MAX_LEN,
        )

    # If virtual, also push the XML to the virtual board so tail_console works.
    if _client_is_virtual() and xml is not None:
        try:
            c.set_last_xml(xml)
        except Exception:
            pass

    started = time.monotonic()
    try:
        async with c.gatt_lock.section("upload_program", op_timeout_s=30.0):
            result = await upload_patch(
                c,
                patch_bin,
                chunk_size=512,
                retry_backoff_ms=(100, 200, 400),
                per_chunk_timeout_s=5.0,
                simulated=_client_is_virtual(),
            )
    except PatchTooLargeError as exc:
        return _err("patch_too_large", str(exc))
    except UploadFailedError as exc:
        return _err(
            "upload_failed",
            str(exc),
            chunks_sent=exc.chunks_sent,
            atomic_stop_succeeded=exc.stopped,
        )
    except CancelledByWatchdog as exc:
        return _err("ble_timeout", str(exc))
    except CancelledByEmergencyStop as exc:
        return _err("cancelled_by_emergency_stop", str(exc))
    except Exception as exc:  # pragma: no cover
        return _err("upload_failed", f"{exc!r}")

    elapsed_ms = int((time.monotonic() - started) * 1000)
    state_mod.set_program_running(True)
    cur = state_mod.load_state().get("current_board") or {}
    cur["last_upload_at"] = _utcnow()
    state_mod.set_current_board(cur)

    return _ok(
        {
            "bytes_sent": result.bytes_sent,
            "chunks": result.chunks,
            "retries_used": result.retries_used,
            "elapsed_ms": elapsed_ms,
        }
    )


# ---------------------------------------------------------------------------
# Tier 3.6 — stop_program
# ---------------------------------------------------------------------------


async def stop_program() -> dict[str, Any]:
    gate = check_state("stop_program")
    if gate is not None:
        return gate
    if _use_bridge():
        try:
            await (await _bridge()).stop()
        except BridgeError as exc:
            return _bridge_err(exc)
        state_mod.set_program_running(False)
        return {"ok": True, "stopped": True, "simulated": False}
    c = _require_connected()
    if isinstance(c, dict):
        return c
    try:
        async with c.gatt_lock.section("stop_program", op_timeout_s=5.0):
            await upload_stop_program(c)
    except Exception as exc:
        return _err("stop_failed", f"{exc!r}")
    state_mod.set_program_running(False)
    return _ok({"stopped": True})


# ---------------------------------------------------------------------------
# Tier 3.7 — tail_console
# ---------------------------------------------------------------------------


async def tail_console(
    duration_s: float = 30,
    until_match: str | None = None,
) -> dict[str, Any]:
    gate = check_state("tail_console")
    if gate is not None:
        return gate
    if not _use_bridge():
        c = _require_connected()
        if isinstance(c, dict):
            return c
    if duration_s <= 0 or duration_s > 300:
        return _err("invalid_filter", "duration_s must be in (0, 300]", param="duration_s")

    if _use_bridge():
        lines: list[str] = []
        matched = False
        try:
            async for ev in (await _bridge()).sse_console(
                duration_s=duration_s, until_match=until_match
            ):
                if ev.get("event") == "data" and "line" in ev:
                    lines.append(ev["line"])
                if ev.get("event") == "matched":
                    matched = True
                    break
        except BridgeError as exc:
            return _bridge_err(exc)
        return {"ok": True, "lines": lines, "matched": matched, "simulated": False}

    if _client_is_virtual():
        # The virtual board exposes a sync drain; emulate a streaming wait so
        # the timing feels right but the test isn't slow.
        end = time.monotonic() + min(duration_s, 1.5)
        out: list[str] = []
        while time.monotonic() < end:
            new = await c.drain_console(max_lines=200)
            out = new
            if until_match and any(until_match in line for line in out):
                break
            await asyncio.sleep(0.1)
        return _ok({"lines": out, "matched": bool(until_match and any(until_match in l for l in out))})

    # Real-board path: subscribe to inbound and accumulate ASCII payloads.
    lines: list[str] = []
    event = asyncio.Event()

    def _on_payload(payload: bytes) -> None:
        try:
            line = payload.decode("ascii", errors="replace").strip()
        except Exception:
            return
        if line:
            lines.append(line)
            if until_match and until_match in line:
                event.set()

    c.subscribe(_on_payload)
    try:
        if until_match:
            try:
                await asyncio.wait_for(event.wait(), timeout=duration_s)
            except asyncio.TimeoutError:
                pass
        else:
            await asyncio.sleep(duration_s)
    finally:
        c.unsubscribe(_on_payload)
    return _ok({"lines": lines, "matched": bool(until_match and any(until_match in l for l in lines))})


# ---------------------------------------------------------------------------
# Tier 3.8 — read_logs
# ---------------------------------------------------------------------------


async def read_logs(since: str | None = None, max_lines: int = 100) -> dict[str, Any]:
    """Read boot/system logs over BLE if firmware supports it.

    Per firmware-api §2: the firmware's own log channel is USB; BLE has no
    dedicated log stream. This tool exists to give the LLM a structured
    "not available here" answer.
    """
    gate = check_state("read_logs")
    if gate is not None:
        return gate
    if max_lines < 1 or max_lines > 1000:
        return _err("invalid_filter", "max_lines must be in [1, 1000]", param="max_lines")

    if _use_bridge():
        try:
            res = await (await _bridge()).logs(since=since, max_lines=max_lines)
        except BridgeError as exc:
            return _bridge_err(exc)
        out = {"ok": True, **{k: v for k, v in res.items() if k != "ok"}, "simulated": False}
        return out

    if _client_is_virtual():
        c = runtime.get_active_client()
        lines = await c.drain_console(max_lines=max_lines)
        return _ok({"lines": lines, "source": "virtual_console"})

    return _ok(
        {
            "lines": [],
            "source": "ble",
            "note": (
                "no log stream available on this firmware over BLE — "
                "use `tail_console` (consolePrint) for runtime output, or USB serial "
                "(115200, 8N1) for boot logs"
            ),
        }
    )


# ---------------------------------------------------------------------------
# Tier 3.9 — slider_write
# ---------------------------------------------------------------------------


async def slider_write(slot_or_name: int | str, value: int) -> dict[str, Any]:
    gate = check_state("slider_write")
    if gate is not None:
        return gate

    slot: Optional[int] = None
    if isinstance(slot_or_name, int):
        slot = slot_or_name
    else:
        # Try parse as int first.
        try:
            slot = int(slot_or_name)
        except Exception:
            slot = await _resolve_slider_name_via_tier2(slot_or_name)
            if slot is None:
                return _err(
                    "unknown_slider",
                    f"Could not resolve slider name '{slot_or_name}'. "
                    "Pass an integer 0..2 or use `inspect_program_io` to look up names.",
                    name=slot_or_name,
                )

    if _use_bridge():
        if slot not in (0, 1, 2):
            return _err("invalid_filter", f"slot must be 0..2, got {slot}", param="slot")
        if not 0 <= int(value) <= 255:
            return _err("invalid_filter", "value must be 0..255", param="value")
        try:
            await (await _bridge()).slider(int(slot), int(value))
        except BridgeError as exc:
            return _bridge_err(exc)
        return {"ok": True, "slot": int(slot), "value": int(value), "simulated": False}

    c = _require_connected()
    if isinstance(c, dict):
        return c
    if slot not in (0, 1, 2):
        return _err("invalid_filter", f"slot must be 0..2, got {slot}", param="slot")
    if not 0 <= int(value) <= 255:
        return _err("invalid_filter", "value must be 0..255", param="value")
    try:
        await livectl_slider_write(c, int(slot), int(value))
    except CancelledByWatchdog as exc:
        return _err("ble_timeout", str(exc))
    except Exception as exc:
        return _err("slider_write_failed", f"{exc!r}")
    return _ok({"slot": int(slot), "value": int(value)})


# ---------------------------------------------------------------------------
# Tier 3.10 — sensor_subscribe
# ---------------------------------------------------------------------------


async def sensor_subscribe(
    name_or_slot: int | str | None = None,
    duration_s: float = 5.0,
) -> dict[str, Any]:
    """Collect inbound 0x83 sensor frames for ``duration_s`` and return them.

    The MCP spec calls for progress notifications; in this v1 we accumulate
    and return — Phase 6e can wire it to true streaming progress.
    """
    gate = check_state("sensor_subscribe")
    if gate is not None:
        return gate
    if duration_s <= 0 or duration_s > 60:
        return _err("invalid_filter", "duration_s must be in (0, 60]", param="duration_s")

    if _use_bridge():
        filter_name: Optional[str] = None
        if isinstance(name_or_slot, int):
            filter_name = f"slider{name_or_slot}"
        elif isinstance(name_or_slot, str) and name_or_slot:
            filter_name = name_or_slot
        samples: list[dict[str, Any]] = []
        try:
            async for ev in (await _bridge()).sse_sensors(
                name=filter_name, duration_s=duration_s
            ):
                if ev.get("event") == "data":
                    samples.append({
                        "name": ev.get("name"),
                        "value": ev.get("value"),
                        "ts": _utcnow(),
                    })
        except BridgeError as exc:
            return _bridge_err(exc)
        return {"ok": True, "samples": samples, "count": len(samples), "simulated": False}

    c = _require_connected()
    if isinstance(c, dict):
        return c

    samples: list[dict[str, Any]] = []
    filter_name: Optional[str] = None
    if isinstance(name_or_slot, int):
        filter_name = f"slider{name_or_slot}"
    elif isinstance(name_or_slot, str) and name_or_slot:
        filter_name = name_or_slot

    def _on(name: str, value: int) -> None:
        if filter_name and name != filter_name:
            return
        samples.append({"name": name, "value": value, "ts": _utcnow()})

    unsub = livectl_sensor_subscribe(c, _on)
    try:
        await asyncio.sleep(duration_s)
    finally:
        unsub()
    return _ok({"samples": samples, "count": len(samples)})


# ---------------------------------------------------------------------------
# Tier 3.11 — inject_button
# ---------------------------------------------------------------------------


_BUTTON_NAMES = {"a": 0, "b": 1, "x": 2, "y": 3, "up": 4, "down": 5, "left": 6, "right": 7}


async def inject_button(button: str, pressed: bool) -> dict[str, Any]:
    gate = check_state("inject_button")
    if gate is not None:
        return gate
    bid: Optional[int] = None
    if button is None:
        return _err("invalid_filter", "button is required", param="button")
    if _use_bridge():
        try:
            res = await (await _bridge()).button(str(button), bool(pressed))
        except BridgeError as exc:
            return _bridge_err(exc)
        return {"ok": True, "button_id": res.get("button_id"), "pressed": bool(pressed), "simulated": False}
    c = _require_connected()
    if isinstance(c, dict):
        return c
    s = str(button).strip().lower()
    if s.isdigit():
        bid = int(s)
    else:
        bid = _BUTTON_NAMES.get(s)
    if bid is None or not 0 <= bid <= 255:
        return _err(
            "unknown_button",
            f"Unknown button '{button}'. Try a/b/x/y/up/down/left/right or an integer 0..255.",
            param="button",
        )
    try:
        await livectl_inject_button(c, bid, bool(pressed))
    except Exception as exc:
        return _err("inject_button_failed", f"{exc!r}")
    return _ok({"button_id": bid, "pressed": bool(pressed)})


# ---------------------------------------------------------------------------
# Tier 3.12 — emergency_stop
# ---------------------------------------------------------------------------


async def emergency_stop() -> dict[str, Any]:
    """Lock-bypassing path (robustness-spec §3). Always returns ok=True
    when at all possible: virtual board always succeeds; real board may
    return ``emergency_stop_partial`` if the empty patch can't be written.
    """
    # No state-gate — emergency_stop must always run.
    if _use_bridge():
        try:
            res = await (await _bridge()).emergency_stop()
        except BridgeError as exc:
            # Even on bridge failure, mark program stopped locally.
            state_mod.set_program_running(False)
            return _bridge_err(exc)
        state_mod.set_program_running(False)
        return {"ok": True, "stopped": True, "simulated": bool(res.get("simulated", False))}
    c = runtime.get_active_client()
    if c is None or not getattr(c, "is_connected", False):
        # Even without a connection we report success — there's nothing to stop.
        state_mod.set_program_running(False)
        return _ok({"stopped": True, "note": "no active board"})

    # 1) Set cancel event + force-release any in-flight op.
    try:
        await c.gatt_lock.force_release_for_emergency_stop()
    except Exception:  # pragma: no cover
        log.exception("force_release raised")

    # 2) Virtual: instant.
    if _client_is_virtual():
        try:
            await c.emergency_stop_simulated()
        except Exception:  # pragma: no cover
            pass
        state_mod.set_program_running(False)
        return _ok({"stopped": True})

    # 3) Real: send empty-stop patch.
    try:
        await upload_stop_program(c)
        state_mod.set_program_running(False)
        return _ok({"stopped": True})
    except Exception as exc:
        return _err(
            "emergency_stop_partial",
            f"Could not confirm empty-stop write: {exc!r}. "
            "The board likely halted anyway because the cancel event was set, "
            "but please power-cycle to be certain.",
        )


# ---------------------------------------------------------------------------
# Tier 2 bridges (best-effort; tolerant to 6b not yet being registered).
# ---------------------------------------------------------------------------


class _CompileNotAvailable(RuntimeError):
    pass


class _CompileFailed(RuntimeError):
    pass


async def _compile_xml_via_tier2(xml: str) -> bytes:
    """Try to call Phase 6b's compile_xml without importing it directly.

    Phase 6b will expose ``tokymaker_mcp.tools.authoring.compile_xml`` (or
    similar). We probe for it; if absent, raise _CompileNotAvailable.
    """
    try:
        from . import authoring as _authoring  # type: ignore[attr-defined]
    except Exception as exc:
        raise _CompileNotAvailable(
            "Tier-2 authoring/compile tools are not yet wired into this build."
        ) from exc
    fn = getattr(_authoring, "compile_xml", None)
    if fn is None:
        raise _CompileNotAvailable("authoring.compile_xml is not exported yet.")
    res = fn(xml)
    if asyncio.iscoroutine(res):
        res = await res
    if not isinstance(res, dict):
        raise _CompileFailed(f"unexpected compile result: {type(res).__name__}")
    if not res.get("ok"):
        raise _CompileFailed(res.get("message") or "compile_xml reported failure")
    b64 = res.get("patch_bin_b64") or res.get("patch_b64")
    if not b64:
        raise _CompileFailed("compile_xml succeeded but did not return patch_bin_b64")
    return base64.b64decode(b64)


async def _resolve_slider_name_via_tier2(name: str) -> int | None:
    try:
        from . import authoring as _authoring  # type: ignore[attr-defined]
    except Exception:
        return None
    fn = getattr(_authoring, "inspect_program_io", None)
    if fn is None:
        return None
    try:
        res = fn()
        if asyncio.iscoroutine(res):
            res = await res
        sliders = (res or {}).get("sliders", []) or []
        for entry in sliders:
            if entry.get("name") == name:
                return int(entry.get("slot"))
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register_hardware_tools(mcp) -> None:
    @mcp.tool(description=(
        "Scan for advertising Tokymaker boards. Returns name, address, RSSI, "
        "and (if previously seen) friendly_name + last_seen_at. In demo mode "
        "returns the synthetic 'Tokymaker_virtual-DEMO' board."
    ))
    async def list_boards_tool(scan_timeout_s: float = 3.0) -> dict[str, Any]:
        return await list_boards(scan_timeout_s)

    @mcp.tool(description=(
        "Connect to a Tokymaker. Pass `name_or_id` to target a specific board "
        "(friendly_name, advertising name, or address); leave None to auto-"
        "select (previously connected → best RSSI). Populates `current_board`."
    ))
    async def connect_board_tool(name_or_id: str | None = None) -> dict[str, Any]:
        return await connect_board(name_or_id)

    @mcp.tool(description="Disconnect from the currently-connected board (no-op if none).")
    async def disconnect_board_tool() -> dict[str, Any]:
        return await disconnect_board()

    @mcp.tool(description=(
        "Return the current MCP state: connected board, demo_mode, no_ble, "
        "whether a program is running, last_program_id."
    ))
    async def get_state_tool() -> dict[str, Any]:
        return await get_state()

    @mcp.tool(description=(
        "Upload a program to the board. Pass either `patch_bin_b64` (a "
        "precompiled 0xF1 patch, base64-encoded) OR `xml` (Blockly source — "
        "compiled via Phase-6b `compile_xml`). Chunked at 512 B with 3-retry "
        "backoff and an automatic empty-stop fallback if the upload fails. "
        "Emits progress notifications (compiling -> flashing -> done) and "
        "returns a `note` warning if the BLE link was weak (chunk retries)."
    ))
    async def upload_program_tool(
        ctx: Context,  # auto-injected by FastMCP; must be required for injection
        patch_bin_b64: str | None = None,
        xml: str | None = None,
    ) -> dict[str, Any]:
        async def _progress(stage: float, message: str) -> None:
            try:
                await ctx.report_progress(stage, 2.0, message)
            except Exception:  # pragma: no cover - best-effort
                log.exception("ctx.report_progress raised; suppressing")

        return await upload_program(
            patch_bin_b64=patch_bin_b64, xml=xml, on_progress=_progress,
        )

    @mcp.tool(description=(
        "Stop the currently-running program by uploading the minimal "
        "empty-stop patch (firmware-api §10)."
    ))
    async def stop_program_tool() -> dict[str, Any]:
        return await stop_program()

    @mcp.tool(description=(
        "Stream console output (consolePrint) from the board for `duration_s` "
        "seconds, or until any line contains `until_match`. Returns the lines."
    ))
    async def tail_console_tool(
        duration_s: float = 30, until_match: str | None = None
    ) -> dict[str, Any]:
        return await tail_console(duration_s, until_match)

    @mcp.tool(description=(
        "Read recent firmware boot/system logs if available. BLE has no "
        "dedicated log stream by default — for runtime output use "
        "`tail_console`, and for boot logs use USB serial (115200 8N1)."
    ))
    async def read_logs_tool(since: str | None = None, max_lines: int = 100) -> dict[str, Any]:
        return await read_logs(since, max_lines)

    @mcp.tool(description=(
        "Write a slider value (live control). `slot_or_name` is either an "
        "integer 0..2 or a slider name from the running program (resolved via "
        "`inspect_program_io`). `value` is 0..255."
    ))
    async def slider_write_tool(slot_or_name: int | str, value: int) -> dict[str, Any]:
        return await slider_write(slot_or_name, value)

    @mcp.tool(description=(
        "Subscribe to sensor frames (0x83) for `duration_s` seconds, "
        "optionally filtering by name or slot. Returns a samples array "
        "with {name, value, ts}."
    ))
    async def sensor_subscribe_tool(
        name_or_slot: int | str | None = None, duration_s: float = 5.0
    ) -> dict[str, Any]:
        return await sensor_subscribe(name_or_slot, duration_s)

    @mcp.tool(description=(
        "Inject a remote-button event (0x80). `button` accepts "
        "a/b/x/y/up/down/left/right or a raw integer 0..255; `pressed` is "
        "true on press, false on release."
    ))
    async def inject_button_tool(button: str, pressed: bool) -> dict[str, Any]:
        return await inject_button(button, pressed)

    @mcp.tool(description=(
        "Lock-bypassing emergency stop: cancels any in-flight BLE op and "
        "uploads the empty-stop patch. Always succeeds when at all possible."
    ))
    async def emergency_stop_tool() -> dict[str, Any]:
        return await emergency_stop()
