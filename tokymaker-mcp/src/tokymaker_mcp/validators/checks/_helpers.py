"""Tiny helpers shared by check modules."""

from __future__ import annotations

from typing import List, Optional

from lxml import etree

from ..error_taxonomy import ALL_META, CheckMeta
from ..xml_validator import ValidationContext, ValidationFinding


def strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def block_type(elem: etree._Element) -> str:
    return elem.get("type") or ""


def block_id(elem: etree._Element) -> str:
    return elem.get("id") or ""


def block_fields(elem: etree._Element) -> dict:
    out = {}
    for c in elem:
        if strip_ns(c.tag) == "field":
            out[c.get("name") or ""] = (c.text or "").strip()
    return out


def direct_value_names(elem: etree._Element) -> List[str]:
    out = []
    for c in elem:
        if strip_ns(c.tag) == "value":
            n = c.get("name") or ""
            if n:
                out.append(n)
    return out


def all_blocks(ctx: ValidationContext):
    return ctx.all_block_elems


def blocks_of_type(ctx: ValidationContext, t: str) -> List[etree._Element]:
    return ctx.blocks_by_type.get(t, [])


def any_block_type_prefix(ctx: ValidationContext, prefix: str) -> bool:
    return any(t.startswith(prefix) for t in ctx.blocks_by_type)


def finding(code: str, *, message: Optional[str] = None,
            block_id_: Optional[str] = None, location: Optional[str] = None,
            **extra) -> ValidationFinding:
    meta: CheckMeta = ALL_META[code]
    return ValidationFinding(
        code=meta.code,
        severity=meta.severity,
        message=message or meta.fix_hint,
        fix_hint=meta.fix_hint,
        block_id=block_id_,
        location=location,
        extra=extra,
    )


def is_inside_type(ctx: ValidationContext, elem: etree._Element, target_type: str) -> bool:
    """Walk parents until we find a block of `target_type` or the document root."""
    p = elem.getparent()
    while p is not None:
        if strip_ns(p.tag) == "block" and block_type(p) == target_type:
            return True
        p = p.getparent()
    return False


def top_level_blocks(ctx: ValidationContext):
    """Return the top-level block elements (children of the root xml element)."""
    root = ctx.tree
    out = []
    for c in root:
        if strip_ns(c.tag) == "block":
            out.append(c)
    return out
