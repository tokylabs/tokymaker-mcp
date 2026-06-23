# node_wrapper

Invoked by `bridge.py` via subprocess. Reads XML from stdin and writes
generated Arduino C++ to stdout. On error, writes a JSON envelope
(`{code, message}`) to stderr and exits non-zero.

The Blockly bundle location is passed via `$TOKYMAKER_BLOCKLY_ROOT`.

No npm dependencies.
