"""Phase 6b — Tier 2 authoring tool tests."""

from __future__ import annotations

import pytest

from tokymaker_mcp.tools import authoring as auth


MIN_OK = (
    '<xml xmlns="http://www.w3.org/1999/xhtml">'
    '<block type="main_repeat" id="m"/>'
    '</xml>'
)


# ---------------------------------------------------------------------------
# validate_xml
# ---------------------------------------------------------------------------


def test_validate_xml_ok():
    out = auth.validate_xml(MIN_OK)
    assert out["ok"]
    assert out["errors"] == []
    assert isinstance(out["stats"], dict)


def test_validate_xml_invalid_target_rejected():
    out = auth.validate_xml(MIN_OK, target="javascript")
    assert not out.get("ok", True)
    assert out["code"] == "invalid_target"


def test_validate_xml_bad_severity_floor_rejected():
    out = auth.validate_xml(MIN_OK, severity_floor="banana")
    assert out["code"] == "invalid_filter"


def test_validate_xml_filters_warnings_when_floor_is_error():
    # XML with a warning (no main_repeat duplicates, but multiple_main_repeat trick).
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="main_repeat" id="a"/>'
        '<block type="main_repeat" id="b"/>'
        '</xml>'
    )
    out_warn = auth.validate_xml(body, severity_floor="warning")
    out_err = auth.validate_xml(body, severity_floor="error")
    assert any(f["code"] == "multiple_main_repeat" for f in out_warn["warnings"])
    assert out_err["warnings"] == []


# ---------------------------------------------------------------------------
# inspect_program_io
# ---------------------------------------------------------------------------


def test_inspect_no_program_loaded_error():
    out = auth.inspect_program_io()  # no xml, no cached current_program
    assert out["code"] == "no_program_loaded"


def test_inspect_basic():
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN">myproj</field></block>'
        '<block type="webApp_send" id="s"><field name="VAR">temp</field></block>'
        '<block type="webApp_receive" id="r1"><field name="VAR">led</field></block>'
        '<block type="webApp_receive" id="r2"><field name="VAR">mot</field></block>'
        '</xml>'
    )
    out = auth.inspect_program_io(body)
    assert out["ok"]
    assert any(s["name"] == "temp" for s in out["sensors_out"])
    assert [a["slot"] for a in out["actuators_in"]] == [0, 1]
    assert out["slot_capacity_used"] == "2 of 3"
    assert out["design_blocks"]["agent_folder"] == "myproj"


def test_inspect_overcap_emits_warning():
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        + "".join(
            f'<block type="webApp_receive" id="r{i}"><field name="VAR">v{i}</field></block>'
            for i in range(4)
        )
        + "</xml>"
    )
    out = auth.inspect_program_io(body)
    assert any("exceeds 3-slot cap" in w for w in out["warnings"])


def test_inspect_micropython_target_hint():
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="toky_micropython" id="m"><field name="CODE">pass</field></block>'
        '</xml>'
    )
    out = auth.inspect_program_io(body)
    assert out["target_language"] == "arduino+micropython_dsl"


def test_inspect_parse_failure():
    out = auth.inspect_program_io("<not xml")
    assert out["code"] == "xml_parse_failed"


# ---------------------------------------------------------------------------
# xml_to_arduino_preview (will hit node_missing absent Node + Blockly bundle)
# ---------------------------------------------------------------------------


def test_preview_refuses_on_validation_error():
    body = '<xml xmlns="http://www.w3.org/1999/xhtml"><block type="NOPE" id="x"/></xml>'
    out = auth.xml_to_arduino_preview(body)
    assert out["code"] == "validation_failed"


def test_preview_node_missing_when_node_path_bad(tmp_path, monkeypatch):
    # Force the resolved node_path to nonsense.
    from tokymaker_mcp import config

    cfg = config.load_config()
    cfg.generator["node_path"] = "/no/such/binary_xyz"

    monkeypatch.setattr(config, "load_config", lambda: cfg)
    out = auth.xml_to_arduino_preview(MIN_OK)
    assert out["code"] in {"node_missing", "generator_failed"}


# ---------------------------------------------------------------------------
# compile_xml
# ---------------------------------------------------------------------------


def test_compile_invalid_target():
    out = auth.compile_xml(MIN_OK, target="javascript")
    assert out["code"] == "invalid_target"


def test_compile_lockout_unconfirmed():
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="disable_upload" id="du"/>'
        '<block type="main_repeat" id="m"/>'
        '</xml>'
    )
    out = auth.compile_xml(body)
    assert out["code"] == "lockout_unconfirmed"


def test_compile_validation_failed_blocks():
    body = '<xml xmlns="http://www.w3.org/1999/xhtml"><block type="UNKNOWN" id="x"/></xml>'
    out = auth.compile_xml(body)
    assert out["code"] == "validation_failed"


# ---------------------------------------------------------------------------
# auto_scaffold_live_control
# ---------------------------------------------------------------------------


def test_auto_scaffold_basic():
    out = auth.auto_scaffold_live_control(
        "",
        "my-game",
        [
            {"name": "led_brightness", "role": "actuator"},
            {"name": "tilt", "role": "sensor"},
        ],
    )
    assert out["ok"]
    assert "webApp_design" in out["xml"]
    assert "webApp_receive" in out["xml"]
    assert "webApp_send" in out["xml"]
    assert out["slot_map"]["led_brightness"] == 0


def test_auto_scaffold_too_many_actuators():
    out = auth.auto_scaffold_live_control(
        "",
        "g",
        [{"name": f"a{i}", "role": "actuator"} for i in range(4)],
    )
    assert out["code"] == "too_many_receives"


def test_auto_scaffold_preserves_existing_blocks():
    src = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="console_print" id="cp"/>'
        '</xml>'
    )
    out = auth.auto_scaffold_live_control(src, "demo", [{"name": "x", "role": "sensor"}])
    assert out["ok"]
    assert "console_print" in out["xml"]


# ---------------------------------------------------------------------------
# synthesize_agent_folder
# ---------------------------------------------------------------------------


def test_synthesize_no_design_blocks():
    out = auth.synthesize_agent_folder(MIN_OK)
    assert out["code"] == "no_design_blocks"


def test_synthesize_writes_webapp_files(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN">demo</field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "demo"))
    assert out["ok"]
    assert "index.html" in out["files_written"]
    assert "prompt.txt" in out["files_written"]
    assert (tmp_path / "demo" / "index.html").exists()


def test_synthesize_skips_when_overwrite_false(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="webApp_design" id="wd"><field name="FOLDER_BTN">demo</field></block>'
        '</xml>'
    )
    first = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "demo"))
    second = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "demo"))
    assert "index.html" in first["files_written"]
    assert "index.html" in second["files_skipped"]


def test_synthesize_aiagent_writes_env_and_config(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="aiAgent_design" id="ad"><field name="FOLDER_BTN">agent1</field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "agent1"))
    assert "config.json" in out["files_written"]
    assert "env.js" in out["files_written"]


def test_synthesize_aimodel_metadata_stub(tmp_path):
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<block type="aiModel_design" id="am"><field name="FOLDER_BTN">m1</field></block>'
        '</xml>'
    )
    out = auth.synthesize_agent_folder(body, target_dir=str(tmp_path / "m1"))
    assert "metadata.json" in out["files_written"]
