"""Knowledge-base loader + resource-URI handlers.

Resolves the 16 ``tokymaker://`` URIs documented in v2 §2.1 against the KB
sitting at ``paths.kb_root()``. Parsed content is cached in-process for the
server lifetime (Phase 6a; mtime-based invalidation is Phase 6e).
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from .. import paths
from ..orientation import orientation_text

# ---------------------------------------------------------------------------
# Raw file readers (cached)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def _read_text(rel: str) -> str:
    p = paths.kb_root() / rel
    try:
        return p.read_text(encoding="utf-8")
    except FileNotFoundError:
        # Some reference docs (the backend/firmware/pipeline internals) are
        # intentionally NOT shipped in the public distribution. Return a stub
        # instead of crashing the resource read.
        return (
            f"# {rel}\n\nThis reference document is not included in the public "
            "distribution. It covers internal backend/firmware details available "
            "only in the private Tokylabs repository.\n"
        )


@lru_cache(maxsize=None)
def _read_json(rel: str) -> Any:
    p = paths.kb_root() / rel
    return json.loads(p.read_text(encoding="utf-8"))


# ---------------------------------------------------------------------------
# Block-dictionary (blocks.json)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def blocks_data() -> dict[str, Any]:
    return _read_json("blocks.json")


def get_block(block_id: str) -> dict[str, Any] | None:
    for b in blocks_data().get("blocks", []):
        if b.get("block_id") == block_id:
            return b
    return None


def list_blocks(category: str | None = None, query: str | None = None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    q = (query or "").lower().strip()
    for b in blocks_data().get("blocks", []):
        if category and b.get("category") != category:
            continue
        if q:
            hay = " ".join(
                str(b.get(k, "")) for k in ("block_id", "human_name", "description")
            ).lower()
            if q not in hay:
                continue
        out.append(
            {
                "block_id": b.get("block_id"),
                "human_name": b.get("human_name"),
                "category": b.get("category"),
            }
        )
    return out


def block_categories() -> set[str]:
    return {b.get("category", "") for b in blocks_data().get("blocks", [])}


# ---------------------------------------------------------------------------
# Families (projects/MANIFEST.json + READMEs)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def manifest() -> list[dict[str, Any]]:
    data = _read_json("projects/MANIFEST.json")
    if isinstance(data, list):
        return data
    return data.get("families", [])


@lru_cache(maxsize=None)
def index_md() -> str:
    return _read_text("projects/INDEX.md")


def find_family(family_id: str) -> dict[str, Any] | None:
    for f in manifest():
        if f.get("family_id") == family_id:
            return f
    return None


def family_dir(family_record: dict[str, Any]) -> Path:
    """Return the on-disk dir for a family (the source directory in the KB)."""
    # Per MANIFEST.json each entry has `proposed_path` like "projects/robotics/aes-arm/"
    proposed = family_record.get("proposed_path", "")
    p = paths.kb_root() / proposed
    if p.exists():
        return p
    # Fall back to deriving from topic+id
    topic = family_record.get("topic", "")
    fid = family_record.get("family_id", "")
    cand = paths.kb_root() / "projects" / topic / fid
    return cand


def family_readme(family_record: dict[str, Any]) -> str:
    d = family_dir(family_record)
    for name in ("README.md", "readme.md"):
        p = d / name
        if p.exists():
            return p.read_text(encoding="utf-8")
    return ""


def family_deep(family_record: dict[str, Any]) -> str:
    d = family_dir(family_record)
    for name in ("DEEP.md", "deep.md"):
        p = d / name
        if p.exists():
            return p.read_text(encoding="utf-8")
    return ""


def family_xml(family_record: dict[str, Any], filename: str) -> str:
    d = family_dir(family_record)
    p = d / filename
    if not p.exists():
        # Some families keep XMLs at corpus root under "xml programs/<author>/<name>"
        for f in family_record.get("files", []):
            if Path(f.get("src", "")).name == filename:
                alt = paths.kb_root() / "xml programs" / f["src"]
                if alt.exists():
                    return alt.read_text(encoding="utf-8")
        raise FileNotFoundError(filename)
    return p.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# Patterns (patterns.md split by ## Section headings)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def patterns_text() -> str:
    return _read_text("patterns.md")


_PATTERN_SECTION_RE = re.compile(r"^## Section (\d+)\s*[—-]\s*(.+)$", re.MULTILINE)
_SUBSECTION_RE = re.compile(r"^### (\d+)\.(\d+)\s+(.+)$", re.MULTILINE)


@lru_cache(maxsize=None)
def patterns_sections() -> list[dict[str, Any]]:
    """Return ``[{section: int, title: str, body: str}, ...]`` for the top-level sections."""
    text = patterns_text()
    matches = list(_PATTERN_SECTION_RE.finditer(text))
    out = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append(
            {
                "section": int(m.group(1)),
                "title": m.group(2).strip(),
                "body": text[start:end].strip(),
            }
        )
    return out


@lru_cache(maxsize=None)
def patterns_subsections() -> list[dict[str, Any]]:
    """Return every ``### N.M Title`` subsection as ``{name, section, intent, body}``."""
    text = patterns_text()
    matches = list(_SUBSECTION_RE.finditer(text))
    out = []
    for i, m in enumerate(matches):
        section = int(m.group(1))
        sub = int(m.group(2))
        title = m.group(3).strip()
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        # Pull the first paragraph as "intent"
        lines = body.splitlines()
        intent_lines: list[str] = []
        for ln in lines[1:]:
            if ln.strip().startswith("###") or ln.strip().startswith("## "):
                break
            if ln.strip():
                intent_lines.append(ln.strip())
            elif intent_lines:
                break
        out.append(
            {
                "name": f"{section}.{sub} {title}",
                "section": section,
                "subsection": sub,
                "title": title,
                "intent": " ".join(intent_lines)[:240],
                "body": body,
            }
        )
    return out


def get_pattern(name: str) -> dict[str, Any] | None:
    """Lookup is fuzzy: matches by exact name, by ``N.M`` prefix, or by title substring."""
    key = name.strip().lower()
    for p in patterns_subsections():
        if p["name"].lower() == key:
            return p
    for p in patterns_subsections():
        if key.startswith(f"{p['section']}.{p['subsection']}"):
            return p
    for p in patterns_subsections():
        if key in p["title"].lower():
            return p
    return None


def list_patterns(section: int | None = None, query: str | None = None) -> list[dict[str, Any]]:
    q = (query or "").lower().strip()
    out = []
    for p in patterns_subsections():
        if section is not None and p["section"] != section:
            continue
        if q and q not in (p["title"].lower() + " " + p["intent"].lower()):
            continue
        out.append(
            {
                "name": p["name"],
                "section": p["section"],
                "intent": p["intent"],
            }
        )
    return out


def get_pattern_section(section: int) -> dict[str, Any] | None:
    for s in patterns_sections():
        if s["section"] == section:
            return s
    return None


# ---------------------------------------------------------------------------
# Hardware (hardware-map.md)
# ---------------------------------------------------------------------------


@lru_cache(maxsize=None)
def hardware_text() -> str:
    return _read_text("hardware-map.md")


_HW_SECTION_RE = re.compile(r"^##\s+(\d+(?:\.\d+)?)[.\s]+(.+)$", re.MULTILINE)


@lru_cache(maxsize=None)
def hardware_sections() -> list[dict[str, Any]]:
    text = hardware_text()
    matches = list(_HW_SECTION_RE.finditer(text))
    out = []
    for i, m in enumerate(matches):
        start = m.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        out.append(
            {
                "num": m.group(1),
                "title": m.group(2).strip(),
                "body": text[start:end].strip(),
            }
        )
    return out


def hardware_section_by_num(num: str) -> dict[str, Any] | None:
    for s in hardware_sections():
        if s["num"] == num:
            return s
    return None


def hardware_search(query: str) -> dict[str, Any]:
    """Keyword routing over hardware-map sections."""
    q = query.lower().strip()
    intent_keywords = [
        ("pin", "pin-map", "2"),
        ("output", "pin-map", "2"),
        ("input", "pin-map", "2"),
        ("mutex", "mutex", "15"),
        ("conflict", "mutex", "15"),
        ("free", "mutex", "15"),
        ("feed", "feeds", "10"),
        ("adafruit", "feeds", "10"),
        ("neopixel", "neopixel", "5"),
        ("strip", "neopixel", "5"),
        ("motor", "motor-shield", "3"),
        ("dotdrv", "motor-shield", "3"),
        ("ottoky", "ottoky", "12"),
        ("oled", "oled", "6"),
        ("screen", "oled", "6"),
        ("ble", "ble", "8"),
        ("bluetooth", "ble", "8"),
        ("pixy", "pixy", "16"),
        ("camera", "pixy", "16"),
        ("ar", "ar", "17"),
        ("wifi", "wifi", "9"),
        ("mqtt", "wifi", "9"),
    ]
    intent = None
    section_num = None
    for kw, slug, num in intent_keywords:
        if kw in q:
            intent = slug
            section_num = num
            break

    if section_num:
        sec = hardware_section_by_num(section_num)
        if sec:
            return {
                "intent_detected": intent,
                "answer": _first_paragraph(sec["body"]),
                "facts": [],
                "source_excerpt_md": sec["body"][:2000],
                "source_section": f"hardware-map.md §{sec['num']} {sec['title']}",
            }

    # Fallback: scan all sections for substring matches
    for sec in hardware_sections():
        if q in sec["body"].lower():
            return {
                "intent_detected": "free_text",
                "answer": _first_paragraph(sec["body"]),
                "facts": [],
                "source_excerpt_md": sec["body"][:2000],
                "source_section": f"hardware-map.md §{sec['num']} {sec['title']}",
            }
    return {
        "intent_detected": None,
        "answer": "",
        "facts": [],
        "source_excerpt_md": "",
        "source_section": "",
    }


def _first_paragraph(body: str) -> str:
    paragraphs = [p.strip() for p in body.split("\n\n") if p.strip()]
    # Skip the heading line
    for p in paragraphs:
        if p.startswith("#"):
            continue
        return p
    return paragraphs[0] if paragraphs else ""


# ---------------------------------------------------------------------------
# Top-level docs
# ---------------------------------------------------------------------------


def overview_md() -> str:
    return _read_text("MCP-OVERVIEW.md")


def firmware_api_md() -> str:
    return _read_text("firmware-api.md")


def backend_api_md() -> str:
    return _read_text("backend-api.md")


def pipeline_md() -> str:
    return _read_text("pipeline.md")


def block_dictionary_md() -> str:
    return _read_text("block-dictionary.md")


# ---------------------------------------------------------------------------
# URI dispatcher (FastMCP-friendly handlers in server.py call into these)
# ---------------------------------------------------------------------------


def orientation_resource() -> str:
    return orientation_text()
