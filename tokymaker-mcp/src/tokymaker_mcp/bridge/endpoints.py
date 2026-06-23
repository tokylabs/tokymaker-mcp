"""Endpoint handlers for the Tokymaker BLE bridge.

Each handler is a thin wrapper around the existing ``ble/*`` primitives.
"""

from __future__ import annotations

import asyncio
import base64
import logging
import time
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field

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
from ..ble.livectl import slider_write as livectl_slider_write
from ..ble.virtual import VirtualBoard
from . import auth as auth_mod

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pydantic request shapes
# ---------------------------------------------------------------------------


class ScanReq(BaseModel):
    timeout_s: float = Field(default=3.0, gt=0, le=30)


class ConnectReq(BaseModel):
    name_or_address: Optional[str] = None


class UploadReq(BaseModel):
    patch_b64: str


class SliderReq(BaseModel):
    slot: int = Field(ge=0, le=2)
    value: int = Field(ge=0, le=255)


class ButtonReq(BaseModel):
    id: str
    pressed: bool


_BUTTON_NAMES = {
    "a": 0, "b": 1, "x": 2, "y": 3,
    "up": 4, "down": 5, "left": 6, "right": 7,
}


# ---------------------------------------------------------------------------
# Auth dependency
# ---------------------------------------------------------------------------


def make_auth_dep(get_token):
    async def _dep(request: Request) -> None:
        expected = get_token()
        if not auth_mod.verify_bearer(
            request.headers.get("authorization"), expected
        ):
            raise HTTPException(status_code=401, detail="invalid_or_missing_token")
    return _dep


# ---------------------------------------------------------------------------
# State holder (one per bridge process)
# ---------------------------------------------------------------------------


class BridgeState:
    """Holds the active BLE client + per-process state."""

    def __init__(self, *, demo: bool = False):
        self.demo = bool(demo)
        self.client: Optional[Any] = None  # BleClient | VirtualBoard
        if demo:
            self.client = VirtualBoard()
        self.board_info: Optional[dict[str, Any]] = None
        self.last_program_id: Optional[str] = None

    def ensure_client(self) -> Any:
        if self.client is None:
            self.client = BleClient()
        return self.client

    def is_virtual(self) -> bool:
        return isinstance(self.client, VirtualBoard)


# ---------------------------------------------------------------------------
# Router factory
# ---------------------------------------------------------------------------


def build_router(state: BridgeState, get_token) -> APIRouter:
    auth_dep = make_auth_dep(get_token)
    router = APIRouter()

    @router.get("/healthz")
    async def healthz() -> dict[str, Any]:
        from .. import __version__
        return {"ok": True, "version": __version__, "demo": state.demo}

    @router.get("/state", dependencies=[Depends(auth_dep)])
    async def get_state() -> dict[str, Any]:
        c = state.client
        connected = bool(c and getattr(c, "is_connected", False))
        return {
            "ok": True,
            "connected": connected,
            "board": state.board_info,
            "fw_version": None,
            "demo": state.demo,
            "simulated": state.is_virtual(),
        }

    @router.post("/scan", dependencies=[Depends(auth_dep)])
    async def scan(req: ScanReq) -> dict[str, Any]:
        c = state.ensure_client()
        try:
            cands = await c.discover(timeout_s=req.timeout_s)
        except BlePermissionDenied as exc:
            raise HTTPException(status_code=403, detail=f"ble_permission_denied: {exc}")
        except BleNotAvailable as exc:
            raise HTTPException(status_code=503, detail=f"ble_unavailable: {exc}")
        return {
            "ok": True,
            "boards": [
                {"name": c.name, "address": c.address, "rssi": c.rssi}
                for c in cands
            ],
            "count": len(cands),
            "simulated": state.is_virtual(),
        }

    @router.post("/connect", dependencies=[Depends(auth_dep)])
    async def connect(req: ConnectReq) -> dict[str, Any]:
        c = state.ensure_client()
        address = req.name_or_address
        if state.is_virtual():
            address = address or "virtual"
        else:
            if not address:
                # Best-RSSI auto-pick
                try:
                    cands = await c.discover(timeout_s=3.0)
                except BlePermissionDenied as exc:
                    raise HTTPException(status_code=403, detail=str(exc))
                except BleNotAvailable as exc:
                    raise HTTPException(status_code=503, detail=str(exc))
                if not cands:
                    raise HTTPException(
                        status_code=404,
                        detail="no_boards_found: power on a Tokymaker within ~5m.",
                    )
                cands.sort(key=lambda x: (x.rssi if x.rssi is not None else -999), reverse=True)
                address = cands[0].address
        try:
            await c.connect(address)
        except BlePermissionDenied as exc:
            raise HTTPException(status_code=403, detail=str(exc))
        except BleNotAvailable as exc:
            raise HTTPException(status_code=503, detail=str(exc))
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"board_unreachable: {exc!r}")
        info = {
            "name": getattr(c, "name", None) or address,
            "address": address,
            "fw_version": None,
        }
        state.board_info = info

        # ---- persistent auto-reconnect (mirrors browser Web Bluetooth behaviour) ----
        _reconnect_addr = address

        def _on_disconnect():
            async def _reconnect():
                # Give the board time to reboot and start advertising again
                await asyncio.sleep(3.0)
                if getattr(c, "is_connected", False):
                    return  # already reconnected
                log.info("auto-reconnect: attempting to reconnect to %s", _reconnect_addr)
                try:
                    await c.connect(_reconnect_addr)
                    state.board_info = info
                    log.info("auto-reconnect: reconnected to %s", _reconnect_addr)
                except Exception as exc:
                    log.warning("auto-reconnect: failed for %s: %r", _reconnect_addr, exc)

            try:
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    loop.create_task(_reconnect())
            except RuntimeError:
                pass  # no running event loop — skip silently

        if not state.is_virtual():
            c.set_disconnect_handler(_on_disconnect)
        # ---- end auto-reconnect ----

        return {"ok": True, "connected": True, "board": info, "simulated": state.is_virtual()}

    @router.post("/disconnect", dependencies=[Depends(auth_dep)])
    async def disconnect() -> dict[str, Any]:
        c = state.client
        if c is None or not getattr(c, "is_connected", False):
            return {"ok": True, "already_disconnected": True}
        try:
            await c.disconnect()
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"disconnect_failed: {exc!r}")
        state.board_info = None
        return {"ok": True, "disconnected": True}

    @router.post("/upload", dependencies=[Depends(auth_dep)])
    async def upload(req: UploadReq) -> dict[str, Any]:
        c = state.client
        if c is None or not getattr(c, "is_connected", False):
            raise HTTPException(status_code=409, detail="board_not_connected")
        try:
            patch_bin = base64.b64decode(req.patch_b64)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"invalid_b64: {exc!r}")
        if len(patch_bin) > PATCH_MAX_LEN:
            raise HTTPException(
                status_code=413,
                detail=f"patch_too_large: {len(patch_bin)} > {PATCH_MAX_LEN}",
            )
        started = time.monotonic()
        try:
            async with c.gatt_lock.section("upload_program", op_timeout_s=30.0):
                result = await upload_patch(
                    c,
                    patch_bin,
                    chunk_size=512,
                    retry_backoff_ms=(100, 200, 400),
                    per_chunk_timeout_s=5.0,
                    simulated=state.is_virtual(),
                )
        except PatchTooLargeError as exc:
            raise HTTPException(status_code=413, detail=f"patch_too_large: {exc}")
        except UploadFailedError as exc:
            raise HTTPException(
                status_code=502,
                detail={
                    "code": "upload_failed",
                    "message": str(exc),
                    "chunks_sent": exc.chunks_sent,
                    "atomic_stop_succeeded": exc.stopped,
                },
            )
        except CancelledByWatchdog as exc:
            raise HTTPException(status_code=504, detail=f"ble_timeout: {exc}")
        except CancelledByEmergencyStop as exc:
            raise HTTPException(status_code=409, detail=f"cancelled_by_emergency_stop: {exc}")
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"upload_failed: {exc!r}")
        elapsed_ms = int((time.monotonic() - started) * 1000)
        return {
            "ok": True,
            "bytes_sent": result.bytes_sent,
            "chunks": result.chunks,
            "retries_used": result.retries_used,
            "elapsed_ms": elapsed_ms,
            "simulated": state.is_virtual(),
        }

    @router.post("/stop", dependencies=[Depends(auth_dep)])
    async def stop() -> dict[str, Any]:
        c = state.client
        if c is None or not getattr(c, "is_connected", False):
            raise HTTPException(status_code=409, detail="board_not_connected")
        try:
            async with c.gatt_lock.section("stop_program", op_timeout_s=5.0):
                await upload_stop_program(c)
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"stop_failed: {exc!r}")
        return {"ok": True, "stopped": True, "simulated": state.is_virtual()}

    @router.post("/emergency_stop", dependencies=[Depends(auth_dep)])
    async def emergency_stop() -> dict[str, Any]:
        c = state.client
        if c is None or not getattr(c, "is_connected", False):
            return {"ok": True, "stopped": True, "note": "no active board"}
        try:
            await c.gatt_lock.force_release_for_emergency_stop()
        except Exception:
            log.exception("force_release_for_emergency_stop failed")
        if state.is_virtual():
            try:
                await c.emergency_stop_simulated()
            except Exception:
                pass
            return {"ok": True, "stopped": True, "simulated": True}
        try:
            await upload_stop_program(c)
        except Exception as exc:
            raise HTTPException(
                status_code=502,
                detail=f"emergency_stop_partial: {exc!r}",
            )
        return {"ok": True, "stopped": True}

    @router.post("/slider", dependencies=[Depends(auth_dep)])
    async def slider(req: SliderReq) -> dict[str, Any]:
        c = state.client
        if c is None or not getattr(c, "is_connected", False):
            raise HTTPException(status_code=409, detail="board_not_connected")
        try:
            await livectl_slider_write(c, req.slot, req.value)
        except CancelledByWatchdog as exc:
            raise HTTPException(status_code=504, detail=f"ble_timeout: {exc}")
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"slider_write_failed: {exc!r}")
        return {"ok": True, "slot": req.slot, "value": req.value, "simulated": state.is_virtual()}

    @router.post("/button", dependencies=[Depends(auth_dep)])
    async def button(req: ButtonReq) -> dict[str, Any]:
        c = state.client
        if c is None or not getattr(c, "is_connected", False):
            raise HTTPException(status_code=409, detail="board_not_connected")
        s = req.id.strip().lower()
        if s.isdigit():
            bid = int(s)
        elif s in _BUTTON_NAMES:
            bid = _BUTTON_NAMES[s]
        else:
            raise HTTPException(status_code=400, detail=f"unknown_button: {req.id}")
        if not 0 <= bid <= 255:
            raise HTTPException(status_code=400, detail=f"button_out_of_range: {bid}")
        try:
            await livectl_inject_button(c, bid, bool(req.pressed))
        except Exception as exc:
            raise HTTPException(status_code=500, detail=f"inject_button_failed: {exc!r}")
        return {"ok": True, "button_id": bid, "pressed": req.pressed, "simulated": state.is_virtual()}

    @router.get("/logs", dependencies=[Depends(auth_dep)])
    async def logs(
        since: Optional[str] = Query(default=None),
        max_lines: int = Query(default=100, ge=1, le=1000),
    ) -> dict[str, Any]:
        c = state.client
        if state.is_virtual() and c is not None:
            lines = await c.drain_console(max_lines=max_lines)
            return {"ok": True, "lines": lines, "source": "virtual_console"}
        return {
            "ok": True,
            "lines": [],
            "source": "ble",
            "note": (
                "no log stream available on this firmware over BLE — "
                "use /sse/console for runtime output"
            ),
        }

    return router
