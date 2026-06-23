"""Live-control / webApp / gamepad checks: 29, 30, 33, 34, 35, 36, 37, 38."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import all_blocks, block_fields, block_id, block_type, blocks_of_type, finding, strip_ns


def _receive_var_names(ctx: ValidationContext) -> List[str]:
    out = []
    for b in blocks_of_type(ctx, "webApp_receive"):
        f = block_fields(b)
        name = f.get("VAR") or f.get("NAME") or ""
        out.append(name)
    return out


def _send_var_names(ctx: ValidationContext) -> List[str]:
    out = []
    for b in blocks_of_type(ctx, "webApp_send"):
        f = block_fields(b)
        name = f.get("VAR") or f.get("NAME") or ""
        out.append(name)
    return out


def check_webapp_receive_overcap(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #33 — REMOTE_SLIDER_NUM=3 (firmware-api §0xEE01)."""
    names = _receive_var_names(ctx)
    if len(names) > 3:
        return [
            finding(
                "webapp_receive_overcap",
                message=f"{len(names)} webApp_receive blocks — slot cap is 3 (REMOTE_SLIDER_NUM=3).",
                receive_count=len(names),
            )
        ]
    return []


def _all_referenced_var_names(ctx: ValidationContext) -> set:
    refs: set = set()
    name_by_id = ctx.variables
    for b in all_blocks(ctx):
        t = block_type(b)
        if t in {"variables_get", "variables_set", "math_change"}:
            for c in b:
                if strip_ns(c.tag) == "field" and (c.get("name") or "") == "VAR":
                    vid = c.get("id") or ""
                    name = name_by_id.get(vid, (c.text or "").strip())
                    if name:
                        refs.add(name)
    return refs


def check_webapp_orphan_send(ctx: ValidationContext) -> List[ValidationFinding]:
    refs = _all_referenced_var_names(ctx)
    out = []
    for b in blocks_of_type(ctx, "webApp_send"):
        f = block_fields(b)
        name = f.get("VAR") or f.get("NAME") or ""
        # webApp_send "sends" a variable — the value should be set somewhere.
        if name and name not in refs:
            out.append(
                finding(
                    "webapp_orphan_send",
                    message=f"`webApp_send` for '{name}' but variable never set/read elsewhere.",
                    block_id_=block_id(b),
                    variable=name,
                )
            )
    return out


def check_webapp_orphan_receive(ctx: ValidationContext) -> List[ValidationFinding]:
    refs = _all_referenced_var_names(ctx)
    out = []
    for b in blocks_of_type(ctx, "webApp_receive"):
        f = block_fields(b)
        name = f.get("VAR") or f.get("NAME") or ""
        if name and name not in refs:
            out.append(
                finding(
                    "webapp_orphan_receive",
                    message=f"`webApp_receive` for '{name}' but variable never read.",
                    block_id_=block_id(b),
                    variable=name,
                )
            )
    return out


def check_webapp_slot_drift_warning(ctx: ValidationContext) -> List[ValidationFinding]:
    prev = ctx.options.previous_receive_order
    if not prev:
        return []
    current = _receive_var_names(ctx)
    if prev != current:
        return [
            finding(
                "webapp_slot_drift_warning",
                message=f"webApp_receive order changed: {prev} -> {current}",
                previous=prev,
                current=current,
            )
        ]
    return []


def check_live_control_no_webapp_blocks(ctx: ValidationContext) -> List[ValidationFinding]:
    has_any_webapp = any(t.startswith("webApp_") for t in ctx.blocks_by_type)
    if not has_any_webapp:
        return [
            finding(
                "live_control_no_webapp_blocks",
                message="No `webApp_*` blocks present.",
            )
        ]
    return []


def check_webapp_gamepad_collision(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #29 — warn level: GamepadSliderInput + webApp_receive."""
    has_slider = "GamepadSliderInput" in ctx.blocks_by_type
    has_recv = "webApp_receive" in ctx.blocks_by_type
    if has_slider and has_recv:
        return [
            finding(
                "webapp_gamepad_collision",
                message="Both GamepadSliderInput and webApp_receive present — pick one input channel.",
            )
        ]
    return []


def check_webapp_gamepad_runtime_conflict(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #30 — error level: any webApp_* + any Gamepad* block."""
    has_webapp = any(t.startswith("webApp_") for t in ctx.blocks_by_type)
    has_gamepad = any(t.startswith("Gamepad") or "amepad" in t for t in ctx.blocks_by_type)
    if has_webapp and has_gamepad:
        return [
            finding(
                "webapp_gamepad_runtime_conflict",
                message="webApp_* and Gamepad* blocks race on BLE char 0xEE01 — remove one family.",
            )
        ]
    return []


def check_legacy_profile_a_only(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #38 — only legacy Profile A bridge symbols used."""
    # Heuristic: presence of legacy gamepad/profile-A symbols and zero webApp_* blocks.
    has_legacy = any(t in {"GamepadSliderInput", "isGamepadButtonClicked", "isGamepadButtonPressing"}
                     for t in ctx.blocks_by_type)
    has_webapp = any(t.startswith("webApp_") for t in ctx.blocks_by_type)
    if has_legacy and not has_webapp:
        return [
            finding(
                "legacy_profile_a_only",
                message="Only legacy Profile A bridge symbols are used — consider migrating to webApp_*.",
            )
        ]
    return []
