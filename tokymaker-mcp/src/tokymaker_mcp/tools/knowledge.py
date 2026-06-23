"""Tier 1a — Knowledge tools (read-only against the bundled KB).

Seven tools per v2 §3.3:
  - search_families
  - get_family
  - get_block
  - list_blocks
  - list_patterns
  - get_pattern
  - get_hardware

Each tool returns plain dicts (FastMCP serializes them). On error each tool
returns ``{"ok": False, "code": ..., "message": ..., ...}`` per v2 §5.10.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from ..resources import kb_loader
from ..state import check_state

log = logging.getLogger(__name__)


def _err(code: str, message: str, **ctx: Any) -> dict[str, Any]:
    return {
        "ok": False,
        "code": code,
        "severity": "error",
        "recover": "llm_action",
        "message": message,
        "context": ctx,
        "simulated": False,
    }


def _ok(payload: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, **payload, "simulated": False}


# Topic enum mirrors MANIFEST.json values.
_TOPICS = {
    "ar",
    "art-decoration",
    "audio-music",
    "clock-timer",
    "controllers-gamepad",
    "display-matrix-led",
    "display-strip-led",
    "educational-basics",
    "games",
    "iot",
    "robotics-arm",
    "robotics-walker",
    "robotics-wheels",
    "vision-camera",
}

_COMPLEXITY = {"beginner", "intermediate", "advanced"}


# ---------------------------------------------------------------------------
# search_families
# ---------------------------------------------------------------------------


def search_families(
    query: str | None = None,
    topic: str | None = None,
    hardware: str | None = None,
    hero_only: bool = False,
    complexity: str | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    """Search the 82-family corpus.

    Returns up to ``limit`` ranked summaries. Hero families rank higher on ties.
    """
    gate = check_state("search_families")
    if gate is not None:
        return gate

    log.info(
        "search_families query=%r topic=%r hero_only=%s complexity=%r limit=%d",
        query, topic, hero_only, complexity, limit,
    )

    if topic is not None and topic not in _TOPICS:
        return _err(
            "invalid_filter",
            f"Unknown topic '{topic}'. Valid topics: {sorted(_TOPICS)}",
            param="topic",
        )
    if complexity is not None and complexity not in _COMPLEXITY:
        return _err(
            "invalid_filter",
            f"Unknown complexity '{complexity}'. Valid values: {sorted(_COMPLEXITY)}",
            param="complexity",
        )
    if limit < 1 or limit > 200:
        return _err("invalid_filter", "limit must be in [1, 200]", param="limit")

    q = (query or "").lower().strip()
    hw = (hardware or "").lower().strip()

    scored: list[tuple[float, dict[str, Any]]] = []
    for fam in kb_loader.manifest():
        if topic and fam.get("topic") != topic:
            continue
        if hero_only and not fam.get("is_hero"):
            continue
        if complexity and fam.get("complexity") != complexity:
            continue

        score = 0.0
        if q:
            hay = " ".join(
                [
                    str(fam.get("family_id", "")),
                    str(fam.get("description", "")),
                    str(fam.get("topic", "")),
                    " ".join(fam.get("secondary_topics", []) or []),
                    " ".join(fam.get("hardware_modules", []) or []),
                    " ".join(fam.get("key_blocks", []) or []),
                ]
            ).lower()
            terms = [t for t in re.split(r"\W+", q) if t]
            hits = sum(1 for t in terms if t in hay)
            if not hits:
                continue
            score = hits / max(1, len(terms))
        if hw:
            hw_str = " ".join(fam.get("hardware_modules", []) or []).lower()
            if hw not in hw_str:
                continue
            score += 0.5
        if fam.get("is_hero"):
            score += 0.1
        # Float beginner heroes above large advanced programs on the same query.
        # A fresh LLM asking "blink led" / "touch" should get the minimal
        # clone-and-adapt target first, not a 200-block game that merely
        # mentions the word. Ordering only — never filters anything out.
        if fam.get("complexity") == "beginner":
            score += 0.2
        elif fam.get("complexity") == "basic":
            score += 0.1
        scored.append((score, fam))

    if not q and not hw:
        # No query: just rank hero-first then by file_count desc.
        scored = [
            ((1.0 if f.get("is_hero") else 0.0) + (f.get("file_count", 0) / 100.0), f)
            for f in kb_loader.manifest()
            if (not topic or f.get("topic") == topic)
            and (not hero_only or f.get("is_hero"))
            and (not complexity or f.get("complexity") == complexity)
        ]

    scored.sort(key=lambda t: t[0], reverse=True)
    results = []
    for _, f in scored[:limit]:
        results.append(
            {
                "family_id": f.get("family_id"),
                "topic": f.get("topic"),
                "complexity": f.get("complexity"),
                "is_hero": f.get("is_hero", False),
                "description": f.get("description", ""),
                "path": f.get("proposed_path", ""),
                "hardware": f.get("hardware_modules", []),
                "file_count": f.get("file_count", len(f.get("files", []))),
            }
        )

    return _ok({"results": results, "total_matched": len(scored)})


# ---------------------------------------------------------------------------
# get_family
# ---------------------------------------------------------------------------


def get_family(family_id: str, include_xml_filenames: bool = True) -> dict[str, Any]:
    """Return one family's full record: manifest entry, README, DEEP, and files."""
    gate = check_state("get_family")
    if gate is not None:
        return gate

    log.info("get_family family_id=%r", family_id)

    fam = kb_loader.find_family(family_id)
    if fam is None:
        return _err("unknown_family", f"No family with id '{family_id}'", family_id=family_id)

    readme = kb_loader.family_readme(fam)
    deep = kb_loader.family_deep(fam)
    files = []
    if include_xml_filenames:
        for f in fam.get("files", []):
            src = f.get("src", "")
            from pathlib import Path as _P

            filename = _P(src).name
            files.append(
                {
                    "filename": filename,
                    "md5": f.get("md5"),
                    "blocks": f.get("blocks"),
                    "author": f.get("author"),
                    "complexity": f.get("complexity"),
                    "resource_uri": f"tokymaker://family/{fam.get('topic')}/{family_id}/xml/{filename}",
                }
            )

    return _ok(
        {
            "family_id": family_id,
            "topic": fam.get("topic"),
            "is_hero": fam.get("is_hero", False),
            "complexity": fam.get("complexity"),
            "description": fam.get("description", ""),
            "readme_md": readme,
            "deep_md": deep,
            "files": files,
            "hardware": fam.get("hardware_modules", []),
            "authors": fam.get("authors", []),
        }
    )


# ---------------------------------------------------------------------------
# get_block
# ---------------------------------------------------------------------------


def get_block(block_id: str) -> dict[str, Any]:
    """Return one block entry from ``blocks.json``."""
    gate = check_state("get_block")
    if gate is not None:
        return gate

    log.info("get_block block_id=%r", block_id)

    b = kb_loader.get_block(block_id)
    if b is None:
        return _err("unknown_block", f"No block with id '{block_id}'", block_id=block_id)
    return _ok({"block": b})


# ---------------------------------------------------------------------------
# list_blocks
# ---------------------------------------------------------------------------


def list_blocks(category: str | None = None, query: str | None = None) -> dict[str, Any]:
    """Enumerate block IDs, optionally filtered by category or free-text query."""
    gate = check_state("list_blocks")
    if gate is not None:
        return gate

    log.info("list_blocks category=%r query=%r", category, query)

    if category is not None:
        cats = kb_loader.block_categories()
        if category not in cats:
            return _err(
                "invalid_category",
                f"Unknown category '{category}'. Valid: {sorted(c for c in cats if c)}",
                param="category",
            )
    blocks = kb_loader.list_blocks(category=category, query=query)
    return _ok({"blocks": blocks})


# ---------------------------------------------------------------------------
# list_patterns
# ---------------------------------------------------------------------------


def list_patterns(section: int | None = None, query: str | None = None) -> dict[str, Any]:
    """Enumerate idioms from ``patterns.md``."""
    gate = check_state("list_patterns")
    if gate is not None:
        return gate

    log.info("list_patterns section=%r query=%r", section, query)

    if section is not None and (section < 1 or section > 20):
        return _err("invalid_filter", "section must be in [1, 20]", param="section")
    out = kb_loader.list_patterns(section=section, query=query)
    return _ok({"patterns": out})


# ---------------------------------------------------------------------------
# get_pattern
# ---------------------------------------------------------------------------


def get_pattern(name: str) -> dict[str, Any]:
    """Return one pattern subsection's full Markdown body."""
    gate = check_state("get_pattern")
    if gate is not None:
        return gate

    log.info("get_pattern name=%r", name)

    p = kb_loader.get_pattern(name)
    if p is None:
        return _err("unknown_pattern", f"No pattern matches '{name}'", name=name)
    return _ok(
        {
            "name": p["name"],
            "section": p["section"],
            "body_md": p["body"],
        }
    )


# ---------------------------------------------------------------------------
# get_hardware
# ---------------------------------------------------------------------------


def get_hardware(query: str, xml_context: str | None = None) -> dict[str, Any]:
    """Targeted query against ``hardware-map.md``."""
    gate = check_state("get_hardware")
    if gate is not None:
        return gate

    log.info("get_hardware query=%r", query)

    if not query or not query.strip():
        return _err("ambiguous_query", "query must be a non-empty string", param="query")
    res = kb_loader.hardware_search(query)
    if not res.get("source_section"):
        return _err(
            "ambiguous_query",
            f"No hardware-map section matches '{query}'. Try keywords like 'pin', "
            "'mutex', 'neopixel', 'motor', 'oled', 'feed'.",
            query=query,
        )
    return _ok(res)
