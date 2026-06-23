# Tokymaker MCP

An [MCP server](https://modelcontextprotocol.io) that lets an LLM author Tokymaker Blockly XML programs, validate them, compile via the official `create.tokylabs.com` toolchain, and flash them to a real Tokymaker board over Bluetooth — entirely from inside a Claude conversation. Built on the official Tokymaker firmware, browser editor, and 214-program corpus.

**Status:** end-to-end working on macOS against a real `Tokymaker5.0-B1C` (May 2026). 295+ tests passing.

## What's in this repo

```
tokymaker-mcp/        the MCP server (Python; 33 tools; bridge sidecar architecture)
projects/             82 example program families (READMEs + DEEPs; raw XMLs not shipped)
*.md / blocks.json    knowledge base — block dictionary, patterns, protocol docs, etc.
REPORT-TO-TOKYLABS.md write-up of two upstream-improvement findings
```

Key documents:
- **`MCP-OVERVIEW.md`** — what this is and how an LLM uses it
- **`mcp-tool-spec-v2.md`** — the 33-tool contract
- **`block-dictionary.md` + `blocks.json`** — every Tokymaker Blockly block with `field`/`value_input` disambiguation
- **`patterns.md`** — 130+ named idioms for authoring Tokymaker programs
- **`firmware-api.md`** + **`backend-api.md`** — protocols the MCP speaks
- **`agent-architecture.md`** — synthesized from Tokylabs' validated AI-Agent reference
- **`REPORT-TO-TOKYLABS.md`** — findings worth shipping upstream

## Quickstart (macOS)

Prereqs: Python 3.11+, Node ≥ 20, a Tokymaker board, internet, Bluetooth.

```bash
git clone <this-repo>
cd tokymaker-mcp
python3 -m venv .venv && source .venv/bin/activate
pip install -e .

# Terminal 1 — start the BLE bridge (inherits Terminal's Bluetooth permission)
tokymaker-bridge

# Configure Claude Code (or Claude Desktop) to register the MCP — see tokymaker-mcp/README.md

# Then chat: "Connect to my Tokymaker and turn the on-head LED red."
```

See **`tokymaker-mcp/README.md`** for detailed setup, including the macOS BLE permission story.

## Credits

Built on Tokymaker's firmware, Blockly fork, and `create.tokylabs.com` backend. 

## License

Apache License 2.0. See [LICENSE](LICENSE).

## Status / Open work

- Real-hardware flashing verified end-to-end on `Tokymaker5.0-B1C`
- BLE protocol divergence vs official browser editor: **fixed** (see `REPORT-TO-TOKYLABS.md` §4)
- XML `field` vs `value_input` ambiguity in `blocks.json`: **addressed via `kind` annotation** (see §3)
- macOS Bluetooth TCC: addressed via sidecar architecture
- Two issues filed upstream for ecosystem-wide fix; see `REPORT-TO-TOKYLABS.md` §7
