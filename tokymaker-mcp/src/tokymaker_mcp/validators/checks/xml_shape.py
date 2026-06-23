"""Checks 43, 44, 45 — XML field/value-shape correctness.

These checks defend against three real bugs caught during live user
testing (Phase 6g): an LLM-generated program for `setserialrgb` wrote
``<field name="red">100</field>`` instead of a proper
``<value name="red"><block type="math_number">...</block></value>``
slot, which the Arduino code generator silently turned into
``serialRgbSet(18,1,,,)`` (empty args) and hung the board.

Each Tokymaker param in ``blocks.json`` now carries a ``kind`` of either
``"field"`` (inline literal — typically a dropdown) or ``"value_input"``
(a slot that must contain a child ``<block>``). The three checks below
catch the three common shape mistakes.
"""

from __future__ import annotations

from typing import List

from lxml import etree

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import (
    all_blocks,
    block_id,
    block_type,
    finding,
    strip_ns,
)


def _param_kind_index(meta: dict) -> dict[str, str]:
    """Return ``{param_name: kind}`` for a block's spec."""
    out: dict[str, str] = {}
    for p in meta.get("params") or []:
        if not isinstance(p, dict):
            continue
        name = p.get("name")
        kind = p.get("kind")
        if name and kind:
            out[name] = kind
    return out


def _direct_fields_with_text(elem: etree._Element) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for c in elem:
        if strip_ns(c.tag) == "field":
            out.append((c.get("name") or "", (c.text or "").strip()))
    return out


def _direct_values(elem: etree._Element) -> list[tuple[str, etree._Element]]:
    out: list[tuple[str, etree._Element]] = []
    for c in elem:
        if strip_ns(c.tag) == "value":
            out.append((c.get("name") or "", c))
    return out


def _value_has_child_block(value_elem: etree._Element) -> bool:
    for c in value_elem:
        if strip_ns(c.tag) == "block":
            return True
    return False


# Stock Blockly field names that always appear inline (not in blocks.json).
_TOLERATED_FIELDS = {"VAR", "OP", "MODE", "WHERE1", "WHERE2", "NUM", "TEXT", "BOOL"}


def check_param_field_used_as_value(ctx: ValidationContext) -> List[ValidationFinding]:
    """Spec says `kind: field` but XML uses ``<value name="...">``."""
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        t = block_type(b)
        meta = ctx.block_meta.get(t)
        if not meta:
            continue
        kinds = _param_kind_index(meta)
        if not kinds:
            continue
        for vname, _vel in _direct_values(b):
            if not vname or vname in _TOLERATED_FIELDS:
                continue
            if kinds.get(vname) == "field":
                out.append(
                    finding(
                        "param_field_used_as_value",
                        message=(
                            f'Block "{t}" has param "{vname}" used as <value> but '
                            f'spec says it should be <field name="{vname}">VALUE</field>.'
                        ),
                        block_id_=block_id(b),
                        block_type=t,
                        param=vname,
                    )
                )
    return out


def check_param_value_used_as_field(ctx: ValidationContext) -> List[ValidationFinding]:
    """Spec says `kind: value_input` but XML uses ``<field name="...">RAW</field>``.

    This is the exact bug Claude hit with `setserialrgb`'s red/green/blue
    — the generator emits empty args in the C++.
    """
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        t = block_type(b)
        meta = ctx.block_meta.get(t)
        if not meta:
            continue
        kinds = _param_kind_index(meta)
        if not kinds:
            continue
        for fname, raw in _direct_fields_with_text(b):
            if not fname or fname in _TOLERATED_FIELDS:
                continue
            if kinds.get(fname) == "value_input":
                out.append(
                    finding(
                        "param_value_used_as_field",
                        message=(
                            f'Block "{t}" has param "{fname}" used as <field> but it '
                            f"requires a <value> slot with a child block. "
                            f"The current shape produces empty args in compiled C++."
                        ),
                        block_id_=block_id(b),
                        block_type=t,
                        param=fname,
                        raw_value=raw,
                    )
                )
    return out


def check_value_missing_child_block(ctx: ValidationContext) -> List[ValidationFinding]:
    """``<value name="X">`` exists but has no child ``<block>`` element."""
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        t = block_type(b)
        for vname, vel in _direct_values(b):
            if not vname:
                continue
            if not _value_has_child_block(vel):
                out.append(
                    finding(
                        "value_missing_child_block",
                        message=(
                            f'Block "{t}" has <value name="{vname}"> without a child '
                            f"<block> element. Value slots must contain a block "
                            f"(math_number, text, variables_get, etc.)."
                        ),
                        block_id_=block_id(b),
                        block_type=t,
                        param=vname,
                    )
                )
    return out
