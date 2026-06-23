"""Resource & hardware checks: 6, 7, 8, 14, 15, 16, 17, 19, 25, 26, 27, 28, 31, 32."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import (
    all_blocks,
    block_fields,
    block_id,
    block_type,
    blocks_of_type,
    finding,
    is_inside_type,
)


# 6
def check_timer_overrun(ctx: ValidationContext) -> List[ValidationFinding]:
    """Cap: ≤14 user timer_every (hardware-map §4 — timer ids 0/1 reserved for Ottoky)."""
    timers = blocks_of_type(ctx, "timer_every")
    if len(timers) > 14:
        return [
            finding(
                "timer_overrun",
                message=f"{len(timers)} timer_every blocks (>14 cap).",
                timer_count=len(timers),
            )
        ]
    # Also catch explicit id=0 or id=1 outside an ottoky context.
    has_ottoky = bool(blocks_of_type(ctx, "ottoky_init"))
    if has_ottoky:
        return []
    out = []
    for t in timers:
        f = block_fields(t)
        # Tokymaker timer_every params are usually MS/HEX — try a few names
        tid = f.get("ID") or f.get("INDEX") or ""
        if tid in {"0", "1"}:
            out.append(
                finding(
                    "timer_overrun",
                    message=f"timer_every uses reserved id={tid} (Ottoky-only).",
                    block_id_=block_id(t),
                )
            )
    return out


# 7
def check_head_port_cooperative_conflict(ctx: ValidationContext) -> List[ValidationFinding]:
    """Sonar + Pixy share the head port (hardware-map §15)."""
    has_sonar = any(t.startswith("sonar") or t.startswith("ultrasonic") for t in ctx.blocks_by_type)
    has_pixy = any(t.startswith("pixy") for t in ctx.blocks_by_type)
    if has_sonar and has_pixy:
        return [
            finding(
                "head_port_cooperative_conflict",
                message="Sonar and Pixy both target the head port — pick one.",
            )
        ]
    return []


# 8
def check_dotdrv_id_overlap(ctx: ValidationContext) -> List[ValidationFinding]:
    """Same dotDrv id used as both motor and servo child."""
    motor_ids: set[str] = set()
    servo_ids: set[str] = set()
    for b in all_blocks(ctx):
        t = block_type(b)
        if not t.startswith("dotdrv"):
            continue
        f = block_fields(b)
        did = f.get("ID") or f.get("DOT_ID") or ""
        if "motor" in t:
            motor_ids.add(did)
        elif "servo" in t:
            servo_ids.add(did)
    overlap = motor_ids & servo_ids - {""}
    if overlap:
        return [
            finding(
                "dotdrv_id_overlap",
                message=f"dotDrv id(s) used as both motor and servo: {sorted(overlap)}",
                ids=sorted(overlap),
            )
        ]
    return []


# 14
def check_pin_multiplex_warning(ctx: ValidationContext) -> List[ValidationFinding]:
    """OUT1 (GPIO 23) used as both NeoPixel target and audio/tone target."""
    has_neopixel = any("neopixel" in t.lower() for t in ctx.blocks_by_type)
    has_tone = any(t in {"tone", "playtone", "muteout"} or "audio" in t.lower()
                   for t in ctx.blocks_by_type)
    # Heuristic — without pin attributes we can only warn if both families coexist.
    if has_neopixel and has_tone:
        return [
            finding(
                "pin_multiplex_warning",
                message="NeoPixel and audio/tone blocks coexist — OUT1 may be multiplexed.",
            )
        ]
    return []


# 15
def check_muteout_generator_workaround_active(ctx: ValidationContext) -> List[ValidationFinding]:
    if blocks_of_type(ctx, "muteout"):
        return [
            finding(
                "muteout_generator_workaround_active",
                message="`muteout` triggers a known generator workaround — verify generated C++.",
            )
        ]
    return []


# 16
def check_iot_publish_unguarded(ctx: ValidationContext) -> List[ValidationFinding]:
    out = []
    for b in blocks_of_type(ctx, "iotplatform_publish"):
        if not is_inside_type(ctx, b, "iot_isconnected") and not is_inside_type(
            ctx, b, "controls_if"
        ):
            out.append(
                finding(
                    "iot_publish_unguarded",
                    message="`iotplatform_publish` is not wrapped in an `iot_isconnected` guard.",
                    block_id_=block_id(b),
                )
            )
    return out


# 17
def check_iot_publish_unrate_limited(ctx: ValidationContext) -> List[ValidationFinding]:
    out = []
    for b in blocks_of_type(ctx, "iotplatform_publish"):
        if not is_inside_type(ctx, b, "timer_every"):
            out.append(
                finding(
                    "iot_publish_unrate_limited",
                    message="`iotplatform_publish` is not wrapped in a `timer_every` — Adafruit may throttle.",
                    block_id_=block_id(b),
                )
            )
    return out


# 19
def check_forgotten_update_screen(ctx: ValidationContext) -> List[ValidationFinding]:
    """Any screen-draw block but no `update_screen`."""
    DRAW = {"print_screen", "draw_pixel", "draw_line", "draw_rect", "draw_circle", "draw_bitmap"}
    has_draw = any(t in DRAW or t.startswith("draw_") for t in ctx.blocks_by_type)
    has_update = "update_screen" in ctx.blocks_by_type
    if has_draw and not has_update:
        return [
            finding(
                "forgotten_update_screen",
                message="Screen draw blocks present but no `update_screen` flush.",
            )
        ]
    return []


# 25
def check_ottoky_init_missing(ctx: ValidationContext) -> List[ValidationFinding]:
    ottoky_uses = [
        b for b in ctx.all_block_elems
        if block_type(b).startswith("ottoky_") and block_type(b) != "ottoky_init"
    ]
    if ottoky_uses and not blocks_of_type(ctx, "ottoky_init"):
        out = []
        for b in ottoky_uses:
            out.append(
                finding(
                    "ottoky_init_missing",
                    message=f"`{block_type(b)}` used without `ottoky_init`.",
                    block_id_=block_id(b),
                )
            )
        return out
    return []


# 26
def check_pixy_attr_without_update(ctx: ValidationContext) -> List[ValidationFinding]:
    has_attr = "pixy_getblockattr" in ctx.blocks_by_type
    has_update = "pixy_updateblocks" in ctx.blocks_by_type
    if has_attr and not has_update:
        return [
            finding(
                "pixy_attr_without_update",
                message="`pixy_getblockattr` used without `pixy_updateblocks`.",
            )
        ]
    return []


# 27
def check_mqtt_login_missing(ctx: ValidationContext) -> List[ValidationFinding]:
    has_publish = "iotplatform_publish" in ctx.blocks_by_type or "iotplatform_getdata" in ctx.blocks_by_type
    has_login = "iotplatform_login" in ctx.blocks_by_type
    if has_publish and not has_login:
        return [
            finding(
                "mqtt_login_missing",
                message="IoT publish/get without `iotplatform_login`.",
            )
        ]
    return []


# 28
def check_wifi_start_missing(ctx: ValidationContext) -> List[ValidationFinding]:
    has_login = "iotplatform_login" in ctx.blocks_by_type
    has_wifi = "wifi_set" in ctx.blocks_by_type or "wifi_start" in ctx.blocks_by_type
    if has_login and not has_wifi:
        return [
            finding(
                "wifi_start_missing",
                message="`iotplatform_login` requires a preceding `wifi_set` block.",
            )
        ]
    return []


# 31
def check_out5_dotdrv_collision(ctx: ValidationContext) -> List[ValidationFinding]:
    has_dotdrv_init = "dotdrv_init" in ctx.blocks_by_type
    if not has_dotdrv_init:
        return []
    # Heuristic: any digital write / pin set on OUT5
    out = []
    for b in ctx.all_block_elems:
        f = block_fields(b)
        pin = f.get("PIN") or f.get("OUT") or ""
        if pin.upper() in {"OUT5", "5"} and not block_type(b).startswith("dotdrv"):
            out.append(
                finding(
                    "out5_dotdrv_collision",
                    message="Direct OUT5 pin use while `dotdrv_init` is active.",
                    block_id_=block_id(b),
                )
            )
    return out


# 32
def check_setserialrgb_stickiness_warning(ctx: ValidationContext) -> List[ValidationFinding]:
    if "updateserialrgb" in ctx.blocks_by_type:
        return [
            finding(
                "setserialrgb_stickiness_warning",
                message="`updateserialrgb` is sticky — pixel state persists across frames.",
            )
        ]
    return []
