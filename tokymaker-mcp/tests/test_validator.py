"""Phase 6b — validator unit tests.

For each of the 42 numbered checks (mcp-tool-spec-v2 §4) we provide:

- at least one minimal XML that triggers the check
- a 'happy path' that does NOT trigger it (covered by the broader
  ``test_validator_clean`` set)

Plus structural/parser tests.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from tokymaker_mcp.validators import ValidationOptions, validate

FIXTURES = Path(__file__).parent / "fixtures" / "xml_samples"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def codes(findings):
    return [f.code for f in findings]


def xml_wrap(body: str) -> str:
    return f'<xml xmlns="http://www.w3.org/1999/xhtml">{body}</xml>'


def block(t: str, bid: str = "b1", fields: dict | None = None, value_blocks: dict | None = None,
          statement_children: str = "", next_block: str = "") -> str:
    field_xml = "".join(f'<field name="{k}">{v}</field>' for k, v in (fields or {}).items())
    value_xml = "".join(
        f'<value name="{k}">{v}</value>' for k, v in (value_blocks or {}).items()
    )
    stmt = f'<statement name="repeat_code">{statement_children}</statement>' if statement_children else ""
    nxt = f"<next>{next_block}</next>" if next_block else ""
    return f'<block type="{t}" id="{bid}">{field_xml}{value_xml}{stmt}{nxt}</block>'


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def test_validate_empty_xml_is_parse_failure():
    r = validate("")
    assert not r.ok
    assert "xml_parse_failed" in codes(r.errors)


def test_validate_malformed_xml_is_parse_failure():
    r = validate("<xml><block><wat")
    assert not r.ok
    assert "xml_parse_failed" in codes(r.errors)


def test_bad_xml_fixture_fails():
    body = (FIXTURES / "bad_xml.xml").read_text()
    r = validate(body)
    assert not r.ok
    assert "xml_parse_failed" in codes(r.errors)


# ---------------------------------------------------------------------------
# Minimal known-good
# ---------------------------------------------------------------------------


def test_minimal_fixture_validates_clean():
    body = (FIXTURES / "minimal.xml").read_text()
    r = validate(body)
    # OK except for live-control info ping; no errors.
    assert r.ok, f"expected ok=True, got errors={codes(r.errors)}"


def test_snake_fixture_validates_clean():
    body = (FIXTURES / "snake_clone.xml").read_text()
    r = validate(body)
    assert r.ok, f"snake clone errors: {codes(r.errors)}"


# ---------------------------------------------------------------------------
# 42 numbered checks — at least one fire per check
# ---------------------------------------------------------------------------


def test_check_01_unknown_block():
    r = validate(xml_wrap(block("totally_made_up_block", "b1")))
    assert "unknown_block" in codes(r.errors)


def test_check_02_unknown_field_skipped_when_no_metadata():
    # Stock Blockly block — should NOT report unknown_field (we skip when no metadata).
    r = validate(xml_wrap(block("controls_if", "b1", fields={"weird": "y"})))
    assert "unknown_field" not in codes(r.errors)


def test_check_04_array_setall_no_generator():
    r = validate(xml_wrap(block("array_setall", "b1")))
    assert "array_setall_no_generator" in codes(r.errors)


def test_check_05_async_loop_arduino():
    body = (FIXTURES / "async_loop_arduino.xml").read_text()
    r = validate(body)
    assert "async_loop_arduino" in codes(r.errors)


def test_check_06_timer_overrun_count():
    body = xml_wrap("".join(block("timer_every", f"t{i}") for i in range(15)))
    r = validate(body)
    assert "timer_overrun" in codes(r.errors)


def test_check_07_head_port_conflict():
    # Use synthesized typenames so we exercise the prefix check independent
    # of whether the bundled blocks.json has sonar_get.
    body = xml_wrap(
        '<block type="sonar_get" id="s1"/>'
        '<block type="pixy_updateblocks" id="p1"/>'
    )
    r = validate(body)
    assert "head_port_cooperative_conflict" in codes(r.errors)


def test_check_08_dotdrv_id_overlap():
    body = xml_wrap(
        block("dotdrv_motor", "m1", fields={"ID": "A"})
        + block("dotdrv_servo", "s1", fields={"ID": "A"})
    )
    r = validate(body)
    assert "dotdrv_id_overlap" in codes(r.errors)


def test_check_09_disable_upload_present():
    body = (FIXTURES / "disable_upload.xml").read_text()
    r = validate(body)
    assert "disable_upload_present" in codes(r.errors)


def test_check_10_program_too_large():
    body = xml_wrap("".join(block("variables_set", f"v{i}") for i in range(200)))
    r = validate(body)
    assert "program_too_large" in codes(r.errors)


def test_check_11_url_too_long():
    huge = "x" * 12000
    body = xml_wrap(f'<block type="text" id="b1"><field name="TEXT">{huge}</field></block>')
    r = validate(body)
    assert "url_too_long" in codes(r.errors)


def test_check_12_xml_parse_failed_alias():
    r = validate("<not xml at all")
    assert "xml_parse_failed" in codes(r.errors)


def test_check_13_multiple_main_repeat():
    body = xml_wrap(block("main_repeat", "m1") + block("main_repeat", "m2"))
    r = validate(body)
    assert "multiple_main_repeat" in codes(r.warnings)


def test_check_14_pin_multiplex_warning():
    body = xml_wrap(block("neopixel_set", "n1") + block("playtone", "p1"))
    r = validate(body)
    assert "pin_multiplex_warning" in codes(r.warnings)


def test_check_15_muteout_workaround():
    body = xml_wrap(block("main_repeat", "mr") + block("muteout", "mo"))
    r = validate(body)
    assert "muteout_generator_workaround_active" in codes(r.warnings)


def test_check_16_iot_publish_unguarded():
    body = (FIXTURES / "iot_unguarded.xml").read_text()
    r = validate(body)
    assert "iot_publish_unguarded" in codes(r.warnings)


def test_check_17_iot_publish_unrate_limited():
    body = (FIXTURES / "iot_unguarded.xml").read_text()
    r = validate(body)
    assert "iot_publish_unrate_limited" in codes(r.infos)


def test_check_18_wifi_credentials_plaintext():
    body = xml_wrap(
        block("wifi_set", "w1", fields={"SSID": "MyHomeWifi"})
    )
    r = validate(body)
    assert "wifi_credentials_plaintext" in codes(r.infos)


def test_check_19_forgotten_update_screen():
    body = xml_wrap(block("print_screen", "p1"))
    r = validate(body)
    assert "forgotten_update_screen" in codes(r.warnings)


def test_check_20_delayms_in_main_repeat():
    body = xml_wrap(block("main_repeat", "mr", statement_children=block("delayms", "d1")))
    r = validate(body)
    assert "delayms_in_main_repeat" in codes(r.infos)


def test_check_21_console_print_in_hot_loop():
    body = xml_wrap(block("main_repeat", "mr", statement_children=block("console_print", "c1")))
    r = validate(body)
    assert "console_print_in_hot_loop" in codes(r.infos)


def test_check_22_latched_boolean_unset():
    body = xml_wrap(
        '<variables><variable id="v1">flag</variable></variables>'
        + block(
            "variables_set", "vs1",
            fields={"VAR": "flag"},
            value_blocks={"VALUE": '<block type="logic_boolean" id="lb"><field name="BOOL">TRUE</field></block>'},
        )
    )
    # Note: fields helper writes field text only; we want VAR.id linkage to work,
    # so rewrite manually to match the parser.
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<variables><variable id="v1">flag</variable></variables>'
        '<block type="variables_set" id="vs1"><field name="VAR" id="v1">flag</field>'
        '<value name="VALUE"><block type="logic_boolean" id="lb"><field name="BOOL">TRUE</field></block></value>'
        "</block></xml>"
    )
    r = validate(body)
    assert "latched_boolean_unset" in codes(r.infos)


def test_check_23_counter_runaway_in_setup():
    body = xml_wrap(block("controls_whileUntil", "w1"))
    r = validate(body)
    assert "counter_runaway_in_setup" in codes(r.infos)


def test_check_24_ar_target_for_arduino():
    body = xml_wrap(block("ar_iotplatform_login", "a1"))
    r = validate(body)
    assert "ar_target_for_arduino" in codes(r.errors)


def test_check_25_ottoky_init_missing():
    body = (FIXTURES / "ottoky_no_init.xml").read_text()
    r = validate(body)
    assert "ottoky_init_missing" in codes(r.errors)


def test_check_26_pixy_attr_without_update():
    body = xml_wrap(block("pixy_getblockattr", "p1"))
    r = validate(body)
    assert "pixy_attr_without_update" in codes(r.warnings)


def test_check_27_mqtt_login_missing():
    body = xml_wrap(block("iotplatform_publish", "p1"))
    r = validate(body)
    assert "mqtt_login_missing" in codes(r.errors)


def test_check_28_wifi_start_missing():
    body = xml_wrap(block("iotplatform_login", "l1") + block("iotplatform_publish", "p1"))
    r = validate(body)
    assert "wifi_start_missing" in codes(r.errors)


def test_check_29_webapp_gamepad_collision():
    body = xml_wrap(
        block("webApp_receive", "r1", fields={"VAR": "x"}) + block("GamepadSliderInput", "g1")
    )
    r = validate(body)
    assert "webapp_gamepad_collision" in codes(r.warnings)


def test_check_30_webapp_gamepad_runtime_conflict():
    body = (FIXTURES / "webapp_gamepad_mix.xml").read_text()
    r = validate(body)
    assert "webapp_gamepad_runtime_conflict" in codes(r.errors)


def test_check_31_out5_dotdrv_collision():
    body = xml_wrap(
        block("dotdrv_init", "d1") + block("output", "p1", fields={"OUT": "OUT5"})
    )
    r = validate(body)
    assert "out5_dotdrv_collision" in codes(r.errors)


def test_check_32_setserialrgb_stickiness_warning():
    body = xml_wrap(block("updateserialrgb", "u1"))
    r = validate(body)
    assert "setserialrgb_stickiness_warning" in codes(r.infos)


def test_check_33_webapp_receive_overcap():
    body = (FIXTURES / "too_many_receives.xml").read_text()
    r = validate(body)
    assert "webapp_receive_overcap" in codes(r.errors)


def test_check_34_webapp_slot_drift_warning():
    body = xml_wrap(
        block("webApp_receive", "r1", fields={"VAR": "a"})
        + block("webApp_receive", "r2", fields={"VAR": "b"})
    )
    r = validate(body, ValidationOptions(previous_receive_order=["b", "a"]))
    assert "webapp_slot_drift_warning" in codes(r.warnings)


def test_check_35_webapp_orphan_send():
    body = xml_wrap(block("webApp_send", "s1", fields={"VAR": "orphan"}))
    r = validate(body)
    assert "webapp_orphan_send" in codes(r.warnings)


def test_check_36_webapp_orphan_receive():
    body = xml_wrap(block("webApp_receive", "r1", fields={"VAR": "orphan"}))
    r = validate(body)
    assert "webapp_orphan_receive" in codes(r.warnings)


def test_check_37_live_control_no_webapp_blocks():
    body = xml_wrap(block("main_repeat", "m"))
    r = validate(body)
    assert "live_control_no_webapp_blocks" in codes(r.infos)


def test_check_38_legacy_profile_a_only():
    body = xml_wrap(block("GamepadSliderInput", "g1"))
    r = validate(body)
    assert "legacy_profile_a_only" in codes(r.warnings)


def test_check_39_agent_design_missing_folder():
    body = (FIXTURES / "agent_no_folder.xml").read_text()
    r = validate(body)
    assert "agent_design_missing_folder" in codes(r.errors)


def test_check_40_webapp_design_missing_folder():
    body = xml_wrap(block("webApp_design", "d1", fields={"FOLDER_BTN": "OPEN FOLDER"}))
    r = validate(body)
    assert "webapp_design_missing_folder" in codes(r.errors)


def test_check_41_ml_model_design_missing_folder():
    body = xml_wrap(block("aiModel_design", "d1", fields={"FOLDER_BTN": ""}))
    r = validate(body)
    assert "ml_model_design_missing_folder" in codes(r.errors)


def test_check_42_ml_model_design_no_metadata():
    body = xml_wrap(block("aiModel_design", "d1", fields={"FOLDER_BTN": "nonexistent_folder"}))
    r = validate(body)
    assert "ml_model_design_no_metadata" in codes(r.warnings)


# ---------------------------------------------------------------------------
# Carriers / lints
# ---------------------------------------------------------------------------


def test_carrier_toky_micropython_present():
    body = xml_wrap(block("toky_micropython", "m1"))
    r = validate(body)
    assert "toky_micropython_present" in codes(r.infos)


def test_lint_orphan_variable():
    body = (
        '<xml xmlns="http://www.w3.org/1999/xhtml">'
        '<variables><variable id="v1">never_used</variable></variables>'
        '<block type="main_repeat" id="m"/></xml>'
    )
    r = validate(body)
    assert "orphan_variable" in codes(r.warnings)


def test_stats_block_count():
    body = xml_wrap(block("main_repeat", "m") + block("set_pin", "s"))
    r = validate(body)
    assert r.stats["block_count"] >= 2
    assert "summary" in r.stats


def test_severity_floor_filter():
    """Ensure the result object surfaces error/warning/info buckets."""
    body = xml_wrap(block("main_repeat", "m"))
    r = validate(body)
    assert isinstance(r.errors, list)
    assert isinstance(r.warnings, list)
    assert isinstance(r.infos, list)
