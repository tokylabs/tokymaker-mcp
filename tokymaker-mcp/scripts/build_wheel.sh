#!/usr/bin/env bash
# build_wheel.sh — produce a self-contained pip wheel for tokymaker-mcp.
#
# The heavy assets (the 20 MB knowledge base + the 952 KB minimal Blockly
# subset) live OUTSIDE the package in the repo, to avoid duplication. This
# script STAGES them into the package tree, builds the wheel (so they ship
# inside it), then REMOVES the staged copies. The repo keeps one copy; every
# wheel is reproducible and fully self-contained (works offline; Node is the
# only external prerequisite).
#
# Usage:  scripts/build_wheel.sh        (run from the package root)
set -euo pipefail

PKG_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
KB_ROOT="$(cd "$PKG_ROOT/.." && pwd)"        # the "Tokymaker Knowledge base" dir
SRC="$PKG_ROOT/src/tokymaker_mcp"
BLOCKLY="$KB_ROOT/blockly"

KB_STAGE="$SRC/kb"
BLK_STAGE="$SRC/generator/blockly_min"

cleanup() { rm -rf "$KB_STAGE" "$BLK_STAGE"; }
trap cleanup EXIT

echo "==> Staging minimal Blockly subset (5 files) -> $BLK_STAGE"
rm -rf "$BLK_STAGE"; mkdir -p "$BLK_STAGE/msg/js" "$BLK_STAGE/generators"
cp "$BLOCKLY/blockly_compressed.js" "$BLK_STAGE/"
cp "$BLOCKLY/blocks_compressed.js"  "$BLK_STAGE/"
cp "$BLOCKLY/arduino_compressed.js" "$BLK_STAGE/"
cp "$BLOCKLY/msg/js/en.js"          "$BLK_STAGE/msg/js/"
cp "$BLOCKLY/generators/arduino.js" "$BLK_STAGE/generators/"

echo "==> Staging knowledge base -> $KB_STAGE"
rm -rf "$KB_STAGE"; mkdir -p "$KB_STAGE"
cp "$KB_ROOT/blocks.json" "$KB_STAGE/"
# PUBLIC docs only. The internal reference docs (backend-api.md, pipeline.md,
# firmware-api.md) are intentionally EXCLUDED from the public package; the MCP
# degrades gracefully on those resource URIs.
for d in patterns.md hardware-map.md MCP-OVERVIEW.md block-dictionary.md; do
  [ -f "$KB_ROOT/$d" ] && cp "$KB_ROOT/$d" "$KB_STAGE/" || echo "   (skip missing $d)"
done
# the family tree (READMEs, DEEP, manifests, xml) — exclude VCS/junk
rsync -a --exclude='.git' --exclude='.DS_Store' --exclude='._*' \
  "$KB_ROOT/projects" "$KB_STAGE/"

echo "==> Staged sizes:"
du -sh "$BLK_STAGE" "$KB_STAGE"

echo "==> Building wheel + sdist"
rm -rf "$PKG_ROOT/dist"
python -m build "$PKG_ROOT"

echo "==> Wheel contents sanity (kb + blockly_min present?)"
WHL="$(ls -1 "$PKG_ROOT"/dist/*.whl | head -1)"
python - "$WHL" <<'PY'
import sys, zipfile
z = zipfile.ZipFile(sys.argv[1])
names = z.namelist()
def has(p): return any(n.startswith(f"tokymaker_mcp/{p}") for n in names)
print("  wheel:", sys.argv[1].split("/")[-1])
print("  size :", round(sum(i.file_size for i in z.infolist())/1e6, 1), "MB uncompressed")
for p in ("kb/blocks.json","kb/projects/MANIFEST.json","generator/blockly_min/blockly_compressed.js",
          "generator/node_wrapper/generate.mjs"):
    print(f"  [{'OK' if any(n==('tokymaker_mcp/'+p) for n in names) else '!!'}] {p}")
PY

echo "==> twine check"
python -m twine check "$PKG_ROOT"/dist/* || echo "   (twine not installed — pip install twine)"
echo "==> done. Staged copies will be removed on exit."
