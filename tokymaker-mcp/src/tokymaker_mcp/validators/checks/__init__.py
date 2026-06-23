"""Registry of validator check functions.

The order is incidental — :func:`tokymaker_mcp.validators.xml_validator.validate`
runs them all and aggregates findings. Each check is a pure function
``(ctx) -> list[ValidationFinding]``.
"""

from __future__ import annotations

from typing import Callable, List

from ..xml_validator import ValidationContext, ValidationFinding
from . import (
    agent_design,
    block_existence,
    compile_safety,
    credentials,
    live_control,
    micropython,
    quality,
    resources,
    structure,
    xml_shape,
)

CheckFn = Callable[[ValidationContext], List[ValidationFinding]]

REGISTRY: List[CheckFn] = [
    # Existence / structural sanity first.
    block_existence.check_unknown_block,
    block_existence.check_unknown_field,
    block_existence.check_unknown_value_input,
    # Schema-driven field/value validity (sourced from blocks.json).
    block_existence.check_field_value_invalid,
    block_existence.check_value_out_of_range,
    # XML field/value-shape (Phase 6g — bugs caught in live testing).
    xml_shape.check_param_field_used_as_value,
    xml_shape.check_param_value_used_as_field,
    xml_shape.check_value_missing_child_block,
    structure.check_multiple_main_repeat,
    structure.check_orphan_blocks,
    structure.check_orphan_variables,
    # Compile-safety.
    compile_safety.check_array_setall_no_generator,
    compile_safety.check_async_loop_arduino,
    compile_safety.check_program_too_large,
    compile_safety.check_url_too_long,
    compile_safety.check_disable_upload_present,
    compile_safety.check_ar_target_for_arduino,
    # Resources.
    resources.check_timer_overrun,
    resources.check_head_port_cooperative_conflict,
    resources.check_dotdrv_id_overlap,
    resources.check_pin_multiplex_warning,
    resources.check_out5_dotdrv_collision,
    resources.check_muteout_generator_workaround_active,
    resources.check_forgotten_update_screen,
    resources.check_ottoky_init_missing,
    resources.check_pixy_attr_without_update,
    resources.check_mqtt_login_missing,
    resources.check_wifi_start_missing,
    resources.check_iot_publish_unguarded,
    resources.check_iot_publish_unrate_limited,
    resources.check_setserialrgb_stickiness_warning,
    # Live-control.
    live_control.check_webapp_receive_overcap,
    live_control.check_webapp_orphan_send,
    live_control.check_webapp_orphan_receive,
    live_control.check_webapp_slot_drift_warning,
    live_control.check_live_control_no_webapp_blocks,
    live_control.check_webapp_gamepad_collision,
    live_control.check_webapp_gamepad_runtime_conflict,
    live_control.check_legacy_profile_a_only,
    # Agent / design.
    agent_design.check_agent_design_missing_folder,
    agent_design.check_webapp_design_missing_folder,
    agent_design.check_ml_model_design_missing_folder,
    agent_design.check_ml_model_design_no_metadata,
    # Credentials / privacy.
    credentials.check_wifi_credentials_plaintext,
    # MicroPython carrier.
    micropython.check_toky_micropython_present,
    # Quality lints.
    quality.check_delayms_in_main_repeat,
    quality.check_console_print_in_hot_loop,
    quality.check_latched_boolean_unset,
    quality.check_counter_runaway_in_setup,
    quality.check_large_program_hint,
    quality.check_monolithic_large_program,
]
