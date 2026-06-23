"""Orientation text loader.

The text is bundled at `resources/orientation.md` (verbatim from
onboarding-spec.md §4.3). It is exposed three ways per v2 §8.1:
  1. MCP server `instructions` field (preferred — Claude Desktop honors it).
  2. The `tokymaker://orientation` resource.
  3. (Future) the `start_session` tool, registered conditionally.
"""

from __future__ import annotations

from functools import cache

from . import paths


@cache
def orientation_text() -> str:
    p = paths.orientation_md_path()
    return p.read_text(encoding="utf-8")


@cache
def cardinal_rules() -> list[str]:
    """Extract the numbered cardinal-rule lines from the orientation text."""
    text = orientation_text()
    rules: list[str] = []
    in_rules = False
    current: list[str] = []
    for line in text.splitlines():
        if line.startswith("Cardinal rules"):
            in_rules = True
            continue
        if in_rules:
            if line.startswith("What to do first") or line.startswith("Deeper resources"):
                break
            stripped = line.strip()
            if not stripped:
                if current:
                    rules.append(" ".join(current).strip())
                    current = []
                continue
            # New numbered rule starts with `\d.`
            if stripped and stripped[0].isdigit() and "." in stripped[:3]:
                if current:
                    rules.append(" ".join(current).strip())
                    current = []
                current.append(stripped)
            else:
                current.append(stripped)
    if current:
        rules.append(" ".join(current).strip())
    return rules


@cache
def runbook() -> str:
    """Extract the "what to do first" runbook section."""
    text = orientation_text()
    lines: list[str] = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("What to do first"):
            in_section = True
            lines.append(line)
            continue
        if in_section:
            if line.startswith("Deeper resources"):
                break
            lines.append(line)
    return "\n".join(lines).strip()
