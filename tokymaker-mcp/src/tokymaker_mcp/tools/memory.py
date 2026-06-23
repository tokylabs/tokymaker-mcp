"""Tier 1b — Conversation-memory tools (state-aware Knowledge).

Three tools per v2 §3.4: list / get / delete. Storage: append-only JSONL
under ``~/.tokymaker-mcp/memory/<session_id>/programs.jsonl`` (with
tombstones for delete).

Session ID: a stable hash of the MCP connection lifetime. In Phase 6a we
simplify to the local date — the first connection of a day reuses the same
session. The server module sets the current session via ``set_session()``.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .. import paths
from ..state import check_state

log = logging.getLogger(__name__)

_LOCK = threading.Lock()
_SESSION_ID: str | None = None


def set_session(session_id: str) -> None:
    global _SESSION_ID
    _SESSION_ID = session_id


def current_session_id() -> str:
    global _SESSION_ID
    if _SESSION_ID is None:
        # Default: one session per local date.
        _SESSION_ID = "session-" + datetime.now().strftime("%Y%m%d")
    return _SESSION_ID


def _session_dir() -> Path:
    return paths.session_memory_dir(current_session_id())


def _jsonl_path() -> Path:
    return _session_dir() / "programs.jsonl"


def _err(code: str, message: str, **ctx: Any) -> dict[str, Any]:
    return {
        "ok": False,
        "code": code,
        "severity": "error",
        "recover": "llm_action",
        "message": message,
        "context": ctx,
        "simulated": False,
    }


def _ok(payload: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, **payload, "simulated": False}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_records() -> list[dict[str, Any]]:
    """Read the JSONL log, applying tombstones."""
    p = _jsonl_path()
    if not p.exists():
        return []
    deleted: set[str] = set()
    records: dict[str, dict[str, Any]] = {}
    with p.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            if rec.get("_op") == "delete":
                deleted.add(rec.get("id", ""))
                continue
            rid = rec.get("id")
            if not rid:
                continue
            records[rid] = rec
    for d in deleted:
        records.pop(d, None)
    out = list(records.values())
    out.sort(key=lambda r: r.get("created_at", ""), reverse=True)
    return out


def _append(record: dict[str, Any]) -> None:
    p = _jsonl_path()
    with _LOCK:
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record) + "\n")


# ---------------------------------------------------------------------------
# Public API used by tests and by future authoring tools.
# ---------------------------------------------------------------------------


def remember_program(
    name: str,
    intent_summary: str,
    xml_body: str | None = None,
    board: str | None = None,
) -> dict[str, Any]:
    """Save a program record. Used internally by Phase 6b's authoring tools;
    exposed here so tests can populate memory without needing a compile path.
    """
    pid = str(uuid.uuid4())
    xml_path: str | None = None
    if xml_body is not None:
        xml_path = str((_session_dir() / "xml" / f"{pid}.xml").resolve())
        Path(xml_path).parent.mkdir(parents=True, exist_ok=True)
        Path(xml_path).write_text(xml_body, encoding="utf-8")
    rec = {
        "id": pid,
        "name": name[:60],
        "created_at": _now(),
        "intent_summary": (intent_summary or "")[:200],
        "xml_path": xml_path,
        "last_uploaded_at": None,
        "board": board,
        "folder_path": None,
    }
    _append(rec)
    return rec


# ---------------------------------------------------------------------------
# Tier-1b tools
# ---------------------------------------------------------------------------


def list_my_programs(limit: int = 10) -> dict[str, Any]:
    """Return up to ``limit`` records of programs authored in this session, newest first."""
    gate = check_state("list_my_programs")
    if gate is not None:
        return gate

    log.info("list_my_programs limit=%d", limit)

    if limit < 1 or limit > 32:
        return _err("invalid_filter", "limit must be in [1, 32]", param="limit")

    return _ok({"programs": _read_records()[:limit]})


def get_my_program(program_id: str) -> dict[str, Any]:
    """Fetch one program record + XML text."""
    gate = check_state("get_my_program")
    if gate is not None:
        return gate

    log.info("get_my_program id=%r", program_id)

    for rec in _read_records():
        if rec.get("id") == program_id:
            xml = ""
            xpath = rec.get("xml_path")
            if xpath and Path(xpath).exists():
                xml = Path(xpath).read_text(encoding="utf-8")
            return _ok({"record": rec, "xml": xml, "folder_status": "missing"})
    return _err("program_not_found", f"No program with id '{program_id}'", id=program_id)


def delete_my_program(program_id: str, delete_folder: bool = False) -> dict[str, Any]:
    """Append a tombstone for the program; optionally remove its xml file."""
    gate = check_state("delete_my_program")
    if gate is not None:
        return gate

    log.info("delete_my_program id=%r delete_folder=%s", program_id, delete_folder)

    found = None
    for rec in _read_records():
        if rec.get("id") == program_id:
            found = rec
            break
    if found is None:
        return _err("program_not_found", f"No program with id '{program_id}'", id=program_id)

    _append({"_op": "delete", "id": program_id, "ts": _now()})
    xpath = found.get("xml_path")
    if xpath and Path(xpath).exists():
        try:
            os.remove(xpath)
        except OSError:
            pass
    return _ok({"deleted": True, "folder_deleted": False})


def clear_all_memory() -> int:
    """CLI helper: wipe all session memory. Returns count of sessions wiped."""
    root = paths.memory_dir()
    n = 0
    if root.exists():
        for child in root.iterdir():
            if child.is_dir():
                import shutil

                shutil.rmtree(child, ignore_errors=True)
                n += 1
    return n
