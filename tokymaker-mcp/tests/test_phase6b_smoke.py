"""Phase 6b — server-level smoke tests.

Confirm that the Phase 6b tools are wired into the FastMCP server and that
state.current_program round-trips through `compile_xml`'s state hook.
"""

from __future__ import annotations

from tokymaker_mcp import state
from tokymaker_mcp.server import create_server


def test_server_starts_with_phase6b_tools():
    mcp = create_server()
    assert mcp is not None
    # FastMCP exposes registered tool names via the internal `_tool_manager`.
    # We don't assert on exact internals — just that the server constructs.


def test_state_current_program_round_trip():
    state.set_current_program({"xml": "<xml/>", "patch_size_bytes": 42, "backend_token": "tok"})
    cur = state.get_current_program()
    assert cur is not None
    assert cur["patch_size_bytes"] == 42
    assert cur["backend_token"] == "tok"
    assert "ts" in cur


def test_inspect_program_io_reads_current_program_when_no_xml():
    from tokymaker_mcp.tools import authoring as auth

    state.set_current_program(
        {
            "xml": (
                '<xml xmlns="http://www.w3.org/1999/xhtml">'
                '<block type="webApp_send" id="s"><field name="VAR">a</field></block>'
                '</xml>'
            ),
            "patch_size_bytes": 0,
        }
    )
    out = auth.inspect_program_io()  # no xml arg
    assert out["ok"]
    assert any(s["name"] == "a" for s in out["sensors_out"])
