"""Static metadata for all 42 numbered validator checks + info lints.

Single source of truth for ``code``, ``severity`` and the canonical fix
hint. Anchored to mcp-tool-spec-v2.md §4 (see audit dated 2026).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class CheckMeta:
    code: str
    severity: str  # "error" | "warning" | "info"
    spec_ref: str
    fix_hint: str


# The 42 numbered checks (spec §4 table rows 1..42).
NUMBERED: Dict[str, CheckMeta] = {
    "unknown_block": CheckMeta(
        "unknown_block", "error", "v2 §4 #1",
        "Replace with a valid block id (use `list_blocks` to search).",
    ),
    "unknown_field": CheckMeta(
        "unknown_field", "error", "v2 §4 #2",
        "Remove or rename the field to one declared on the block.",
    ),
    "unknown_value_input": CheckMeta(
        "unknown_value_input", "error", "v2 §4 #3",
        "Remove or rename the value input to one declared on the block.",
    ),
    "array_setall_no_generator": CheckMeta(
        "array_setall_no_generator", "error", "v2 §4 #4",
        "Initialize array elements one-by-one with `array_setvalue`.",
    ),
    "async_loop_arduino": CheckMeta(
        "async_loop_arduino", "error", "v2 §4 #5",
        "Replace `async_loop` with `main_repeat` for the Arduino target.",
    ),
    "timer_overrun": CheckMeta(
        "timer_overrun", "error", "v2 §4 #6",
        "Reduce timer_every count to ≤14 (ids 0/1 reserved for Ottoky).",
    ),
    "head_port_cooperative_conflict": CheckMeta(
        "head_port_cooperative_conflict", "error", "v2 §4 #7 + hardware-map §15",
        "Pick either sonar OR Pixy — both use the head port.",
    ),
    "dotdrv_id_overlap": CheckMeta(
        "dotdrv_id_overlap", "error", "v2 §4 #8",
        "Give each dotDrv child a distinct id.",
    ),
    "disable_upload_present": CheckMeta(
        "disable_upload_present", "error", "v2 §4 #9",
        "Confirm with user; pass `confirm_lockout: true` to compile.",
    ),
    "program_too_large": CheckMeta(
        "program_too_large", "error", "v2 §4 #10",
        "Reduce block count or factor into procedures.",
    ),
    "url_too_long": CheckMeta(
        "url_too_long", "error", "v2 §4 #11",
        "Reduce code size — `/sendCode` URL approaches the 8 KB cap.",
    ),
    "xml_parse_failed": CheckMeta(
        "xml_parse_failed", "error", "v2 §4 #12",
        "Fix XML syntax before validating further.",
    ),
    "multiple_main_repeat": CheckMeta(
        "multiple_main_repeat", "warning", "v2 §4 #13",
        "Consolidate into a single top-level main_repeat.",
    ),
    "pin_multiplex_warning": CheckMeta(
        "pin_multiplex_warning", "warning", "v2 §4 #14 + hardware-map §15",
        "OUT1/GPIO23 used as NeoPixel AND tone — acknowledge tradeoff.",
    ),
    "muteout_generator_workaround_active": CheckMeta(
        "muteout_generator_workaround_active", "warning", "v2 §4 #15",
        "`muteout` is known to leave artefacts; verify generated code.",
    ),
    "iot_publish_unguarded": CheckMeta(
        "iot_publish_unguarded", "warning", "v2 §4 #16",
        "Wrap `iotplatform_publish` inside an `iot_isconnected` if-guard.",
    ),
    "iot_publish_unrate_limited": CheckMeta(
        "iot_publish_unrate_limited", "info", "v2 §4 #17",
        "Wrap publishes in a `timer_every >= 1000 ms` to avoid Adafruit throttling.",
    ),
    "wifi_credentials_plaintext": CheckMeta(
        "wifi_credentials_plaintext", "info", "v2 §4 #18",
        "Non-placeholder SSID/password in XML — warn user before sharing.",
    ),
    "forgotten_update_screen": CheckMeta(
        "forgotten_update_screen", "warning", "v2 §4 #19",
        "Add `update_screen` after drawing primitives to flush the OLED.",
    ),
    "delayms_in_main_repeat": CheckMeta(
        "delayms_in_main_repeat", "info", "v2 §4 #20",
        "Prefer `wait_*` / `timer_every` over blocking `delayms` inside main_repeat.",
    ),
    "console_print_in_hot_loop": CheckMeta(
        "console_print_in_hot_loop", "info", "v2 §4 #21",
        "Rate-limit `console_print` inside main_repeat.",
    ),
    "latched_boolean_unset": CheckMeta(
        "latched_boolean_unset", "info", "v2 §4 #22",
        "A boolean var set true is never cleared — review state machine.",
    ),
    "counter_runaway_in_setup": CheckMeta(
        "counter_runaway_in_setup", "info", "v2 §4 #23",
        "Unbounded loop in setup — give it a guard.",
    ),
    "ar_target_for_arduino": CheckMeta(
        "ar_target_for_arduino", "error", "v2 §4 #24",
        "AR blocks require the AR target — switch or remove them.",
    ),
    "ottoky_init_missing": CheckMeta(
        "ottoky_init_missing", "error", "v2 §4 #25",
        "Add an `ottoky_init` block before any `ottoky_*` call.",
    ),
    "pixy_attr_without_update": CheckMeta(
        "pixy_attr_without_update", "warning", "v2 §4 #26",
        "Call `pixy_updateblocks` before `pixy_getblockattr`.",
    ),
    "mqtt_login_missing": CheckMeta(
        "mqtt_login_missing", "error", "v2 §4 #27",
        "Add `iotplatform_login` before publishing.",
    ),
    "wifi_start_missing": CheckMeta(
        "wifi_start_missing", "error", "v2 §4 #28",
        "Add a `wifi_set` block before `iotplatform_login`.",
    ),
    "webapp_gamepad_collision": CheckMeta(
        "webapp_gamepad_collision", "warning", "v2 §4 #29",
        "Pick one input channel: webApp OR Gamepad slider.",
    ),
    "webapp_gamepad_runtime_conflict": CheckMeta(
        "webapp_gamepad_runtime_conflict", "error", "v2 §4 #30 + §1.10",
        "Remove ALL webApp_* or ALL Gamepad* — they race on BLE char 0xEE01.",
    ),
    "out5_dotdrv_collision": CheckMeta(
        "out5_dotdrv_collision", "error", "v2 §4 #31",
        "Drop the direct OUT5 use; let dotDrv own the pin.",
    ),
    "setserialrgb_stickiness_warning": CheckMeta(
        "setserialrgb_stickiness_warning", "info", "v2 §4 #32",
        "`updateserialrgb` is sticky — acknowledge manual-flush semantics.",
    ),
    "webapp_receive_overcap": CheckMeta(
        "webapp_receive_overcap", "error", "v2 §4 #33 + firmware-api §REMOTE_SLIDER_NUM",
        "Maximum 3 `webApp_receive` blocks (slot cap REMOTE_SLIDER_NUM=3).",
    ),
    "webapp_slot_drift_warning": CheckMeta(
        "webapp_slot_drift_warning", "warning", "v2 §4 #34",
        "Slot order changed vs previous version — confirm new mapping.",
    ),
    "webapp_orphan_send": CheckMeta(
        "webapp_orphan_send", "warning", "v2 §4 #35",
        "`webApp_send` variable never read elsewhere — wire or remove.",
    ),
    "webapp_orphan_receive": CheckMeta(
        "webapp_orphan_receive", "warning", "v2 §4 #36",
        "`webApp_receive` variable never used elsewhere — wire or remove.",
    ),
    "live_control_no_webapp_blocks": CheckMeta(
        "live_control_no_webapp_blocks", "info", "v2 §4 #37",
        "Program has no `webApp_*` blocks — add scaffold for live control.",
    ),
    "legacy_profile_a_only": CheckMeta(
        "legacy_profile_a_only", "warning", "v2 §4 #38",
        "Only legacy Profile A bridge symbols used — migrate to webApp_*.",
    ),
    "agent_design_missing_folder": CheckMeta(
        "agent_design_missing_folder", "error", "v2 §4 #39 + authoring-spec §4",
        "Click OPEN FOLDER in the editor and re-export; FOLDER_BTN is empty.",
    ),
    "webapp_design_missing_folder": CheckMeta(
        "webapp_design_missing_folder", "error", "v2 §4 #40 + authoring-spec §4",
        "Click OPEN FOLDER in the editor and re-export; FOLDER_BTN is empty.",
    ),
    "ml_model_design_missing_folder": CheckMeta(
        "ml_model_design_missing_folder", "error", "v2 §4 #41 + authoring-spec §4",
        "Click OPEN FOLDER in the editor and re-export; FOLDER_BTN is empty.",
    ),
    "ml_model_design_no_metadata": CheckMeta(
        "ml_model_design_no_metadata", "warning", "v2 §4 #42",
        "Complete a Teachable Machine training session and save metadata.json.",
    ),
    # Phase 6g — XML field/value-shape checks (bugs caught in real-user testing).
    "param_field_used_as_value": CheckMeta(
        "param_field_used_as_value", "error", "v2 §4 #43",
        "Use <field name=\"{param}\">{value}</field> for dropdown/literal params.",
    ),
    "param_value_used_as_field": CheckMeta(
        "param_value_used_as_field", "error", "v2 §4 #44",
        "Wrap with <value name=\"{param}\"><block type=\"math_number\"><field name=\"NUM\">{raw_value}</field></block></value> "
        "(for numbers) or <block type=\"text\"><field name=\"TEXT\">...</field></block> (for strings).",
    ),
    "value_missing_child_block": CheckMeta(
        "value_missing_child_block", "error", "v2 §4 #45",
        "Wrap with the appropriate block type per the param's data type "
        "(Number → math_number, String → text, variable → variables_get).",
    ),
}

# Info-only carrier codes (not in the 42 but emitted by the validator).
INFO_CARRIERS: Dict[str, CheckMeta] = {
    "toky_micropython_present": CheckMeta(
        "toky_micropython_present", "info", "v2 §4 (carrier)",
        "Program contains `toky_micropython` — downstream checks are best-effort.",
    ),
    "orphan_variable": CheckMeta(
        "orphan_variable", "warning", "v2 §4 (lint)",
        "Variable declared but never referenced.",
    ),
    "orphan_block": CheckMeta(
        "orphan_block", "warning", "v2 §4 (lint)",
        "Block subtree unconnected to any root.",
    ),
    "large_program_hint": CheckMeta(
        "large_program_hint", "info", "v2 §4 (lint)",
        "block_count > 300 — consider procedure_decomposition.",
    ),
    "monolithic_large_program": CheckMeta(
        "monolithic_large_program", "warning", "v2 §4 (lint)",
        ">1500 blocks without ≥5 procedures — decompose.",
    ),
    # Schema-driven field/value validation, sourced from blocks.json (the block
    # dictionary derived from the Blockly block definitions + the program
    # corpus). Catches the class of "compiles locally, 400s in the cloud"
    # field-value mistakes (e.g. text size `small` instead of `1`). Warning
    # level so a stale/lossy schema entry can never wrongly block a compile.
    "field_value_invalid": CheckMeta(
        "field_value_invalid", "warning", "schema (blocks.json dropdown)",
        "Use one of the block's allowed dropdown values (see `get_block`).",
    ),
    "value_out_of_range": CheckMeta(
        "value_out_of_range", "info", "schema (blocks.json range)",
        "Numeric literal is outside the block's documented range.",
    ),
}

ALL_META: Dict[str, CheckMeta] = {**NUMBERED, **INFO_CARRIERS}
