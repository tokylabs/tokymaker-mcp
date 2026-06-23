"""Tier-1b memory tools — write → read → list → delete cycle."""

from __future__ import annotations

from tokymaker_mcp.tools import memory as mem


def _fresh_session(monkeypatch):
    monkeypatch.setattr(mem, "_SESSION_ID", None)
    mem.set_session("test-session-" + __name__.replace(".", "-"))


def test_remember_then_list(monkeypatch):
    _fresh_session(monkeypatch)
    rec = mem.remember_program("hello-v1", "first hello-world", xml_body="<xml/>")
    assert rec["name"] == "hello-v1"
    res = mem.list_my_programs(limit=10)
    assert res["ok"] is True
    ids = [r["id"] for r in res["programs"]]
    assert rec["id"] in ids


def test_get_my_program(monkeypatch):
    _fresh_session(monkeypatch)
    rec = mem.remember_program("snake-v1", "snake with IoT", xml_body="<snake/>")
    res = mem.get_my_program(rec["id"])
    assert res["ok"] is True
    assert res["xml"] == "<snake/>"
    assert res["record"]["name"] == "snake-v1"


def test_get_my_program_not_found(monkeypatch):
    _fresh_session(monkeypatch)
    res = mem.get_my_program("nonexistent-id")
    assert res["ok"] is False
    assert res["code"] == "program_not_found"


def test_delete_my_program(monkeypatch):
    _fresh_session(monkeypatch)
    rec = mem.remember_program("deleteme", "to be deleted", xml_body="<x/>")
    res = mem.delete_my_program(rec["id"])
    assert res["ok"] is True
    assert res["deleted"] is True
    # Second delete returns program_not_found.
    res2 = mem.delete_my_program(rec["id"])
    assert res2["ok"] is False
    assert res2["code"] == "program_not_found"


def test_list_limit_validation(monkeypatch):
    _fresh_session(monkeypatch)
    res = mem.list_my_programs(limit=999)
    assert res["ok"] is False
    assert res["code"] == "invalid_filter"


def test_list_empty(monkeypatch):
    _fresh_session(monkeypatch)
    # Brand new session — should return empty.
    mem.set_session("empty-session-" + str(id(object())))
    res = mem.list_my_programs(limit=5)
    assert res["ok"] is True
    assert res["programs"] == []
