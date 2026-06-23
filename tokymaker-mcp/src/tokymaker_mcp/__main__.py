"""``python -m tokymaker_mcp`` → start the MCP server on stdio."""

from __future__ import annotations

import sys

from .cli import main


if __name__ == "__main__":
    sys.exit(main())
