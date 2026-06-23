"""Checks 1, 2, 3 — block / field / value-input existence + schema validity.

Field/value validity is driven by ``blocks.json`` (the block dictionary,
itself derived from the Blockly block definitions and the program corpus) —
NOT from any hand-maintained list. So when a block's allowed dropdown values
or numeric ranges change upstream, these checks follow automatically.
"""

from __future__ import annotations

import difflib
from typing import Dict, List, Optional, Set, Tuple

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import (
    all_blocks,
    block_id,
    block_type,
    block_fields,
    direct_value_names,
    finding,
    strip_ns,
)


def _suggest(name: str, known: Set[str]) -> Optional[str]:
    """Best correction for a mistyped block/field id. Case-insensitive exact
    match first (nails the `screen_drawCircle` -> `screen_drawcircle` trap),
    then fuzzy."""
    if not name or not known:
        return None
    ci = {k.lower(): k for k in known}
    if name.lower() in ci and ci[name.lower()] != name:
        return ci[name.lower()]
    m = difflib.get_close_matches(name, list(known), n=1, cutoff=0.7)
    return m[0] if m else None


def check_unknown_block(ctx: ValidationContext) -> List[ValidationFinding]:
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        t = block_type(b)
        if not t:
            continue
        if t not in ctx.known_block_ids:
            sugg = _suggest(t, ctx.known_block_ids)
            msg = f"Block type '{t}' is not in blocks.json."
            extra = {"type": t}
            if sugg:
                msg += f" Did you mean '{sugg}'?"
                extra["suggestion"] = sugg
            out.append(finding("unknown_block", message=msg, block_id_=block_id(b), **extra))
    return out


def check_unknown_field(ctx: ValidationContext) -> List[ValidationFinding]:
    """Block declares a `<field name=...>` not present in its params spec.

    We only check blocks we have metadata for (Tokymaker blocks). Stock
    Blockly blocks are skipped.
    """
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        t = block_type(b)
        meta = ctx.block_meta.get(t)
        if not meta:
            continue
        declared = {p.get("name") for p in (meta.get("params") or []) if isinstance(p, dict)}
        # Some Tokymaker blocks declare custom IO via params. Skip if no
        # declared names — assume the block is permissive.
        if not declared:
            continue
        fields = block_fields(b)
        for fname in fields:
            if fname and fname not in declared:
                # tolerate common stock Blockly fields
                if fname in {"VAR", "OP", "MODE", "WHERE1", "WHERE2", "NUM", "TEXT", "BOOL"}:
                    continue
                sugg = _suggest(fname, declared)
                msg = f"Block '{t}' has field '{fname}' not in its declared params."
                extra = {"field": fname}
                if sugg:
                    msg += f" Did you mean '{sugg}'?"
                    extra["suggestion"] = sugg
                out.append(finding("unknown_field", message=msg, block_id_=block_id(b), **extra))
    return out


def check_unknown_value_input(ctx: ValidationContext) -> List[ValidationFinding]:
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        t = block_type(b)
        meta = ctx.block_meta.get(t)
        if not meta:
            continue
        declared = {p.get("name") for p in (meta.get("params") or []) if isinstance(p, dict)}
        if not declared:
            continue
        for vname in direct_value_names(b):
            if vname and vname not in declared:
                # tolerate well-known stock value sockets
                if vname in {"IF0", "DO0", "VALUE", "A", "B", "FROM", "TO", "BY", "TIMES"}:
                    continue
                out.append(
                    finding(
                        "unknown_value_input",
                        message=f"Block '{t}' has value '{vname}' not in its declared params.",
                        block_id_=block_id(b),
                        value=vname,
                    )
                )
    return out


# ---------------------------------------------------------------------------
# Schema-driven field/value validity (sourced from blocks.json params)
# ---------------------------------------------------------------------------


def _parse_dropdown(values: str) -> Tuple[Set[str], Dict[str, str], bool]:
    """Parse a blocks.json dropdown ``values`` string.

    Format is comma-separated ``label=value`` pairs, with an optional range
    shorthand like ``OUT1..OUT5`` (which we can't fully enumerate). Returns
    ``(allowed_values, label_to_value, fully_enumerable)``.
    """
    allowed: Set[str] = set()
    l2v: Dict[str, str] = {}
    enumerable = True
    for tok in (values or "").split(","):
        tok = tok.strip()
        if not tok:
            continue
        if ".." in tok:  # e.g. OUT1..OUT5 — a range we don't expand; stay lenient
            enumerable = False
            continue
        if "=" in tok:
            label, val = (s.strip() for s in tok.split("=", 1))
            allowed.add(val)
            if label:
                l2v[label] = val
        else:
            allowed.add(tok)
    return allowed, l2v, enumerable


def check_field_value_invalid(ctx: ValidationContext) -> List[ValidationFinding]:
    """A ``<field>`` value not among the block's allowed dropdown options.

    Catches e.g. ``screen_settextsize`` with ``small`` instead of ``1``, or a
    touch block with a non-existent pad. Warning-level: if a dropdown carries a
    range shorthand (``OUT1..OUT5``) we stay lenient and skip it.
    """
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        meta = ctx.block_meta.get(block_type(b))
        if not meta:
            continue
        params = {p.get("name"): p for p in (meta.get("params") or []) if isinstance(p, dict)}
        fields = block_fields(b)
        for pname, p in params.items():
            if p.get("type") != "dropdown" or not p.get("values") or pname not in fields:
                continue
            allowed, l2v, enumerable = _parse_dropdown(p["values"])
            v = fields[pname]
            if not v or v in allowed:
                continue
            if v in l2v:
                out.append(finding(
                    "field_value_invalid",
                    message=(f"Block '{block_type(b)}' field '{pname}'='{v}' is the label — "
                             f"use the value {l2v[v]} (allowed: {p['values']})."),
                    block_id_=block_id(b), field=pname, value=v, suggestion=l2v[v],
                ))
            elif enumerable:
                out.append(finding(
                    "field_value_invalid",
                    message=(f"Block '{block_type(b)}' field '{pname}'='{v}' is not a valid "
                             f"option. Allowed: {p['values']}."),
                    block_id_=block_id(b), field=pname, value=v,
                ))
    return out


def _literal_num(block_elem, value_name: str) -> Optional[str]:
    """If a value socket is wired to a literal math_number, return its text."""
    for c in block_elem:
        if strip_ns(c.tag) == "value" and c.get("name") == value_name:
            for sub in c:
                if strip_ns(sub.tag) == "block" and sub.get("type") == "math_number":
                    for f in sub:
                        if strip_ns(f.tag) == "field" and f.get("name") == "NUM":
                            return (f.text or "").strip()
    return None


def check_value_out_of_range(ctx: ValidationContext) -> List[ValidationFinding]:
    """A literal numeric input outside the block's documented range (info)."""
    out: List[ValidationFinding] = []
    for b in all_blocks(ctx):
        meta = ctx.block_meta.get(block_type(b))
        if not meta:
            continue
        for p in (meta.get("params") or []):
            if not isinstance(p, dict) or p.get("kind") != "value_input" or p.get("type") != "Number":
                continue
            rng = p.get("range") or ""
            if rng.count("-") != 1:  # skip negatives / odd formats
                continue
            try:
                lo, hi = (int(x) for x in rng.split("-", 1))
            except ValueError:
                continue
            lit = _literal_num(b, p.get("name"))
            if lit is None:
                continue
            try:
                n = float(lit)
            except ValueError:
                continue
            if n < lo or n > hi:
                out.append(finding(
                    "value_out_of_range",
                    message=(f"Block '{block_type(b)}' input '{p.get('name')}'={lit} is outside "
                             f"the documented range {rng}."),
                    block_id_=block_id(b), field=p.get("name"), value=lit, range=rng,
                ))
    return out
