#!/usr/bin/env bash
# make_dmg.sh — package the signed (ideally notarized) Tokymaker MCP.app into a
# drag-to-install DMG for distribution.
#
# Order of operations for a real release:
#   make app        # build + sign
#   make notarize   # staple the Apple ticket onto the .app  (do this BEFORE the dmg)
#   make dmg        # this script — wraps the stapled .app
#
# A DMG made from a stapled .app carries the notarization with it, so a user who
# downloads it gets no Gatekeeper warning.
set -euo pipefail

PKG_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="${APP:-$PKG_ROOT/dist/tokymaker-mcp.app}"
VERSION="$(grep -m1 '^version' "$PKG_ROOT/pyproject.toml" | sed 's/[^0-9.]//g')"
OUT="$PKG_ROOT/dist/Tokymaker-MCP-${VERSION}.dmg"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

test -d "$APP" || { echo "No .app at $APP — run 'make app' (and 'make notarize') first."; exit 2; }

echo "==> Staging $APP as 'Tokymaker MCP.app' (the user-facing name the installer expects)"
# The build artifact is 'tokymaker-mcp.app'; ship it under the display name so
# it lands in /Applications as "Tokymaker MCP.app". Renaming the bundle dir does
# NOT affect the code signature or notarization (those live in Contents/).
cp -R "$APP" "$STAGE/Tokymaker MCP.app"
ln -s /Applications "$STAGE/Applications"

# Is it notarized? (informational — we still build the dmg either way)
if xcrun stapler validate "$APP" >/dev/null 2>&1; then
  echo "==> .app is notarized + stapled (downloads will open cleanly)."
else
  echo "==> WARNING: .app is NOT notarized/stapled. Run 'make notarize' first for a"
  echo "    Gatekeeper-clean download. Building the dmg anyway."
fi

echo "==> Building $OUT"
rm -f "$OUT"
hdiutil create -volname "Tokymaker MCP" -srcfolder "$STAGE" -ov -format UDZO "$OUT" >/dev/null
echo "==> Done: $(ls -lh "$OUT" | awk '{print $5}')  $OUT"
