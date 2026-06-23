"""Tier-1a knowledge tools — success + 1 error path each."""

from __future__ import annotations

from tokymaker_mcp.tools import knowledge as kn


# ---------------------------------------------------------------------------
# search_families
# ---------------------------------------------------------------------------


def test_search_families_no_args_returns_results():
    res = kn.search_families(limit=5)
    assert res["ok"] is True
    assert "results" in res
    assert len(res["results"]) <= 5
    assert res["total_matched"] >= 1


def test_search_families_with_query():
    res = kn.search_families(query="snake")
    assert res["ok"] is True
    # tokysnake family should rank
    ids = [r["family_id"] for r in res["results"]]
    assert any("snake" in i for i in ids), ids


def test_search_families_invalid_topic():
    res = kn.search_families(topic="not_a_topic")
    assert res["ok"] is False
    assert res["code"] == "invalid_filter"


# ---------------------------------------------------------------------------
# get_family
# ---------------------------------------------------------------------------


def test_get_family_known_id():
    # Pick the first family from MANIFEST so test is data-driven.
    from tokymaker_mcp.resources import kb_loader

    first = kb_loader.manifest()[0]
    res = kn.get_family(first["family_id"])
    assert res["ok"] is True
    assert res["family_id"] == first["family_id"]
    assert res["topic"] == first["topic"]


def test_get_family_unknown_id():
    res = kn.get_family("definitely-not-a-real-family-id-xyz")
    assert res["ok"] is False
    assert res["code"] == "unknown_family"


# ---------------------------------------------------------------------------
# get_block
# ---------------------------------------------------------------------------


def test_get_block_known():
    res = kn.get_block("setserialrgb")
    assert res["ok"] is True
    assert res["block"]["block_id"] == "setserialrgb"
    assert "generated_code" in res["block"]


def test_get_block_unknown():
    res = kn.get_block("not_a_block")
    assert res["ok"] is False
    assert res["code"] == "unknown_block"


# ---------------------------------------------------------------------------
# list_blocks
# ---------------------------------------------------------------------------


def test_list_blocks_no_filter():
    res = kn.list_blocks()
    assert res["ok"] is True
    assert len(res["blocks"]) > 50  # 114 in current KB


def test_list_blocks_by_category():
    res = kn.list_blocks(category="output")
    assert res["ok"] is True
    assert all(b["category"] == "output" for b in res["blocks"])


def test_list_blocks_invalid_category():
    res = kn.list_blocks(category="not-a-category")
    assert res["ok"] is False
    assert res["code"] == "invalid_category"


# ---------------------------------------------------------------------------
# list_patterns
# ---------------------------------------------------------------------------


def test_list_patterns_no_filter():
    res = kn.list_patterns()
    assert res["ok"] is True
    assert len(res["patterns"]) >= 10


def test_list_patterns_section_filter():
    res = kn.list_patterns(section=1)
    assert res["ok"] is True
    assert all(p["section"] == 1 for p in res["patterns"])


def test_list_patterns_invalid_section():
    res = kn.list_patterns(section=999)
    assert res["ok"] is False
    assert res["code"] == "invalid_filter"


# ---------------------------------------------------------------------------
# get_pattern
# ---------------------------------------------------------------------------


def test_get_pattern_by_prefix():
    res = kn.get_pattern("1.1")
    assert res["ok"] is True
    assert res["section"] == 1
    assert "main_repeat" in res["body_md"].lower()


def test_get_pattern_unknown():
    res = kn.get_pattern("does-not-exist-xyz")
    assert res["ok"] is False
    assert res["code"] == "unknown_pattern"


# ---------------------------------------------------------------------------
# get_hardware
# ---------------------------------------------------------------------------


def test_get_hardware_pin_query():
    res = kn.get_hardware("what pins are output")
    assert res["ok"] is True
    assert "pin" in res["intent_detected"]
    assert res["source_section"]


def test_get_hardware_empty_query():
    res = kn.get_hardware("")
    assert res["ok"] is False
    assert res["code"] == "ambiguous_query"


# ---------------------------------------------------------------------------
# State machine: first run yields a welcome payload
# ---------------------------------------------------------------------------


def test_first_run_welcome_payload(first_run_state):
    res = kn.search_families()
    # On a fresh state, the gate fires and returns the orientation payload
    # (not a normal ok=True response).
    assert res.get("_orientation") == "welcome"
