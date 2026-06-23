#!/usr/bin/env bash
# Tokymaker MCP — one-command installer.
#
#   curl -fsSL https://get.tokylabs.com/tokymaker-mcp | bash
#
# Installs the MCP server (via uv/uvx) and, on macOS, the signed BLE-bridge .app,
# then registers the MCP with a detected client (Claude Code / Claude Desktop).
# Re-runnable (idempotent). Node + a recent Python are the only prerequisites.
set -euo pipefail

# --- release coordinates (set these at publish time) ------------------------
# Both are env-overridable so the installer can point at a local .whl / .dmg
# (testing, or an air-gapped install) instead of the published artifacts.
PYPI_PACKAGE="${TOKYMAKER_PYPI_PACKAGE:-tokymaker-mcp}"
APP_DMG_URL="${TOKYMAKER_APP_DMG_URL:-https://gitlab.com/eduardotokylabs/tokymaker-mcp/-/releases/permalink/latest/downloads/Tokymaker-MCP.dmg}"
# ---------------------------------------------------------------------------

say() { printf "\033[1;36m==>\033[0m %s\n" "$*"; }
warn() { printf "\033[1;33m!! \033[0m %s\n" "$*"; }
die() { printf "\033[1;31mxx \033[0m %s\n" "$*" >&2; exit 1; }

OS="$(uname -s)"

# 1) uv (provides uvx, the zero-config runner)
if ! command -v uv >/dev/null 2>&1; then
  say "Installing uv (Python runner)…"
  curl -fsSL https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

# 2) Node (the Blockly→C++ generator spawns it)
command -v node >/dev/null 2>&1 || warn "Node.js not found — install Node 18+ (brew install node) for the code generator."

# 3) the MCP server
say "Installing the Tokymaker MCP server ($PYPI_PACKAGE)…"
uv tool install --force "$PYPI_PACKAGE" 2>/dev/null || warn "PyPI install failed (package may not be published yet)."
MCP_BIN="$(command -v tokymaker-mcp || echo "$HOME/.local/bin/tokymaker-mcp")"

# 4) macOS: the signed BLE-bridge .app (needed only for real hardware flashing)
if [ "$OS" = "Darwin" ]; then
  if [ ! -d "/Applications/Tokymaker MCP.app" ] && [ ! -d "$HOME/Applications/Tokymaker MCP.app" ]; then
    say "Downloading the Tokymaker MCP.app (BLE bridge)…"
    tmp="$(mktemp -d)"
    if curl -fsSL "$APP_DMG_URL" -o "$tmp/toky.dmg" 2>/dev/null; then
      # Mount at a known path — the volume is "Tokymaker MCP" (has a space), so
      # parsing hdiutil's columns is fragile; -mountpoint avoids it entirely.
      mnt="$tmp/mnt"; mkdir -p "$mnt"
      hdiutil attach -nobrowse -quiet -mountpoint "$mnt" "$tmp/toky.dmg"
      cp -R "$mnt/Tokymaker MCP.app" "$HOME/Applications/" 2>/dev/null || cp -R "$mnt/Tokymaker MCP.app" /Applications/ 2>/dev/null || true
      hdiutil detach -quiet "$mnt" || true
      say ".app installed."
    else
      warn "Could not download the .app (release may not be published yet). The MCP server still works for authoring/compile; BLE flashing needs the .app."
    fi
    rm -rf "$tmp"
  fi
fi

# 5) register the MCP with a detected client
register() {
  local cfg="$1"
  [ -f "$cfg" ] || return 1
  command -v python3 >/dev/null || return 1
  python3 - "$cfg" "$MCP_BIN" <<'PY'
import json, sys, pathlib
cfg, binp = pathlib.Path(sys.argv[1]), sys.argv[2]
d = json.loads(cfg.read_text() or "{}")
d.setdefault("mcpServers", {})["tokymaker"] = {"command": binp, "args": ["serve"]}
cfg.write_text(json.dumps(d, indent=2))
print(f"   registered tokymaker in {cfg}")
PY
}
say "Registering the MCP with your client…"
registered=0
for c in "$HOME/Library/Application Support/Claude/claude_desktop_config.json" \
         "$HOME/.config/claude/claude_desktop_config.json"; do
  register "$c" && registered=1 || true
done
[ "$registered" = 1 ] || warn "No Claude config found — add this to your client's mcpServers:
    \"tokymaker\": { \"command\": \"$MCP_BIN\", \"args\": [\"serve\"] }"

say "Done. Restart your AI client, then say: \"Hi, I got a Tokymaker — display Hello world.\""
[ "$OS" = "Darwin" ] && say "On first hardware use you'll get ONE macOS Bluetooth prompt — click Allow."
