"""Tier-2 authoring tools (Phase 6b).

Six tools per mcp-tool-spec-v2 §3.5:

- ``validate_xml``
- ``inspect_program_io``
- ``xml_to_arduino_preview``
- ``compile_xml``
- ``synthesize_agent_folder``
- ``auto_scaffold_live_control``
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from lxml import etree
from mcp.server.fastmcp import Context

from .. import config, paths
from ..backend.circuit_breaker import CircuitOpenError
from ..backend.client import BackendClient, BackendError
from ..generator.bridge import (
    NodeBridgeError,
    NodeBridgeTimeout,
    NodeNotFound,
    xml_to_arduino,
    xml_to_arduino_sync,
)
from ..state import (
    check_state,
    get_current_program,
    set_current_program,
)
from ..validators import ValidationOptions, validate as validate_xml_inner
from ..validators.xml_validator import _safe_parser

log = logging.getLogger(__name__)


_SEVERITY_ORDER = {"info": 0, "warning": 1, "error": 2}


def _err(code: str, message: str, **ctx: Any) -> Dict[str, Any]:
    return {
        "ok": False,
        "code": code,
        "severity": "error",
        "recover": "llm_action",
        "message": message,
        "context": ctx,
        "simulated": False,
    }


def _ok(payload: Dict[str, Any]) -> Dict[str, Any]:
    return {"ok": True, **payload, "simulated": False}


# ---------------------------------------------------------------------------
# validate_xml
# ---------------------------------------------------------------------------


def validate_xml(xml: str, severity_floor: str = "warning", target: str = "arduino") -> Dict[str, Any]:
    """Run the 42-check validator. Filter findings by ``severity_floor``."""
    gate = check_state("validate_xml")
    if gate is not None:
        return gate
    if target not in {"arduino"}:
        return _err("invalid_target", f"target must be 'arduino' (got '{target}').")
    if severity_floor not in _SEVERITY_ORDER:
        return _err("invalid_filter", "severity_floor must be info|warning|error.")

    log.info("validate_xml len=%d floor=%s", len(xml or ""), severity_floor)
    result = validate_xml_inner(xml or "", ValidationOptions(target=target))
    floor = _SEVERITY_ORDER[severity_floor]

    def _filter(findings):
        return [f.to_dict() for f in findings if _SEVERITY_ORDER[f.severity] >= floor]

    return _ok(
        {
            "ok": result.ok,
            "errors": [f.to_dict() for f in result.errors],
            "warnings": _filter(result.warnings) if floor <= 1 else [],
            "infos": _filter(result.infos) if floor == 0 else [],
            "stats": result.stats,
        }
    )


# ---------------------------------------------------------------------------
# inspect_program_io
# ---------------------------------------------------------------------------


def _strip_ns(t: str) -> str:
    return t.split("}", 1)[1] if "}" in t else t


def _iter_blocks_in_order(root):
    for elem in root.iter():
        if _strip_ns(elem.tag) == "block":
            yield elem


def _read_var_name(elem) -> str:
    for c in elem:
        if _strip_ns(c.tag) == "field" and (c.get("name") or "") in {"VAR", "NAME"}:
            return (c.text or "").strip()
    return ""


def inspect_program_io(xml: Optional[str] = None) -> Dict[str, Any]:
    gate = check_state("inspect_program_io")
    if gate is not None:
        return gate

    if xml is None:
        cur = get_current_program()
        if cur is None:
            return _err("no_program_loaded", "No XML supplied and no current_program cached.")
        xml = cur.get("xml", "")

    try:
        tree = etree.fromstring((xml or "").encode("utf-8"), _safe_parser())
    except etree.XMLSyntaxError as exc:
        return _err("xml_parse_failed", f"XML did not parse: {exc.msg}")

    sensors_out: List[Dict[str, Any]] = []
    actuators_in: List[Dict[str, Any]] = []
    has_webApp_design = False
    has_aiAgent_design = False
    has_aiModel_design = False
    agent_folder: Optional[str] = None
    has_micropython = False
    warnings: List[str] = []

    slot = 0
    for idx, b in enumerate(_iter_blocks_in_order(tree)):
        t = b.get("type") or ""
        if t == "webApp_send":
            sensors_out.append({"name": _read_var_name(b), "block_index": idx, "approx_type": "number"})
        elif t == "webApp_receive":
            if slot < 3:
                actuators_in.append(
                    {"name": _read_var_name(b), "slot": slot, "range_hint": "0..255"}
                )
            else:
                warnings.append(f"webApp_receive '{_read_var_name(b)}' exceeds 3-slot cap.")
            slot += 1
        elif t == "webApp_design":
            has_webApp_design = True
            for c in b:
                if _strip_ns(c.tag) == "field" and (c.get("name") or "") == "FOLDER_BTN":
                    agent_folder = (c.text or "").strip() or agent_folder
        elif t == "aiAgent_design":
            has_aiAgent_design = True
            for c in b:
                if _strip_ns(c.tag) == "field" and (c.get("name") or "") == "FOLDER_BTN":
                    agent_folder = (c.text or "").strip() or agent_folder
        elif t == "aiModel_design":
            has_aiModel_design = True
        elif t == "toky_micropython":
            has_micropython = True

    target_language = "arduino+micropython_dsl" if has_micropython else "arduino"

    return _ok(
        {
            "sensors_out": sensors_out,
            "actuators_in": actuators_in,
            "slot_capacity_used": f"{len(actuators_in)} of 3",
            "design_blocks": {
                "has_webApp_design": has_webApp_design,
                "has_aiAgent_design": has_aiAgent_design,
                "has_aiModel_design": has_aiModel_design,
                "agent_folder": agent_folder,
            },
            "target_language": target_language,
            "warnings": warnings,
        }
    )


# ---------------------------------------------------------------------------
# xml_to_arduino_preview
# ---------------------------------------------------------------------------


def xml_to_arduino_preview(xml: str, target: str = "arduino") -> Dict[str, Any]:
    gate = check_state("xml_to_arduino_preview")
    if gate is not None:
        return gate
    if target != "arduino":
        return _err("invalid_target", f"target must be 'arduino' (got '{target}').")

    # Run validator first — refuse on errors.
    result = validate_xml_inner(xml, ValidationOptions(target=target))
    if not result.ok:
        return _err(
            "validation_failed",
            "Refusing to run generator — validate_xml has errors.",
            errors=[f.to_dict() for f in result.errors],
        )

    cfg = config.load_config()
    gen = getattr(cfg, "generator", None) or {}
    node_path = gen.get("node_path", cfg.node_path)
    timeout_ms = int(gen.get("node_timeout_ms", 5000))

    try:
        cpp = xml_to_arduino_sync(xml, node_path=node_path, timeout_ms=timeout_ms)
    except NodeNotFound as exc:
        return _err("node_missing", str(exc))
    except NodeBridgeTimeout as exc:
        return _err("generator_failed", str(exc))
    except NodeBridgeError as exc:
        return _err(exc.code or "generator_failed", str(exc), stderr=exc.stderr)

    return _ok(
        {
            "cpp_source": cpp,
            "size_bytes": len(cpp),
            "warnings": [f.to_dict() for f in result.warnings],
        }
    )


# ---------------------------------------------------------------------------
# compile_xml
# ---------------------------------------------------------------------------


def _async_run(coro):
    """Run an async coroutine from a sync context, deadlock-safe.

    If a loop is already running in the calling thread (e.g. inside an async
    MCP tool handler), we MUST NOT schedule the coro back onto that loop and
    block on it — the loop would deadlock waiting for itself. Instead, run
    the coro in a fresh loop on a worker thread.
    """
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        # No loop running here — safe to use asyncio.run directly.
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


#: Total stages reported via :func:`_compile_xml_async`'s progress callback.
#: Stages: 0 validate, 1 generate, 2 cloud compile, 3 cache, 4 done.
COMPILE_XML_STAGES = 4


async def _compile_xml_async(
    xml: str,
    target: str = "arduino",
    force: bool = False,
    confirm_lockout: bool = False,
    on_progress: Optional[Any] = None,
) -> Dict[str, Any]:
    """Async core of :func:`compile_xml` with optional stage progress.

    ``on_progress`` is called once at the START of each of the
    :data:`COMPILE_XML_STAGES`+1 stages with ``(stage_index, message)``.
    May be sync or async. Exceptions in the callback are swallowed —
    progress reporting must never affect compile semantics.
    """

    async def _emit(stage: float, message: str) -> None:
        if on_progress is None:
            return
        try:
            ret = on_progress(stage, message)
            if asyncio.iscoroutine(ret):
                await ret
        except Exception:  # pragma: no cover - defensive
            log.exception("compile_xml progress callback raised; ignoring")

    # Stage 0/4: validate
    await _emit(0.0, "validating XML")
    gate = check_state("compile_xml")
    if gate is not None:
        return gate
    if target != "arduino":
        return _err("invalid_target", f"target must be 'arduino' (got '{target}').")

    result = validate_xml_inner(xml, ValidationOptions(target=target))
    has_lockout = any(f.code == "disable_upload_present" for f in result.errors + result.warnings)
    if has_lockout and not confirm_lockout:
        return _err(
            "lockout_unconfirmed",
            "Program contains `disable_upload`; pass confirm_lockout=true to proceed.",
        )
    blocking = [
        f for f in result.errors
        if not (has_lockout and f.code == "disable_upload_present" and confirm_lockout)
    ]
    if blocking and not force:
        return _err(
            "validation_failed",
            f"{len(blocking)} validator errors block compile; pass force=true to override.",
            errors=[f.to_dict() for f in blocking],
        )

    # Stage 1/4: headless Node generator (Blockly → Arduino C++)
    await _emit(1.0, "generating Arduino C++ from Blockly")
    cfg = config.load_config()
    gen = getattr(cfg, "generator", None) or {}
    node_path = gen.get("node_path", cfg.node_path)
    timeout_ms = int(gen.get("node_timeout_ms", 5000))
    try:
        cpp = await xml_to_arduino(xml, node_path=node_path, timeout_ms=timeout_ms)
    except NodeNotFound as exc:
        return _err("node_missing", str(exc))
    except NodeBridgeError as exc:
        return _err(exc.code or "generator_failed", str(exc), stderr=exc.stderr)

    # Stage 2/4: cloud compile (/sendCode + /getHex)
    await _emit(2.0, "compiling on Tokylabs cloud (ESP-IDF)…")
    backend_cfg = getattr(cfg, "backend_section", None) or {}
    client = BackendClient(
        base_url=backend_cfg.get("url", cfg.backend_url),
        sendcode_timeout_s=float(backend_cfg.get("sendcode_timeout_s", 30)),
        gethex_timeout_s=float(backend_cfg.get("gethex_timeout_s", 10)),
        url_safety_limit_bytes=int(backend_cfg.get("url_safety_limit_bytes", 7800)),
    )

    try:
        compile_result = await client.compile(cpp)
    except CircuitOpenError as exc:
        return _err("backend_circuit_open", str(exc))
    except BackendError as exc:
        return _err(exc.code, str(exc), status=exc.status)
    except Exception as exc:  # pragma: no cover - safety net
        return _err("internal_error", f"compile_xml: {exc}")

    # Stage 3/4: cache + record
    await _emit(3.0, "caching patch.bin")
    cache_dir = paths.user_dir() / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / "latest.bin").write_bytes(compile_result.patch_bin)
    set_current_program(
        {
            "xml": xml,
            "patch_size_bytes": len(compile_result.patch_bin),
            "backend_token": compile_result.token,
        }
    )

    # Stage 4/4: done
    await _emit(4.0, f"done ({len(compile_result.patch_bin)} B patch)")

    return _ok(
        {
            "patch_bin_b64": base64.b64encode(compile_result.patch_bin).decode("ascii"),
            "patch_size_bytes": len(compile_result.patch_bin),
            "compile_latency_ms": round(
                compile_result.sendcode_latency_ms + compile_result.gethex_latency_ms, 2
            ),
            "backend_token": compile_result.token,
            "warnings": [f.to_dict() for f in result.warnings],
        }
    )


def compile_xml(
    xml: str,
    target: str = "arduino",
    force: bool = False,
    confirm_lockout: bool = False,
) -> Dict[str, Any]:
    """Sync facade for :func:`_compile_xml_async`.

    Used by callers that don't have an event loop (tests, CLI tools, the
    sync MCP tool wrapper when no Context is available). No progress
    reporting on this path — see ``compile_xml_tool`` for the async
    surface that emits MCP progress notifications.
    """
    return _async_run(_compile_xml_async(xml, target, force, confirm_lockout, None))


# ---------------------------------------------------------------------------
# synthesize_agent_folder
# ---------------------------------------------------------------------------


_WEBAPP_INDEX_STUB = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>{folder} — Tokymaker AI WebApp</title>
<style>body{{font-family:system-ui,sans-serif;padding:2rem;line-height:1.5}}</style>
</head>
<body>
<h1>{folder}</h1>
<p><strong>Stub generated by tokymaker-mcp.</strong> Open this folder in
the Tokymaker editor and click the <kbd>✨ Prompt</kbd> button in the
<code>webApp_design</code> block to refine via Gemini.</p>
<p>Backend AI generation (<code>/api/webapp-generate</code>) is deferred
to MCP v2.</p>
</body>
</html>
"""

_AIAGENT_CONFIG_STUB: dict = {
    "ranges": {"actuator_in_0": [0, 255], "actuator_in_1": [0, 255], "actuator_in_2": [0, 255]},
    "model": "gemini-2.5-flash",
    "thinking_loop_ms": 250,
}

_AIAGENT_ENV_STUB = (
    "// Place your Gemini API key here; the file is gitignored by convention.\n"
    "export const GEMINI_API_KEY = \"REPLACE_ME\";\n"
)

_AIMODEL_METADATA_STUB: dict = {
    "modelType": "image",
    "version": 0,
    "notes": "Stub — overwrite with the metadata.json exported by Teachable Machine.",
}


def _detect_design_blocks(xml: str) -> List[Dict[str, Any]]:
    try:
        tree = etree.fromstring(xml.encode("utf-8"), _safe_parser())
    except etree.XMLSyntaxError:
        return []
    out = []
    for b in tree.iter():
        if _strip_ns(b.tag) != "block":
            continue
        t = b.get("type") or ""
        if t not in {"webApp_design", "aiAgent_design", "aiModel_design"}:
            continue
        folder = ""
        for c in b:
            if _strip_ns(c.tag) == "field" and (c.get("name") or "") == "FOLDER_BTN":
                folder = (c.text or "").strip()
        out.append({"type": t, "folder": folder, "block_id": b.get("id", "")})
    return out


def synthesize_agent_folder(
    xml: str,
    target_dir: Optional[str] = None,
    options: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    gate = check_state("synthesize_agent_folder")
    if gate is not None:
        return gate

    options = options or {}
    overwrite = bool(options.get("overwrite", False))
    prompt_intent = options.get("generate_prompt_from_intent") or options.get("prompt") or ""

    designs = _detect_design_blocks(xml)
    if not designs:
        return _err("no_design_blocks", "XML contains no design blocks.")

    folder_name = None
    for d in designs:
        if d.get("folder"):
            folder_name = d["folder"]
            break
    if not folder_name and not target_dir:
        return _err(
            "folder_btn_missing",
            "No FOLDER_BTN set on any design block; supply target_dir explicitly.",
        )

    if target_dir:
        root = Path(target_dir).expanduser()
    else:
        cfg = config.load_config()
        auth = getattr(cfg, "authoring", None) or {}
        base = Path(auth.get("agents_dir", "~/Tokymaker/agents")).expanduser()
        if not base.parent.exists():
            base = Path("~/Documents/Tokymaker/agents").expanduser()
        root = base / folder_name

    try:
        root.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return _err("target_unwritable", f"Could not create {root}: {exc}")

    files_created: List[str] = []
    files_skipped: List[str] = []
    warnings: List[str] = []
    next_steps: List[str] = []

    def _write(name: str, body: str | bytes) -> None:
        p = root / name
        if p.exists() and not overwrite:
            files_skipped.append(name)
            return
        if isinstance(body, str):
            p.write_text(body, encoding="utf-8")
        else:
            p.write_bytes(body)
        files_created.append(name)

    types_seen = {d["type"] for d in designs}

    if "webApp_design" in types_seen:
        _write("index.html", _WEBAPP_INDEX_STUB.format(folder=folder_name or "webapp"))
        _write("prompt.txt", prompt_intent or "(describe the UI you want here)\n")
        next_steps.append(
            "Open the folder in the Tokymaker editor and refine `index.html` via the ✨ Prompt button."
        )

    if "aiAgent_design" in types_seen:
        _write("prompt.txt", prompt_intent or "(describe the agent's behaviour here)\n")
        _write("config.json", json.dumps(_AIAGENT_CONFIG_STUB, indent=2))
        _write("env.js", _AIAGENT_ENV_STUB)
        next_steps.append("Set GEMINI_API_KEY in env.js before running the agent.")

    if "aiModel_design" in types_seen:
        if options.get("include_ml_model_stub"):
            _write("model.json", '{"placeholder": true}\n')
            _write("weights.bin", b"")
        else:
            _write(
                "MODEL_PLACEHOLDER.txt",
                "Train a model in Teachable Machine, then export model.json + weights.bin into this folder.\n",
            )
        _write("metadata.json", json.dumps(_AIMODEL_METADATA_STUB, indent=2))
        next_steps.append("Replace metadata.json with the one exported by Teachable Machine.")

    return _ok(
        {
            "folder_path": str(root),
            "files_written": files_created,
            "files_skipped": files_skipped,
            "warnings": warnings,
            "next_steps": next_steps,
        }
    )


# ---------------------------------------------------------------------------
# auto_scaffold_live_control
# ---------------------------------------------------------------------------


_LIVE_TEMPLATE_HEAD = (
    '<xml xmlns="http://www.w3.org/1999/xhtml">'
)
_LIVE_TEMPLATE_TAIL = "</xml>"

_SAFE_SLUG = re.compile(r"[^a-zA-Z0-9_\-]+")


def _slug(name: str) -> str:
    return _SAFE_SLUG.sub("_", name).strip("_") or "scaffold"


def auto_scaffold_live_control(
    xml: str,
    folder_name: str,
    declarations: List[Dict[str, Any]],
) -> Dict[str, Any]:
    gate = check_state("auto_scaffold_live_control")
    if gate is not None:
        return gate
    if not isinstance(declarations, list):
        return _err("invalid_arguments", "declarations must be a list.")

    actuators = [d for d in declarations if (d.get("role") == "actuator")]
    sensors = [d for d in declarations if (d.get("role") == "sensor")]
    if len(actuators) > 3:
        return _err(
            "too_many_receives",
            f"{len(actuators)} actuators requested; slot cap is 3.",
        )

    folder = _slug(folder_name)
    slot_map: Dict[str, int] = {}
    pieces: List[str] = []

    # Build deterministic variable ids — Blockly requires every <field
    # name="varName"> to reference a <variable id="..."> declared at top
    # level. (Phase 6g: matches the real-corpus shape; raw <field
    # name="VAR"> with no <variables> block produces an unusable program.)
    def _var_id(name: str) -> str:
        return f"auto_var_{name}"

    # <variables> declaration (REQUIRED at top level — must appear before
    # any block that references a variable, even if empty).
    var_entries: List[str] = []
    for a in actuators:
        name = _slug(a.get("name", "actuator"))
        var_entries.append(
            f'<variable type="" id="{_var_id(name)}">{name}</variable>'
        )
    for s in sensors:
        name = _slug(s.get("name", "sensor"))
        # send-only sensors also need a variable to dereference.
        var_entries.append(
            f'<variable type="" id="{_var_id(name)}">{name}</variable>'
        )
    pieces.append(f"<variables>{''.join(var_entries)}</variables>")

    # Design block. webApp_design declares its folder as a <field>;
    # PROMPT_BTN / HTML_BTN / OPEN_BTN are button-fields with no value text.
    pieces.append(
        f'<block type="webApp_design" id="auto_design_{folder}" x="-400" y="-200">'
        f'<field name="FOLDER_BTN">{folder}</field>'
        f'</block>'
    )

    # main_repeat with send/receive children. The corpus uses
    # <field name="varName" id="..."> for the variable reference; "VAR"
    # is the stock-Blockly name, NOT what the Tokymaker webApp_*
    # generator expects (it reads field "varName"). See validator check
    # `param_value_used_as_field` for the regression guard.
    repeat_children = []
    for i, a in enumerate(actuators):
        name = _slug(a.get("name", f"actuator_{i}"))
        slot_map[name] = i
        repeat_children.append(
            f'<block type="webApp_receive" id="auto_recv_{name}">'
            f'<field name="varName" id="{_var_id(name)}" variabletype="">{name}</field>'
            f'<field name="webappId">{folder}</field>'
            f'</block>'
        )
    for i, s in enumerate(sensors):
        name = _slug(s.get("name", f"sensor_{i}"))
        repeat_children.append(
            f'<block type="webApp_send" id="auto_send_{name}">'
            f'<field name="varName" id="{_var_id(name)}" variabletype="">{name}</field>'
            f'<field name="webappId">{folder}</field>'
            f'</block>'
        )

    # Serially chain children via <next> wrappers. Emitted on a single
    # line because pretty-printing the chain breaks Blockly's
    # depth-sensitive nesting (see orientation.md "Statement chains").
    chain = ""
    for piece in reversed(repeat_children):
        if chain:
            chain = piece[:-len("</block>")] + f"<next>{chain}</next></block>"
        else:
            chain = piece
    pieces.append(
        f'<block type="main_repeat" id="auto_main_repeat" x="-400" y="0">'
        f'<statement name="repeat_code">{chain}</statement>'
        f'</block>'
    )

    new_xml = _LIVE_TEMPLATE_HEAD + "".join(pieces) + _LIVE_TEMPLATE_TAIL

    # If caller supplied existing XML, splice their main_repeat-less blocks in.
    if xml and xml.strip():
        try:
            tree = etree.fromstring(xml.encode("utf-8"), _safe_parser())
        except etree.XMLSyntaxError as exc:
            return _err("xml_parse_failed", f"Source XML did not parse: {exc.msg}")
        # Append top-level blocks (other than existing main_repeat / design) to new xml.
        extra_pieces = []
        for c in tree:
            if _strip_ns(c.tag) != "block":
                continue
            t = c.get("type") or ""
            if t in {"webApp_design", "aiAgent_design", "aiModel_design", "main_repeat"}:
                continue
            extra_pieces.append(etree.tostring(c, encoding="unicode"))
        if extra_pieces:
            new_xml = (
                _LIVE_TEMPLATE_HEAD
                + "".join(pieces)
                + "".join(extra_pieces)
                + _LIVE_TEMPLATE_TAIL
            )

    return _ok(
        {
            "xml": new_xml,
            "warnings": [],
            "slot_map": slot_map,
        }
    )


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------


def register_authoring_tools(mcp) -> None:  # pragma: no cover - exercised via server
    @mcp.tool(
        description=(
            "Run the 42-check validator on a Tokymaker XML program. Always "
            "call before `compile_xml`. Returns {ok, errors, warnings, infos, "
            "stats}. severity_floor filters which severities appear in the "
            "non-error arrays (default 'warning')."
        )
    )
    def validate_xml_tool(
        xml: str, severity_floor: str = "warning", target: str = "arduino"
    ) -> Dict[str, Any]:
        return validate_xml(xml, severity_floor, target)

    @mcp.tool(
        description=(
            "Parse XML and return its LLM-control I/O contract: declared "
            "sensors_out (webApp_send), actuators_in (webApp_receive with "
            "slot 0..2), design blocks, target language, and warnings. "
            "If xml omitted, uses the current_program in state."
        )
    )
    def inspect_program_io_tool(xml: Optional[str] = None) -> Dict[str, Any]:
        return inspect_program_io(xml)

    @mcp.tool(
        description=(
            "Run the local Blockly code generator (headless Node) and "
            "return the generated C++ source. Validates first; refuses on "
            "errors. No backend call."
        )
    )
    def xml_to_cpp_preview_tool(xml: str, target: str = "arduino") -> Dict[str, Any]:
        return xml_to_arduino_preview(xml, target)

    @mcp.tool(
        description=(
            "End-to-end XML → patch.bin via the Tokymaker compile backend. "
            "Internally: validate → headless generator → /sendCode → /getHex. "
            "Emits MCP progress notifications at each stage (0/4 validate, "
            "1/4 generate, 2/4 cloud compile, 3/4 cache, 4/4 done) so the "
            "client can render a live progress bar. Caches the latest "
            "patch.bin for upload_program."
        )
    )
    async def compile_xml_tool(
        xml: str,
        ctx: Context,  # auto-injected by FastMCP, MUST be required for injection
        target: str = "arduino",
        force: bool = False,
        confirm_lockout: bool = False,
    ) -> Dict[str, Any]:
        async def _progress(stage: float, message: str) -> None:
            try:
                await ctx.report_progress(stage, float(COMPILE_XML_STAGES), message)
            except Exception:  # pragma: no cover - defensive
                log.exception("ctx.report_progress raised; suppressing")

        return await _compile_xml_async(
            xml, target, force, confirm_lockout, on_progress=_progress,
        )

    @mcp.tool(
        description=(
            "Detect webApp_design / aiAgent_design / aiModel_design blocks "
            "in the XML and write the canonical agent-folder scaffold to disk."
        )
    )
    def synthesize_agent_folder_tool(
        xml: str,
        target_dir: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        return synthesize_agent_folder(xml, target_dir, options)

    @mcp.tool(
        description=(
            "Insert webApp_design + webApp_send/webApp_receive scaffold into "
            "an XML program for LLM live-control. Max 3 actuators (slot cap)."
        )
    )
    def auto_scaffold_live_control_tool(
        xml: str, folder_name: str, declarations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        return auto_scaffold_live_control(xml, folder_name, declarations)
