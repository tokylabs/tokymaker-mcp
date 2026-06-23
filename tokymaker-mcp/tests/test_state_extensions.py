"""State extensions (Phase 6c) — boards.json LRU, current_board, program_running."""

from __future__ import annotations

import pytest

from tokymaker_mcp import boards, state
from tokymaker_mcp.tools import onboarding_helpers as onb


@pytest.fixture(autouse=True)
def _empty_boards(tmp_path, monkeypatch):
    # Tests run with TOKYMAKER_MCP_USER_DIR set by conftest — boards.json
    # lives there. Just make sure each test starts clean.
    from tokymaker_mcp import paths

    p = paths.boards_path()
    if p.exists():
        p.unlink()
    yield


def test_remember_then_list():
    boards.remember_board("AA:01", friendly_name="alpha", rssi=-50)
    boards.remember_board("AA:02", friendly_name="beta", rssi=-60)
    out = boards.list_boards()
    assert {b["address"] for b in out} == {"AA:01", "AA:02"}


def test_lru_eviction_at_16():
    for i in range(20):
        boards.remember_board(f"AA:{i:02X}", friendly_name=f"b{i}")
    out = boards.list_boards()
    assert len(out) == 16
    # Newest survive (entry 19 must be present, 0 must be evicted).
    addrs = [b["address"] for b in out]
    assert "AA:13" in addrs
    assert "AA:00" not in addrs


def test_forget_board_by_address():
    boards.remember_board("AA:01", friendly_name="alpha")
    assert boards.forget_board("AA:01") is True
    assert boards.list_boards() == []


def test_forget_board_unknown_returns_false():
    assert boards.forget_board("XX:99") is False


def test_set_current_board_persists():
    info = {"name": "x", "address": "AA:01", "connected_at": "now"}
    state.set_current_board(info)
    s = state.load_state()
    assert s["current_board"]["address"] == "AA:01"
    state.set_current_board(None)
    assert state.get_current_board() is None


def test_set_program_running():
    state.set_program_running(True, program_id="pid-1")
    s = state.load_state()
    assert s["program_running"] is True
    assert s["last_program_id"] == "pid-1"
    state.set_program_running(False)
    s = state.load_state()
    assert s["program_running"] is False


def test_name_board_tool_validates():
    res = onb.name_board("AA:BB", "ok-name_42")
    assert res["ok"] is True
    assert res["board"]["friendly_name"] == "ok-name_42"

    res2 = onb.name_board("AA:BB", "bad name!")  # space + bang are illegal
    assert res2["ok"] is False
    assert res2["code"] == "invalid_filter"
