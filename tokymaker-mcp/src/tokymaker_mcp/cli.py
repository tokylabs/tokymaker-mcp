"""CLI entry point — ``tokymaker-mcp`` console script.

Subcommands (Phase 6a):
  serve (default)   — run the MCP server on stdio
  version           — print the package version
  config show       — pretty-print current ~/.tokymaker-mcp/config.toml
  config reset      — reset config to defaults (with confirmation)
  memory list       — list programs in conversation memory
  memory clear      — wipe memory (with confirmation)
  --help            — friendly help with examples
"""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from . import __version__, config
from .tools import memory as mem


console = Console()


HELP_EPILOG = """
Examples:
  tokymaker-mcp                       # start MCP server on stdio (default)
  tokymaker-mcp serve                 # same as above
  tokymaker-mcp version               # print 0.1.0
  tokymaker-mcp config show           # show ~/.tokymaker-mcp/config.toml
  tokymaker-mcp config reset          # restore defaults
  tokymaker-mcp memory list           # list saved programs
  tokymaker-mcp memory clear          # wipe conversation memory

To wire this into Claude Desktop, add the following to your
``claude_desktop_config.json``:

  {
    "mcpServers": {
      "tokymaker": {
        "command": "tokymaker-mcp",
        "args": ["serve"]
      }
    }
  }
"""


def _cmd_serve(args: argparse.Namespace) -> int:
    if bool(getattr(args, "self_test_ble", False)):
        return _self_test_ble()

    from .server import main as server_main

    return server_main(
        demo=bool(getattr(args, "demo", False)),
        no_ble=bool(getattr(args, "no_ble", False)),
    )


def _self_test_ble() -> int:
    """Run a short BLE scan to verify macOS Bluetooth entitlement.

    Prints a one-line summary and the first few discovered devices, then
    returns 0 on success and 1 on any failure (TCC denial, no adapter,
    Bleak import error, etc.). The first time this is invoked from a
    properly-signed .app bundle, macOS will pop up the "wants to use
    Bluetooth" consent prompt — the user must click Allow once.
    """
    import asyncio

    try:
        from bleak import BleakScanner
    except Exception as e:  # pragma: no cover - environment specific
        console.print(f"[red]BLE FAILED:[/red] import bleak: {type(e).__name__}: {e}")
        return 1

    async def go() -> int:
        try:
            devices = await BleakScanner.discover(timeout=3.0)
        except Exception as e:
            console.print(f"[red]BLE FAILED:[/red] {type(e).__name__}: {e}")
            return 1
        console.print(f"[green]BLE OK[/green] — found {len(devices)} device(s)")
        for d in devices[:10]:
            console.print(f"  {d.name or '(unnamed)'} - {d.address}")
        return 0

    return asyncio.run(go())


def _cmd_boards_list(_args: argparse.Namespace) -> int:
    from . import boards as boards_store

    entries = boards_store.list_boards()
    if not entries:
        console.print("[dim]No saved boards in ~/.tokymaker-mcp/boards.json yet.[/dim]")
        return 0
    table = Table(title="Saved boards (newest first)")
    table.add_column("friendly_name")
    table.add_column("address")
    table.add_column("last_connected_at")
    table.add_column("rssi")
    for b in entries:
        table.add_row(
            b.get("friendly_name") or "[dim]—[/dim]",
            b.get("address", ""),
            b.get("last_connected_at") or "",
            str(b.get("rssi_when_last_seen") if b.get("rssi_when_last_seen") is not None else ""),
        )
    console.print(table)
    return 0


def _cmd_boards_forget(args: argparse.Namespace) -> int:
    from . import boards as boards_store

    ok = boards_store.forget_board(args.name)
    if ok:
        console.print(f"[green]Forgot board '{args.name}'.[/green]")
        return 0
    console.print(f"[yellow]No saved board named '{args.name}'.[/yellow]")
    return 1


def _cmd_version(_args: argparse.Namespace) -> int:
    console.print(__version__)
    return 0


def _cmd_bridge(args: argparse.Namespace) -> int:
    """Run the BLE bridge sidecar (Phase 6f).

    The bridge is a long-running FastAPI process the user launches from
    their Terminal. macOS Bluetooth permission attaches to the Terminal
    process (not Claude Code), so the bridge inherits it. The MCP server
    then calls this bridge over HTTP on 127.0.0.1.
    """
    from .bridge.server import run as bridge_run

    port = int(getattr(args, "port", None) or 8765)
    demo = bool(getattr(args, "demo", False))
    return bridge_run(host="127.0.0.1", port=port, demo=demo)


def _cmd_config_show(_args: argparse.Namespace) -> int:
    config.ensure_config()
    cfg = config.load_config()
    text = config.paths.config_path().read_text(encoding="utf-8")
    console.print(Panel(text, title=str(config.paths.config_path()), border_style="cyan"))
    table = Table(title="Effective config (after defaults)")
    table.add_column("Key")
    table.add_column("Value")
    for k, v in cfg.to_dict().items():
        table.add_row(k, str(v))
    console.print(table)
    return 0


def _cmd_config_reset(args: argparse.Namespace) -> int:
    if not args.yes:
        console.print(
            "[yellow]This will overwrite ~/.tokymaker-mcp/config.toml with defaults.[/yellow]"
        )
        ans = input("Continue? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            console.print("Aborted.")
            return 1
    p = config.reset_config()
    console.print(f"[green]Wrote defaults to {p}[/green]")
    return 0


def _cmd_memory_list(_args: argparse.Namespace) -> int:
    res = mem.list_my_programs(limit=32)
    programs = res.get("programs", []) if res.get("ok") else []
    if not programs:
        console.print("[dim]No programs in conversation memory yet.[/dim]")
        return 0
    table = Table(title=f"Programs in session {mem.current_session_id()}")
    table.add_column("id")
    table.add_column("name")
    table.add_column("created")
    table.add_column("intent")
    for p in programs:
        table.add_row(p["id"][:8], p["name"], p["created_at"], p["intent_summary"][:60])
    console.print(table)
    return 0


def _cmd_memory_clear(args: argparse.Namespace) -> int:
    if not args.yes:
        console.print("[yellow]This will delete ALL session memory under ~/.tokymaker-mcp/memory/.[/yellow]")
        ans = input("Continue? [y/N] ").strip().lower()
        if ans not in ("y", "yes"):
            console.print("Aborted.")
            return 1
    n = mem.clear_all_memory()
    console.print(f"[green]Cleared {n} session(s).[/green]")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tokymaker-mcp",
        description="Model Context Protocol server for Tokymaker.",
        epilog=HELP_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=__version__)

    sub = parser.add_subparsers(dest="cmd")

    sp = sub.add_parser("serve", help="Run the MCP server on stdio (default).")
    sp.add_argument(
        "--demo",
        action="store_true",
        help="Use the in-process VirtualBoard instead of real Bluetooth.",
    )
    sp.add_argument(
        "--no-ble",
        action="store_true",
        dest="no_ble",
        help="Serve all tools but make BLE tools return ble_disabled.",
    )
    sp.add_argument(
        "--self-test-ble",
        action="store_true",
        dest="self_test_ble",
        help="Run a 3-second BLE discovery scan and exit. Used to verify "
             "the macOS Bluetooth entitlement on the .app bundle.",
    )
    sp.set_defaults(func=_cmd_serve)

    sp = sub.add_parser("version", help="Print the package version.")
    sp.set_defaults(func=_cmd_version)

    bp = sub.add_parser(
        "bridge",
        help="Run the BLE bridge sidecar (foreground). Required for BLE ops "
             "to work from Claude Code on macOS.",
    )
    bp.add_argument("--port", type=int, default=8765, help="TCP port (default 8765).")
    bp.add_argument("--demo", action="store_true", help="Run with the VirtualBoard.")
    bp.set_defaults(func=_cmd_bridge)

    cfg = sub.add_parser("config", help="Inspect or reset config.")
    cfg_sub = cfg.add_subparsers(dest="config_cmd", required=True)
    cs = cfg_sub.add_parser("show", help="Show current config.toml.")
    cs.set_defaults(func=_cmd_config_show)
    cr = cfg_sub.add_parser("reset", help="Reset config.toml to defaults.")
    cr.add_argument("--yes", "-y", action="store_true", help="Skip confirmation.")
    cr.set_defaults(func=_cmd_config_reset)

    bdp = sub.add_parser("boards", help="Inspect or forget saved boards.")
    bd_sub = bdp.add_subparsers(dest="boards_cmd", required=True)
    bl = bd_sub.add_parser("list", help="List saved boards (boards.json).")
    bl.set_defaults(func=_cmd_boards_list)
    bf = bd_sub.add_parser("forget", help="Forget a saved board by name or address.")
    bf.add_argument("name", help="Friendly name or BLE address to forget.")
    bf.set_defaults(func=_cmd_boards_forget)

    memp = sub.add_parser("memory", help="Inspect or wipe conversation memory.")
    mem_sub = memp.add_subparsers(dest="memory_cmd", required=True)
    ml = mem_sub.add_parser("list", help="List programs in memory.")
    ml.set_defaults(func=_cmd_memory_list)
    mc = mem_sub.add_parser("clear", help="Wipe ALL session memory.")
    mc.add_argument("--yes", "-y", action="store_true", help="Skip confirmation.")
    mc.set_defaults(func=_cmd_memory_clear)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        # No subcommand → default to `serve`.
        return _cmd_serve(args)
    return args.func(args)


def bridge_main(argv: Sequence[str] | None = None) -> int:
    """Console-script entry for ``tokymaker-bridge``.

    Equivalent to ``tokymaker-mcp bridge`` but a separate executable so
    macOS TCC can grant Bluetooth to the user's Terminal session that
    spawns it.
    """
    parser = argparse.ArgumentParser(
        prog="tokymaker-bridge",
        description="Tokymaker BLE bridge sidecar (Phase 6f).",
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--port", type=int, default=8765, help="TCP port (default 8765).")
    parser.add_argument("--demo", action="store_true", help="Run with the VirtualBoard.")
    args = parser.parse_args(argv)
    return _cmd_bridge(args)


if __name__ == "__main__":
    sys.exit(main())
