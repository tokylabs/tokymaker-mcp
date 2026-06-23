"""Main validator entrypoint.

Parses an XML program with lxml (XXE-safe), builds a
:class:`ValidationContext`, runs every check function from
:mod:`.checks`, then aggregates findings.

The 42 numbered checks live in :mod:`.error_taxonomy` and are implemented
across the submodules of :mod:`.checks`.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from lxml import etree

from ..resources import kb_loader
from .error_taxonomy import NUMBERED

log = logging.getLogger(__name__)

# Blockly default namespace used inside Tokymaker XML.
_BLOCKLY_NS = "http://www.w3.org/1999/xhtml"


@dataclass
class ValidationFinding:
    code: str
    severity: str  # error|warning|info
    message: str
    fix_hint: str = ""
    block_id: Optional[str] = None
    location: Optional[str] = None
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "fix_hint": self.fix_hint,
            "block_id": self.block_id,
            "location": self.location,
            **({"context": self.extra} if self.extra else {}),
        }


@dataclass
class ValidationOptions:
    target: str = "arduino"
    # Optional ordered list of previously-seen webApp_receive variable names
    # (for `webapp_slot_drift_warning`).
    previous_receive_order: Optional[List[str]] = None
    # Skip resource-cost checks (used by the cheap inspect_program_io path).
    quick: bool = False


@dataclass
class ValidationContext:
    tree: etree._Element
    options: ValidationOptions
    # Cached/precomputed lookups for checks.
    known_block_ids: Set[str] = field(default_factory=set)
    block_meta: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    blocks_by_id: Dict[str, etree._Element] = field(default_factory=dict)
    blocks_by_type: Dict[str, List[etree._Element]] = field(default_factory=dict)
    all_block_elems: List[etree._Element] = field(default_factory=list)
    variables: Dict[str, str] = field(default_factory=dict)  # id -> name
    raw_xml: str = ""


@dataclass
class ValidationResult:
    ok: bool
    errors: List[ValidationFinding] = field(default_factory=list)
    warnings: List[ValidationFinding] = field(default_factory=list)
    infos: List[ValidationFinding] = field(default_factory=list)
    stats: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ok": self.ok,
            "errors": [f.to_dict() for f in self.errors],
            "warnings": [f.to_dict() for f in self.warnings],
            "infos": [f.to_dict() for f in self.infos],
            "stats": self.stats,
        }


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------


def _safe_parser() -> etree.XMLParser:
    """Return an lxml parser hardened against XXE and external entities."""
    return etree.XMLParser(
        resolve_entities=False,
        no_network=True,
        load_dtd=False,
        huge_tree=False,
        recover=False,
    )


def _strip_ns(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _iter_blocks(root: etree._Element):
    for elem in root.iter():
        if _strip_ns(elem.tag) == "block":
            yield elem


def _block_type(elem: etree._Element) -> str:
    return elem.get("type") or ""


def _block_id(elem: etree._Element) -> str:
    return elem.get("id") or ""


def _block_fields(elem: etree._Element) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for child in elem:
        if _strip_ns(child.tag) == "field":
            name = child.get("name") or ""
            out[name] = (child.text or "").strip()
    return out


def _direct_value_names(elem: etree._Element) -> List[str]:
    out: List[str] = []
    for child in elem:
        if _strip_ns(child.tag) == "value":
            n = child.get("name") or ""
            if n:
                out.append(n)
    return out


def _build_context(tree: etree._Element, options: ValidationOptions, raw_xml: str) -> ValidationContext:
    ctx = ValidationContext(tree=tree, options=options, raw_xml=raw_xml)

    # Known block ids from the bundled blocks.json.
    try:
        for b in kb_loader.blocks_data().get("blocks", []):
            bid = b.get("block_id")
            if not bid:
                continue
            ctx.known_block_ids.add(bid)
            ctx.block_meta[bid] = b
    except Exception:  # pragma: no cover - kb missing
        log.warning("validator: blocks.json unavailable; block-existence checks degraded")

    # Stock Blockly block types are also valid (we keep a permissive set).
    ctx.known_block_ids.update(
        {
            "main_repeat",
            "controls_if",
            "controls_repeat_ext",
            "controls_whileUntil",
            "controls_for",
            "controls_forEach",
            "controls_flow_statements",
            "logic_compare",
            "logic_operation",
            "logic_negate",
            "logic_boolean",
            "logic_null",
            "logic_ternary",
            "math_number",
            "math_arithmetic",
            "math_single",
            "math_trig",
            "math_constant",
            "math_number_property",
            "math_round",
            "math_on_list",
            "math_modulo",
            "math_constrain",
            "math_random_int",
            "math_random_float",
            "math_change",
            "text",
            "text_join",
            "text_append",
            "text_length",
            "text_isEmpty",
            "text_indexOf",
            "text_charAt",
            "text_getSubstring",
            "text_changeCase",
            "text_trim",
            "text_print",
            "text_prompt_ext",
            "variables_get",
            "variables_set",
            "procedures_defnoreturn",
            "procedures_defreturn",
            "procedures_callnoreturn",
            "procedures_callreturn",
            "procedures_ifreturn",
            "lists_create_with",
            "lists_create_empty",
            "lists_repeat",
            "lists_length",
            "lists_isEmpty",
            "lists_indexOf",
            "lists_getIndex",
            "lists_setIndex",
            "lists_getSublist",
            "lists_split",
            "lists_sort",
            "colour_picker",
            "colour_random",
            "colour_rgb",
            "colour_blend",
        }
    )

    for elem in _iter_blocks(tree):
        bid = _block_id(elem)
        btype = _block_type(elem)
        ctx.all_block_elems.append(elem)
        if bid:
            ctx.blocks_by_id[bid] = elem
        ctx.blocks_by_type.setdefault(btype, []).append(elem)

    # Variables.
    for elem in tree.iter():
        if _strip_ns(elem.tag) == "variable":
            vid = elem.get("id") or ""
            name = (elem.text or "").strip()
            if vid:
                ctx.variables[vid] = name

    return ctx


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def validate(xml: str, options: Optional[ValidationOptions] = None) -> ValidationResult:
    """Validate a Blockly Tokymaker XML program against the 42-check catalog.

    Always returns a :class:`ValidationResult`; never raises for content
    errors (it raises only for programmer bugs). Malformed XML is reported
    as the `xml_parse_failed` numbered check.
    """
    options = options or ValidationOptions()
    result = ValidationResult(ok=True)

    if not xml or not xml.strip():
        meta = NUMBERED["xml_parse_failed"]
        result.errors.append(
            ValidationFinding(
                code=meta.code,
                severity=meta.severity,
                message="Empty XML input.",
                fix_hint=meta.fix_hint,
            )
        )
        result.ok = False
        return result

    try:
        tree = etree.fromstring(xml.encode("utf-8"), _safe_parser())
    except etree.XMLSyntaxError as exc:
        meta = NUMBERED["xml_parse_failed"]
        result.errors.append(
            ValidationFinding(
                code=meta.code,
                severity=meta.severity,
                message=f"XML did not parse: {exc.msg}",
                fix_hint=meta.fix_hint,
                location=f"line {getattr(exc, 'lineno', '?')}",
            )
        )
        result.ok = False
        return result

    ctx = _build_context(tree, options, raw_xml=xml)

    # Run every check. Imported lazily to keep import time low and tests
    # able to monkey-patch.
    from .checks import REGISTRY

    for fn in REGISTRY:
        try:
            findings = fn(ctx) or []
        except Exception as exc:  # pragma: no cover - safety net
            log.exception("check %s raised %s", getattr(fn, "__name__", "?"), exc)
            findings = []
        for f in findings:
            if f.severity == "error":
                result.errors.append(f)
            elif f.severity == "warning":
                result.warnings.append(f)
            else:
                result.infos.append(f)

    result.ok = not result.errors

    # Stats — used by callers and by `inspect_program_io`.
    block_count = len(ctx.all_block_elems)
    # Crude size estimates per v2 §4 #10 / #11.
    estimated_url_kb = (len(xml) // 4) / 1024.0  # rough URL-encode * gen ratio
    estimated_patch_kb = (block_count * 0.08)
    timer_count = len(ctx.blocks_by_type.get("timer_every", []))
    result.stats = {
        "block_count": block_count,
        "timer_count": timer_count,
        "estimated_patch_kb": round(estimated_patch_kb, 2),
        "estimated_url_kb": round(estimated_url_kb, 2),
        "hardware_modules": sorted(
            {
                ctx.block_meta.get(t, {}).get("category", "")
                for t in ctx.blocks_by_type
                if t in ctx.block_meta
            }
            - {"", None}
        ),
        "summary": _summarise(result),
    }
    return result


def _summarise(result: ValidationResult) -> str:
    if result.errors:
        codes = sorted({f.code for f in result.errors})
        return f"{len(result.errors)} error(s): {', '.join(codes)}"
    if result.warnings:
        return f"OK with {len(result.warnings)} warning(s)."
    return "OK."
