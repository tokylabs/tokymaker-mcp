"""Checks 4, 5, 9, 10, 11, 24."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import block_id, blocks_of_type, finding


def check_array_setall_no_generator(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #4 — `array_setall` has no working Arduino generator; refuse."""
    out = []
    for b in blocks_of_type(ctx, "array_setall"):
        out.append(
            finding(
                "array_setall_no_generator",
                message="`array_setall` has no Arduino generator template; initialize element-by-element.",
                block_id_=block_id(b),
            )
        )
    return out


def check_async_loop_arduino(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #5 — `async_loop` only valid for non-Arduino targets."""
    if ctx.options.target != "arduino":
        return []
    out = []
    for b in blocks_of_type(ctx, "async_loop"):
        out.append(
            finding(
                "async_loop_arduino",
                message="`async_loop` is not supported on the Arduino target — use `main_repeat`.",
                block_id_=block_id(b),
            )
        )
    return out


def check_disable_upload_present(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #9 — `disable_upload` requires explicit confirm_lockout from caller."""
    out = []
    for b in blocks_of_type(ctx, "disable_upload"):
        out.append(
            finding(
                "disable_upload_present",
                message="`disable_upload` locks the board — caller must pass confirm_lockout=true.",
                block_id_=block_id(b),
            )
        )
    return out


def check_program_too_large(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #10 — patch est > 14 KB (block_count ≥ 175 by heuristic)."""
    n = len(ctx.all_block_elems)
    est_kb = n * 0.08
    if est_kb >= 14.0:
        return [
            finding(
                "program_too_large",
                message=f"Estimated patch ~{est_kb:.1f} KB exceeds 14 KB safety margin.",
                block_count=n,
                estimated_patch_kb=round(est_kb, 2),
            )
        ]
    return []


def check_url_too_long(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #11 — estimate `/sendCode?code=` URL length."""
    # Conservative heuristic: per-block ~32 chars of generated code, URL-encoded
    # adds ~30 % overhead.
    approx = int(len(ctx.raw_xml) * 0.7)  # XML shrinks vs C++ — rough
    if approx > 7500:
        return [
            finding(
                "url_too_long",
                message=f"Estimated /sendCode URL ~{approx} bytes (> 7.5 KB limit).",
                approx_bytes=approx,
            )
        ]
    return []


def check_ar_target_for_arduino(ctx: ValidationContext) -> List[ValidationFinding]:
    """v2 §4 #24 — `ar_*` blocks need the AR target."""
    if ctx.options.target != "arduino":
        return []
    out = []
    for t, elems in ctx.blocks_by_type.items():
        if t.startswith("ar_"):
            for b in elems:
                out.append(
                    finding(
                        "ar_target_for_arduino",
                        message=f"AR block '{t}' is incompatible with arduino target.",
                        block_id_=block_id(b),
                    )
                )
    return out
