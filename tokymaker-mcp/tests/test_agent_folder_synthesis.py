"""Phase 6b — agent-folder synthesis end-to-end (no backend)."""

from __future__ import annotations

import json
from pathlib import Path

from tokymaker_mcp.tools import authoring as auth


def test_full_synthesis_with_all_three_design_blocks(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN">trio</field></block>'
        '<block type="aiAgent_design" id="ad"><field name="FOLDER_BTN">trio</field></block>'
        '<block type="aiModel_design" id="md"><field name="FOLDER_BTN">trio</field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(
        body,
        target_dir=str(tmp_path / "trio"),
        options={"prompt": "rotate the LED ring based on tilt"},
    )
    assert out["ok"]
    written = set(out["files_written"])
    # webapp + aiagent + aimodel artifacts.
    assert "index.html" in written
    assert "config.json" in written
    assert "metadata.json" in written


def test_synthesis_returns_folder_path(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN">rotgame</field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "rotgame"))
    assert out["folder_path"] == str(tmp_path / "rotgame")


def test_synthesis_aiagent_config_is_valid_json(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="aiAgent_design" id="ad"><field name="FOLDER_BTN">a"</field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "a"))
    cfg = json.loads((tmp_path / "a" / "config.json").read_text())
    assert "ranges" in cfg
    assert "model" in cfg


def test_synthesis_overwrite_replaces_files(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN">demo2</field></block>'
        '</xml>'
    )
    target = tmp_path / "demo2"
    auth.synthesize_agent_folder(body, target_dir=str(target))
    (target / "index.html").write_text("manual edit")
    out = auth.synthesize_agent_folder(body, target_dir=str(target), options={"overwrite": True})
    assert "index.html" in out["files_written"]
    assert "manual edit" not in (target / "index.html").read_text()


def test_synthesis_folder_btn_missing_when_no_target_dir():
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN"></field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(body)  # no target_dir
    assert out["code"] == "folder_btn_missing"
