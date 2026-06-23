"""Checks 13 (multiple_main_repeat) + orphan_block / orphan_variable lints."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import all_blocks, block_id, block_type, finding, top_level_blocks


def check_multiple_main_repeat(ctx: ValidationContext) -> List[ValidationFinding]:
    """Warn if there's more than one top-level `main_repeat`."""
    mains = [b for b in top_level_blocks(ctx) if block_type(b) == "main_repeat"]
    if len(mains) > 1:
        return [
            finding(
                "multiple_main_repeat",
                message=f"Found {len(mains)} top-level `main_repeat` stacks.",
            )
        ]
    return []


def check_orphan_blocks(ctx: ValidationContext) -> List[ValidationFinding]:
    """A `main_repeat` or `setup` block must exist; otherwise top-level blocks
    that aren't event handlers or design blocks are arguably orphaned."""
    top = top_level_blocks(ctx)
    if not top:
        return []
    has_main = any(block_type(b) == "main_repeat" for b in top)
    if has_main:
        return []
    # If there are several disconnected top-level blocks AND no main_repeat,
    # report each (except design blocks, which are intentionally top-level).
    out = []
    DESIGN_TYPES = {"webApp_design", "aiAgent_design", "aiModel_design"}
    for b in top:
        if block_type(b) in DESIGN_TYPES:
            continue
        if len(top) > 1:
            out.append(
                finding(
                    "orphan_block",
                    message=f"Top-level block '{block_type(b)}' has no main_repeat parent.",
                    block_id_=block_id(b),
                )
            )
    return out


def check_orphan_variables(ctx: ValidationContext) -> List[ValidationFinding]:
    """Variable declared in <variables> but never referenced."""
    out = []
    referenced: set[str] = set()
    for b in all_blocks(ctx):
        # variables_get and variables_set have a <field name="VAR" id="...">
        for child in b:
            from ._helpers import strip_ns

            if strip_ns(child.tag) == "field" and (child.get("name") or "") == "VAR":
                vid = child.get("id") or ""
                if vid:
                    referenced.add(vid)
    for vid, vname in ctx.variables.items():
        if vid not in referenced:
            out.append(
                finding(
                    "orphan_variable",
                    message=f"Variable '{vname}' declared but never used.",
                    variable=vname,
                )
            )
    return out
