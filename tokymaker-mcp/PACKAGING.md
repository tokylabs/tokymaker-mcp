# Packaging & Distribution (Phase 0)

Two artifacts ship from this repo, through two channels:

| Artifact | What | Channel | For |
|---|---|---|---|
| **Python wheel** (`tokymaker-mcp`) | the MCP server: knowledge base, authoring, compile, BLE-bridge client | **PyPI** (`pip` / `uvx`) | every platform |
| **`Tokymaker MCP.app`** | the signed macOS BLE bridge | GitLab/GitHub Releases (DMG/zip) | macOS hardware flashing |

The wheel works **without** the `.app` — BLE just reports "run first-run setup."
The `.app` is only needed to actually flash a board over Bluetooth on macOS.

---

## The wheel — self-contained, proven

**Decision: bundle everything in the wheel (no fetch-on-first-run).** The heavy
assets are small enough:

| Asset | Full size | What ships | Why |
|---|---|---|---|
| Blockly generator | 125 MB repo | **952 KB** (5 files) | the generator only loads `blockly_compressed.js`, `blocks_compressed.js`, `arduino_compressed.js`, `msg/js/en.js`, `generators/arduino.js` |
| Knowledge base | 20 MB | **20 MB** | `blocks.json`, the 8 runtime `.md` docs, and `projects/` (89 families) |

**Wheel: ~22 MB** — well under PyPI's 100 MB/file limit. Node.js is the only
external prerequisite (the generator spawns it).

### How the assets get into the wheel without bloating the repo

They live **outside** the package in the repo (`../blockly/`, `../projects/`,
`../blocks.json`, `../*.md`) to avoid duplication. `scripts/build_wheel.sh`:

1. **stages** the 5 Blockly files → `src/tokymaker_mcp/generator/blockly_min/`
2. **stages** the KB → `src/tokymaker_mcp/kb/`
3. runs `python -m build`
4. **removes** the staged copies (they're `.gitignore`d — never committed)

So the repo keeps one copy; every wheel is reproducible and self-contained.

### How the installed package finds its bundled assets

- **KB:** `paths.kb_root()` checks `<package>/kb/` (in-wheel) before the
  source-checkout fallback.
- **Blockly:** `generate.mjs` `resolveBlocklyRoot()` checks `../blockly_min`
  (in-wheel) before a full `blockly/` checkout.

Both changes are additive — the dev/editable and `.app` layouts still resolve
the same way.

### Build & verify

```bash
make wheel          # = scripts/build_wheel.sh  (stages, builds, cleans, twine check)
```

**Verified end-to-end (2026-06):** built `tokymaker_mcp-0.2.0`, `twine check`
PASSED, installed into a clean venv, and from outside the repo with no env vars
`kb_root` resolved to the bundled `tokymaker_mcp/kb` and `search_families("blink
led")` returned `hello-led` first. Console scripts `tokymaker-mcp` /
`tokymaker-bridge` install correctly.

**Generator verified too (2026-06):** with Node available, ran
`xml_to_arduino_sync(hello-led)` through the *installed* wheel from outside the
repo — it resolved the bundled `generator/blockly_min/` and produced correct
Tokymaker C++ (`addSerialRgb(18,1)` + the `for(;;)` loop). So both bundled
assets (KB + Blockly) work in a clean install.

### Publish (you — needs a PyPI account + token)

```bash
make wheel
python -m twine upload dist/tokymaker_mcp-*.whl dist/tokymaker_mcp-*.tar.gz
# username: __token__   password: <your PyPI API token>
```

**Decide first:** use a **Tokylabs-owned** PyPI account (not personal) for
continuity. Confirm the name `tokymaker-mcp` is free (it appears to be).

---

## The `.app` — notarization (you — needs your Apple ID)

Signing is done (`make app`); notarization removes the Gatekeeper
"can't be verified" warning on downloaded copies.

```bash
# one-time: store an app-specific password (appleid.apple.com -> App-Specific Passwords)
make notary-creds APPLE_ID=you@tokylabs.com APP_PASSWORD=xxxx-xxxx-xxxx-xxxx
# then, after `make app`:
make notarize        # zips, submits to Apple, waits, staples, verifies
```

Cost: $0 beyond the existing $99/yr Apple account. Team ID `Q2VT5KF55Z`.

---

## Open decisions (Eduardo)
- [ ] PyPI account owner (recommend Tokylabs org account, not personal).
- [ ] Apple ID + app-specific password for notarization.
- [x] One Node-available generator smoke test on the installed wheel — done;
      bundled blockly_min resolves and emits correct C++ from a clean install.
- [ ] Where the `.app` release artifact is hosted (GitLab/GitHub Releases vs a
      `get.tokymaker.com` static host).
