"""state.json — the first-session state machine cursor (Phase 6a minimal).

Per v2 §8.4 and onboarding-spec.md §5, every non-meta non-Tier-1a tool calls
``check_state()`` on entry; if the state forbids execution, return a
structured guidance payload INSTEAD of running.

Phase 6a stub: we implement States 0 and 1 (welcome / please_run_doctor) and
pass-through for the board states because hardware isn't wired yet.
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

from . import paths

SCHEMA_VERSION = 1


DEFAULT_STATE = {
    "schema_version": SCHEMA_VERSION,
    "first_run": True,
    "first_run_ts": None,
    "doctor_last_run": None,
    "doctor_last_status": None,
    "demo_mode": False,
    "current_board": None,           # {name, address, connected_at, fw_version, ...}
    "program_running": False,        # State 3 — set true after successful upload
    "last_program_id": None,
    # Phase 6b — last authored/compiled program. Populated by compile_xml,
    # consumed by inspect_program_io when called without an xml argument.
    "current_program": None,         # {xml, patch_size_bytes, backend_token, ts}
}


def get_current_program() -> dict[str, Any] | None:
    """Return the cached current_program payload (or None)."""
    s = load_state()
    return s.get("current_program")


def set_current_program(payload: dict[str, Any]) -> None:
    """Persist the current_program payload (xml + metadata)."""
    s = load_state()
    enriched = dict(payload)
    enriched.setdefault("ts", _utcnow())
    s["current_program"] = enriched
    save_state(s)


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_state() -> dict[str, Any]:
    p = paths.state_path()
    if not p.exists():
        return {**DEFAULT_STATE, "_first_load": True}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {**DEFAULT_STATE, "_first_load": True}


def save_state(state: dict[str, Any]) -> None:
    p = paths.state_path()
    # Strip private fields
    clean = {k: v for k, v in state.items() if not k.startswith("_")}
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(clean, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def ensure_state() -> dict[str, Any]:
    """Create state.json with first_run defaults if missing."""
    p = paths.state_path()
    if not p.exists():
        s = dict(DEFAULT_STATE)
        s["first_run_ts"] = _utcnow()
        save_state(s)
        s["_first_load"] = True
        return s
    return load_state()


def check_state(tool_name: str, *, requires_doctor: bool = False) -> dict[str, Any] | None:
    """Return a structured guidance payload if the tool should NOT run; else None.

    Tier-1a knowledge tools should pass ``requires_doctor=False`` (the default)
    and they only get a welcome bump on the very first ever call. Hardware /
    lifecycle tools should pass ``requires_doctor=True``.

    Phase 6a: doctor doesn't exist yet, so when ``requires_doctor=True`` and
    the state says it has never passed, we always return a ``please_run_doctor``
    payload pointing at the (not-yet-shipped) ``doctor`` tool.
    """
    s = load_state()
    is_first_run = s.get("_first_load", False) or not paths.state_path().exists()

    if is_first_run:
        # State 0 — never_run. Persist a state.json so the welcome only fires
        # once per install, but still hint to the caller.
        if not paths.state_path().exists():
            fresh = dict(DEFAULT_STATE)
            fresh["first_run_ts"] = _utcnow()
            save_state(fresh)
        return {
            "_orientation": "welcome",
            "tool_called": tool_name,
            "reason": (
                "This is the first run of the Tokymaker MCP on this machine. "
                "Greet the user, summarize what this MCP can do (knowledge "
                "lookups today; BLE upload coming soon), and offer to run the "
                "`doctor` tool once it ships in a later phase."
            ),
            "next_action_hint": (
                "For now, you can answer knowledge questions about Tokymaker "
                "blocks, families, patterns, and hardware. The `doctor` tool "
                "is not yet shipped; it will appear in Phase 6d."
            ),
        }

    if requires_doctor:
        last = s.get("doctor_last_status")
        if last != "ok":
            return {
                "_orientation": "please_run_doctor",
                "tool_called": tool_name,
                "reason": (
                    "doctor has not passed yet"
                    if last is None
                    else f"last doctor run reported {last}"
                ),
                "next_action_hint": (
                    "Call `doctor` and relay its first failing check's "
                    "`fix_hint` to the user verbatim. (In Phase 6a `doctor` "
                    "is not yet implemented — explain to the user that "
                    "hardware features are coming in a later phase.)"
                ),
            }

    return None


def set_current_board(info: dict[str, Any] | None) -> None:
    """Phase 6c — store/clear the active board record on state.json."""
    s = load_state()
    s["current_board"] = info
    save_state(s)


def get_current_board() -> dict[str, Any] | None:
    return load_state().get("current_board")


def set_program_running(running: bool, *, program_id: str | None = None) -> None:
    s = load_state()
    s["program_running"] = bool(running)
    if program_id is not None:
        s["last_program_id"] = program_id
    save_state(s)


def mark_doctor_result(status: str) -> None:
    """Future hook for Phase 6d's doctor tool."""
    s = load_state()
    s["doctor_last_run"] = _utcnow()
    s["doctor_last_status"] = status
    save_state(s)
