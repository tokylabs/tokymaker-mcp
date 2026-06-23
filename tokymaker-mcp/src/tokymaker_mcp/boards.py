"""boards.json — persistent identity map for previously-seen boards.

Per v2 §6.5 / §15.5 and onboarding-spec §7. LRU-evicts at 16 entries.

Schema::

    {
      "schema_version": 1,
      "boards": [
        {
          "address": "AA:BB:CC:DD:EE:FF",
          "friendly_name": "kitchen-toky",
          "last_connected_at": "2026-05-12T11:22:33Z",
          "rssi_when_last_seen": -57
        },
        ...
      ]
    }
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any

from . import paths

SCHEMA_VERSION = 1
MAX_BOARDS = 16


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _empty() -> dict[str, Any]:
    return {"schema_version": SCHEMA_VERSION, "boards": []}


def load_boards() -> dict[str, Any]:
    p = paths.boards_path()
    if not p.exists():
        return _empty()
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or "boards" not in data:
            return _empty()
        return data
    except Exception:
        return _empty()


def save_boards(data: dict[str, Any]) -> None:
    p = paths.boards_path()
    tmp = p.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
    os.replace(tmp, p)


def list_boards() -> list[dict[str, Any]]:
    return list(load_boards().get("boards", []))


def remember_board(
    address: str,
    *,
    friendly_name: str | None = None,
    rssi: int | None = None,
) -> dict[str, Any]:
    """Insert or update one board entry; LRU-evicts at MAX_BOARDS.

    Returns the stored record.
    """
    data = load_boards()
    boards = list(data.get("boards", []))
    now = _utcnow()
    # Remove any existing entry for the same address.
    existing = next((b for b in boards if b.get("address") == address), None)
    boards = [b for b in boards if b.get("address") != address]
    rec = {
        "address": address,
        "friendly_name": friendly_name or (existing or {}).get("friendly_name"),
        "last_connected_at": now,
        "rssi_when_last_seen": rssi if rssi is not None else (existing or {}).get("rssi_when_last_seen"),
    }
    # Newest first.
    boards.insert(0, rec)
    if len(boards) > MAX_BOARDS:
        boards = boards[:MAX_BOARDS]
    data["boards"] = boards
    data["schema_version"] = SCHEMA_VERSION
    save_boards(data)
    return rec


def forget_board(name_or_address: str) -> bool:
    data = load_boards()
    boards = data.get("boards", [])
    new = [
        b for b in boards
        if b.get("address") != name_or_address and b.get("friendly_name") != name_or_address
    ]
    if len(new) == len(boards):
        return False
    data["boards"] = new
    save_boards(data)
    return True


def find_by_name_or_address(name_or_id: str) -> dict[str, Any] | None:
    for b in load_boards().get("boards", []):
        if b.get("address") == name_or_id or b.get("friendly_name") == name_or_id:
            return b
    return None


def set_friendly_name(address: str, name: str) -> dict[str, Any]:
    """Used by ``name_board`` (Tier 5)."""
    rec = remember_board(address, friendly_name=name)
    return rec
