"""Quality lints: 20, 21, 22, 23, plus large_program_hint / monolithic_large_program."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import (
    block_id,
    blocks_of_type,
    finding,
    is_inside_type,
)


def check_delayms_in_main_repeat(ctx: ValidationContext) -> List[ValidationFinding]:
    out = []
    for b in blocks_of_type(ctx, "delayms"):
        if is_inside_type(ctx, b, "main_repeat"):
            out.append(
                finding(
                    "delayms_in_main_repeat",
                    message="`delayms` blocks the main loop — prefer `wait_*` / `timer_every`.",
                    block_id_=block_id(b),
                )
            )
    return out


def check_console_print_in_hot_loop(ctx: ValidationContext) -> List[ValidationFinding]:
    out = []
    for b in blocks_of_type(ctx, "console_print"):
        if is_inside_type(ctx, b, "main_repeat") and not is_inside_type(ctx, b, "timer_every"):
            out.append(
                finding(
                    "console_print_in_hot_loop",
                    message="`console_print` inside main_repeat without rate limiting.",
                    block_id_=block_id(b),
                )
            )
    return out


def check_latched_boolean_unset(ctx: ValidationContext) -> List[ValidationFinding]:
    """Heuristic — find variables_set with literal `true` value, where the
    same variable never gets set to `false`."""
    set_true: dict[str, str] = {}  # var name -> block id
    set_false: set[str] = set()
    from ._helpers import strip_ns

    for b in blocks_of_type(ctx, "variables_set"):
        # Find VAR field
        var_name = None
        for c in b:
            if strip_ns(c.tag) == "field" and (c.get("name") or "") == "VAR":
                vid = c.get("id") or ""
                var_name = ctx.variables.get(vid, (c.text or "").strip())
                break
        if not var_name:
            continue
        # Find the inner logic_boolean value (if any).
        bool_val = None
        for c in b:
            if strip_ns(c.tag) == "value":
                for inner in c:
                    if strip_ns(inner.tag) == "block" and inner.get("type") == "logic_boolean":
                        for f in inner:
                            if strip_ns(f.tag) == "field" and (f.get("name") or "") == "BOOL":
                                bool_val = (f.text or "").strip().upper()
        if bool_val == "TRUE":
            set_true.setdefault(var_name, block_id(b))
        elif bool_val == "FALSE":
            set_false.add(var_name)

    out = []
    for name, bid in set_true.items():
        if name not in set_false:
            out.append(
                finding(
                    "latched_boolean_unset",
                    message=f"Variable '{name}' set to true but never cleared.",
                    block_id_=bid,
                    variable=name,
                )
            )
    return out


def check_counter_runaway_in_setup(ctx: ValidationContext) -> List[ValidationFinding]:
    """Heuristic: a `controls_whileUntil` at top level (not in main_repeat)
    with a constant-true condition."""
    out = []
    for b in blocks_of_type(ctx, "controls_whileUntil"):
        if is_inside_type(ctx, b, "main_repeat"):
            continue
        # Crude — flag any top-level while loop.
        out.append(
            finding(
                "counter_runaway_in_setup",
                message="Unbounded `while` loop outside main_repeat — give it a guard.",
                block_id_=block_id(b),
            )
        )
    return out


def check_large_program_hint(ctx: ValidationContext) -> List[ValidationFinding]:
    n = len(ctx.all_block_elems)
    if 300 < n <= 1500:
        return [
            finding(
                "large_program_hint",
                message=f"Program has {n} blocks — consider procedure decomposition.",
                block_count=n,
            )
        ]
    return []


def check_monolithic_large_program(ctx: ValidationContext) -> List[ValidationFinding]:
    n = len(ctx.all_block_elems)
    procs = len(blocks_of_type(ctx, "procedures_defnoreturn")) + len(
        blocks_of_type(ctx, "procedures_defreturn")
    )
    if n > 1500 and procs < 5:
        return [
            finding(
                "monolithic_large_program",
                message=f"{n} blocks with only {procs} procedures — decompose.",
                block_count=n,
                procedures=procs,
            )
        ]
    return []
