"""MCP server entry point.

Uses the official ``mcp`` Python SDK's FastMCP wrapper with stdio transport.
Registers the 10 Tier-1 tools (7 knowledge + 3 memory) and the 16 resources
listed in v2 §2.1.

Phase 6a scope only. Tier 2/3/4/5 tools are stubs — they aren't registered.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from mcp.server.fastmcp import FastMCP

from . import __version__, config, runtime
from .ble.virtual import VirtualBoard
from .orientation import orientation_text
from .resources import kb_loader
from .state import ensure_state
from .tools import authoring as auth
from .tools import hardware as hw
from .tools import knowledge as kn
from .tools import lifecycle as lc
from .tools import memory as mem
from .tools import onboarding_helpers as onb

log = logging.getLogger(__name__)


def _setup_logging() -> None:
    from . import paths

    log_dir = paths.logs_dir()
    log_file = log_dir / f"{datetime.now().strftime('%Y-%m-%d')}.log"
    handler = logging.FileHandler(log_file, encoding="utf-8")
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger("tokymaker_mcp")
    root.addHandler(handler)
    cfg = config.load_config()
    level = getattr(logging, cfg.log_level.upper(), logging.INFO)
    root.setLevel(level)


def create_server(*, demo: bool = False, no_ble: bool = False) -> FastMCP:
    """Construct and wire the FastMCP server. Called by both `serve` and tests."""
    _setup_logging()
    config.ensure_config()
    ensure_state()

    # Wire runtime flags + active client.
    runtime.set_demo_mode(demo)
    runtime.set_no_ble(no_ble)
    if demo:
        cfg = config.load_config()
        rate = float(cfg.demo.get("sensor_frame_rate_hz", 5))
        runtime.set_active_client(VirtualBoard(sensor_frame_rate_hz=rate))
        log.info("server starting in DEMO mode (VirtualBoard active)")
    elif not no_ble:
        # Phase 6f: in production, the MCP routes BLE through the bridge
        # sidecar — the .app bundle is no longer the path. Setting this
        # flag makes hardware tools return `bridge_unavailable` if the
        # user hasn't started ``tokymaker-bridge`` in their Terminal.
        runtime.set_bridge_required(True)
        log.info("server starting in BRIDGE mode (BLE via tokymaker-bridge sidecar)")

    mcp = FastMCP(
        name="tokymaker",
        instructions=orientation_text(),
    )

    # -------------------------------------------------------------------
    # Tier 1a — knowledge tools
    # -------------------------------------------------------------------

    @mcp.tool(
        description=(
            "Search the 82-family Tokymaker knowledge base for example programs. "
            "Pass `query` (free text), `topic` (one of: ar, art-decoration, "
            "audio-music, clock-timer, controllers-gamepad, display-matrix-led, "
            "display-strip-led, educational-basics, games, iot, robotics-arm, "
            "robotics-walker, robotics-wheels, vision-camera), `hardware` "
            "(substring like 'neopixel', 'pixy'), `hero_only` (recommended "
            "examples), `complexity` (beginner|intermediate|advanced), and "
            "`limit` (≤200). Returns ranked family summaries. ALWAYS prefer "
            "this over authoring from scratch — clone an XML and adapt."
        )
    )
    def search_families(
        query: str | None = None,
        topic: str | None = None,
        hardware: str | None = None,
        hero_only: bool = False,
        complexity: str | None = None,
        limit: int = 20,
    ) -> dict[str, Any]:
        return kn.search_families(query, topic, hardware, hero_only, complexity, limit)

    @mcp.tool(
        description=(
            "Return one family's full record: manifest entry, README, DEEP, "
            "and list of XML filenames you can fetch via the "
            "`tokymaker://family/{topic}/{family_id}/xml/{filename}` resource. "
            "Fetch once per design conversation; full README+DEEP can be up "
            "to 30 KB."
        )
    )
    def get_family(family_id: str, include_xml_filenames: bool = True) -> dict[str, Any]:
        return kn.get_family(family_id, include_xml_filenames)

    @mcp.tool(
        description=(
            "Return one block's entry from blocks.json — including its "
            "generated Arduino C++ template, parameters, dependencies, and "
            "notes. ALWAYS look up a block here before emitting it in XML. "
            "If not found, do not fabricate — search via `list_blocks`."
        )
    )
    def get_block(block_id: str) -> dict[str, Any]:
        return kn.get_block(block_id)

    @mcp.tool(
        description=(
            "Enumerate block IDs, optionally filtered by `category` "
            "(input|output|motors|neopixel|display|camera|iot|gamepad|"
            "webapp|ar|control|data|math|text|procedures|ottoky|"
            "code-injection|agent-meta) or free-text `query`. Returns ≤170 "
            "entries with block_id, human_name, category."
        )
    )
    def list_blocks(category: str | None = None, query: str | None = None) -> dict[str, Any]:
        return kn.list_blocks(category, query)

    @mcp.tool(
        description=(
            "Enumerate idioms (sub-sections) from patterns.md. Filter by "
            "`section` (1..14) or free-text `query`. Returns name, section, "
            "and short intent for each pattern."
        )
    )
    def list_patterns(section: int | None = None, query: str | None = None) -> dict[str, Any]:
        return kn.list_patterns(section, query)

    @mcp.tool(
        description=(
            "Return one pattern subsection's full Markdown body. `name` "
            "accepts the full pattern name (e.g. '1.2 timer_every — fixed-"
            "period gating'), a 'N.M' prefix, or a substring of the title."
        )
    )
    def get_pattern(name: str) -> dict[str, Any]:
        return kn.get_pattern(name)

    @mcp.tool(
        description=(
            "Targeted query against hardware-map.md. `query` is free text — "
            "the tool routes by keyword: 'pin' → pin map; 'mutex'/'conflict'/"
            "'free' → conflict matrix; 'neopixel' → §5; 'motor'/'dotdrv' → §3; "
            "'oled' → §6; 'feed'/'adafruit' → §10; 'ottoky' → §12; 'pixy'/"
            "'camera' → §16; 'ble' → §8. Returns intent_detected, answer, "
            "source_excerpt_md, source_section."
        )
    )
    def get_hardware(query: str, xml_context: str | None = None) -> dict[str, Any]:
        return kn.get_hardware(query, xml_context)

    # -------------------------------------------------------------------
    # Tier 1b — conversation-memory tools
    # -------------------------------------------------------------------

    @mcp.tool(
        description=(
            "List the user's recently-authored programs in this session. "
            "Use this when the user references something they made earlier "
            "('the snake game we did', 'my robot program'). Returns up to "
            "32 records with id, name, created_at, intent_summary, xml_path, "
            "last_uploaded_at, board. Newest first. Then call `get_my_program(id)` "
            "to load the XML."
        )
    )
    def list_my_programs(limit: int = 10) -> dict[str, Any]:
        return mem.list_my_programs(limit)

    @mcp.tool(
        description=(
            "Fetch one program record plus its XML text. Use after "
            "`list_my_programs` to load a previously-authored program for "
            "modification or re-upload."
        )
    )
    def get_my_program(program_id: str) -> dict[str, Any]:
        return mem.get_my_program(program_id)

    @mcp.tool(
        description=(
            "Delete one program record (and optionally its agent folder). "
            "Confirm with the user before calling — this is destructive. "
            "Returns {deleted, folder_deleted}."
        )
    )
    def delete_my_program(program_id: str, delete_folder: bool = False) -> dict[str, Any]:
        return mem.delete_my_program(program_id, delete_folder)

    # -------------------------------------------------------------------
    # Tier 2 — Authoring (Phase 6b)
    # -------------------------------------------------------------------

    auth.register_authoring_tools(mcp)

    # -------------------------------------------------------------------
    # Resources (16 URIs from v2 §2.1)
    # -------------------------------------------------------------------

    @mcp.resource("tokymaker://overview", mime_type="text/markdown",
                  description="High-level MCP overview — same as MCP-OVERVIEW.md.")
    def res_overview() -> str:
        return kb_loader.overview_md()

    @mcp.resource("tokymaker://orientation", mime_type="text/markdown",
                  description="The cardinal rules and first-session runbook.")
    def res_orientation() -> str:
        return kb_loader.orientation_resource()

    @mcp.resource("tokymaker://blocks", mime_type="text/markdown",
                  description="Full block dictionary (block-dictionary.md). Heavy — prefer get_block.")
    def res_blocks() -> str:
        return kb_loader.block_dictionary_md()

    @mcp.resource("tokymaker://blocks/{block_id}", mime_type="application/json",
                  description="One block entry from blocks.json.")
    def res_block(block_id: str) -> str:
        import json as _json

        b = kb_loader.get_block(block_id)
        if b is None:
            return _json.dumps({"error": "unknown_block", "block_id": block_id})
        return _json.dumps(b, indent=2)

    @mcp.resource("tokymaker://patterns", mime_type="text/markdown",
                  description="Full patterns.md cookbook. Heavy — prefer get_pattern.")
    def res_patterns() -> str:
        return kb_loader.patterns_text()

    @mcp.resource("tokymaker://patterns/{section}", mime_type="text/markdown",
                  description="One numbered section of patterns.md (e.g. section=3).")
    def res_patterns_section(section: str) -> str:
        try:
            n = int(section)
        except ValueError:
            return f"Invalid section: {section}"
        s = kb_loader.get_pattern_section(n)
        if s is None:
            return f"No section {n} in patterns.md"
        return s["body"]

    @mcp.resource("tokymaker://hardware/pin-map", mime_type="text/markdown",
                  description="Pin map (hardware-map.md §2).")
    def res_pin_map() -> str:
        s = kb_loader.hardware_section_by_num("2")
        return s["body"] if s else ""

    @mcp.resource("tokymaker://hardware/mutex", mime_type="text/markdown",
                  description="What-conflicts-with-what (hardware-map.md §15).")
    def res_mutex() -> str:
        s = kb_loader.hardware_section_by_num("15")
        return s["body"] if s else ""

    @mcp.resource("tokymaker://hardware/feeds", mime_type="text/markdown",
                  description="Adafruit feed inventory (hardware-map.md §10).")
    def res_feeds() -> str:
        s = kb_loader.hardware_section_by_num("10")
        return s["body"] if s else ""

    @mcp.resource("tokymaker://index", mime_type="text/markdown",
                  description="The 82-family taxonomy (projects/INDEX.md).")
    def res_index() -> str:
        return kb_loader.index_md()

    @mcp.resource("tokymaker://family/{topic}/{family_id}", mime_type="text/markdown",
                  description="README of one family.")
    def res_family_readme(topic: str, family_id: str) -> str:
        fam = kb_loader.find_family(family_id)
        if fam is None:
            return f"# No family '{family_id}'"
        return kb_loader.family_readme(fam) or "# (no README)"

    @mcp.resource("tokymaker://family/{topic}/{family_id}/deep", mime_type="text/markdown",
                  description="DEEP.md of a hero family (if present).")
    def res_family_deep(topic: str, family_id: str) -> str:
        fam = kb_loader.find_family(family_id)
        if fam is None:
            return f"# No family '{family_id}'"
        return kb_loader.family_deep(fam) or "# (no DEEP.md for this family)"

    @mcp.resource("tokymaker://family/{topic}/{family_id}/xml/{filename}",
                  mime_type="application/xml",
                  description="Raw XML for one program in a family.")
    def res_family_xml(topic: str, family_id: str, filename: str) -> str:
        fam = kb_loader.find_family(family_id)
        if fam is None:
            return ""
        try:
            return kb_loader.family_xml(fam, filename)
        except FileNotFoundError:
            return ""

    @mcp.resource("tokymaker://firmware-api", mime_type="text/markdown",
                  description="firmware-api.md — deep BLE protocol reference.")
    def res_firmware_api() -> str:
        return kb_loader.firmware_api_md()

    @mcp.resource("tokymaker://backend-api", mime_type="text/markdown",
                  description="backend-api.md — /sendCode + /getHex lifecycle.")
    def res_backend_api() -> str:
        return kb_loader.backend_api_md()

    @mcp.resource("tokymaker://pipeline", mime_type="text/markdown",
                  description="pipeline.md — full XML-to-board flow.")
    def res_pipeline() -> str:
        return kb_loader.pipeline_md()

    # -------------------------------------------------------------------
    # Tier 3 — hardware tools (Phase 6c)
    # -------------------------------------------------------------------
    hw.register_hardware_tools(mcp)

    # -------------------------------------------------------------------
    # Tier 4 — lifecycle tools (Phase 6c)
    # -------------------------------------------------------------------
    lc.register_lifecycle_tools(mcp)

    # -------------------------------------------------------------------
    # Tier 5 — onboarding helpers (Phase 6c)
    # -------------------------------------------------------------------
    onb.register_onboarding_tools(mcp)

    return mcp


def main(argv: list[str] | None = None, *, demo: bool = False, no_ble: bool = False) -> int:
    """Entry point used by `python -m tokymaker_mcp`.

    ``demo`` and ``no_ble`` are forwarded by ``cli.py``.
    """
    # Honour env-var demo opt-in too.
    import os as _os
    if not demo and _os.environ.get("TOKYMAKER_DEMO") == "1":
        demo = True
    server = create_server(demo=demo, no_ble=no_ble)
    log.info(
        "tokymaker-mcp %s starting on stdio (demo=%s, no_ble=%s)",
        __version__, demo, no_ble,
    )
    server.run(transport="stdio")
    return 0
