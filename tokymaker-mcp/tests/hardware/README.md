# Hardware-in-the-loop tests (Phase 6c scaffold)

These tests run against a real Tokymaker board over BLE. They are gated by
the `TOKYMAKER_TEST_BOARD` env var and skipped otherwise.

## Running

```bash
# Address of your board (advertising name or BLE address):
export TOKYMAKER_TEST_BOARD=AA:BB:CC:DD:EE:FF

cd tokymaker-mcp
pytest tests/hardware/ -v
```

## Pre-flight

1. Power the board on; verify the on-board LED indicates BLE advertising.
2. On macOS, grant Bluetooth permission to your terminal:
   System Settings → Privacy & Security → Bluetooth → enable for `Terminal`
   (or `iTerm2`, `VS Code`, etc.).
3. Make sure the board is within ~5 m and not already connected to another
   client (close the Tokymaker WebApp / phone app first).

## What runs

Phase 6c only provides the scaffolding. Actual real-hardware tests land in
Phase 6e or as manual smoke tests; see the Phase-6c README addendum for the
seven-step manual checklist.

## Skipping in CI

These tests check for `TOKYMAKER_TEST_BOARD` at collection time and skip if
absent — they will never fail in unattended CI.
