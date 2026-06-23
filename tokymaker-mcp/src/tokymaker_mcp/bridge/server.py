"""FastAPI app factory + uvicorn launcher for the bridge."""

from __future__ import annotations

import logging
import signal
import sys
from typing import Optional

from fastapi import FastAPI
from rich.console import Console

from .. import __version__
from . import auth as auth_mod
from .endpoints import BridgeState, build_router
from .sse import build_sse_router

log = logging.getLogger(__name__)


def build_app(*, demo: bool = False, token: Optional[str] = None) -> tuple[FastAPI, BridgeState, str]:
    """Construct the FastAPI app.

    Returns ``(app, state, token)`` so the launcher can write the token to
    disk and the tests can inspect both.
    """
    state = BridgeState(demo=demo)
    tok = token if token is not None else auth_mod.generate_token()

    def _get_token() -> str:
        return tok

    app = FastAPI(title="tokymaker-bridge", version=__version__)
    app.include_router(build_router(state, _get_token))
    app.include_router(build_sse_router(state, _get_token))
    return app, state, tok


def run(*, host: str = "127.0.0.1", port: int = 8765, demo: bool = False) -> int:
    """Run the bridge on ``host:port``. Foreground process; returns when the
    server exits. Always binds 127.0.0.1 by default for safety (TCC).
    """
    import uvicorn

    console = Console()

    app, state, token = build_app(demo=demo)
    token_file = auth_mod.write_token(token)

    console.print(f"[bold green]Tokymaker Bridge[/bold green] v{__version__} starting…")
    console.print(f"  listening on [cyan]http://{host}:{port}[/cyan]")
    console.print(f"  demo_mode  : {demo}")
    console.print(f"  auth token : [dim]{token_file}[/dim]")
    console.print(
        '  Test it    : [dim]curl -H "Authorization: Bearer $(cat '
        f'{token_file})" http://{host}:{port}/state[/dim]'
    )
    console.print("[yellow]Leave this window open while using Claude.[/yellow]")

    def _on_shutdown(*_: object) -> None:
        try:
            auth_mod.delete_token()
        except Exception:
            pass

    # Hook SIGTERM/SIGINT to clean up the token file.
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, lambda *a: (_on_shutdown(), sys.exit(0)))
        except (ValueError, OSError):
            pass  # non-main-thread / Windows

    try:
        uvicorn.run(app, host=host, port=port, log_level="warning")
    finally:
        _on_shutdown()
    return 0
