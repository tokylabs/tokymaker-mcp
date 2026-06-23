"""Smoke tests: package imports, server constructs, one resource fetches."""

from __future__ import annotations


def test_package_imports():
    import tokymaker_mcp

    assert tokymaker_mcp.__version__ == "0.1.0"


def test_orientation_text_present():
    from tokymaker_mcp.orientation import orientation_text, cardinal_rules

    txt = orientation_text()
    assert "Tokymaker MCP" in txt
    assert "Cardinal rules" in txt
    rules = cardinal_rules()
    assert len(rules) >= 9
    # Rule 1 starts with "1."
    assert rules[0].startswith("1.")


def test_server_constructs_and_lists_tools():
    from tokymaker_mcp.server import create_server

    mcp = create_server()
    # FastMCP exposes the underlying tool manager
    # via `mcp._tool_manager` (private but stable across recent SDK versions).
    tm = mcp._tool_manager
    tools = list(tm.list_tools())
    names = [t.name for t in tools]
    expected = {
        "search_families",
        "get_family",
        "get_block",
        "list_blocks",
        "list_patterns",
        "get_pattern",
        "get_hardware",
        "list_my_programs",
        "get_my_program",
        "delete_my_program",
    }
    assert expected.issubset(set(names)), f"Missing: {expected - set(names)}"
    assert len(tools) >= 10


def test_server_resources_registered():
    from tokymaker_mcp.server import create_server

    mcp = create_server()
    rm = mcp._resource_manager
    # FastMCP keeps static resources + templates separately.
    statics = [str(r.uri) for r in rm.list_resources()] if hasattr(rm, "list_resources") else []
    templates = (
        [str(t.uri_template) for t in rm.list_templates()] if hasattr(rm, "list_templates") else []
    )
    all_uris = set(statics) | set(templates)
    assert any("tokymaker://overview" in u for u in all_uris)
    assert any("tokymaker://orientation" in u for u in all_uris)
    assert any("tokymaker://blocks" in u for u in all_uris)


def test_kb_loader_one_block_round_trip():
    from tokymaker_mcp.resources import kb_loader

    b = kb_loader.get_block("setserialrgb")
    assert b is not None
    assert b["block_id"] == "setserialrgb"
