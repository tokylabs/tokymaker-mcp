"""Entry point invoked by the py2app bundle. Delegates to the CLI.

When the bundle's main executable is launched with no arguments (e.g. by
macOS double-click), default to ``serve`` so the MCP stdio server starts.
Any CLI arguments are passed through verbatim — Claude Code launches us
with ``serve`` (and possibly ``--self-test-ble``) explicitly.
"""

from __future__ import annotations

import sys

from tokymaker_mcp.cli import main


if __name__ == "__main__":
    if len(sys.argv) == 1:
        sys.argv.append("serve")
    sys.exit(main())
