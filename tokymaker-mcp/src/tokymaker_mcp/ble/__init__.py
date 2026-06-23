"""BLE subsystem for the Tokymaker MCP (Phase 6c).

Modules:
    frames       — wire-frame encode/decode (funcId, length, payload, XOR checksum)
    lock         — gatt_lock per robustness-spec §2 (per-board asyncio.Lock + watchdog)
    client       — BleClient: real bleak wrapper, discover/connect/write/notify
    upload       — chunked 0xF1 upload with ACK + retry per robustness-spec §4
    livectl      — 0x81 slider write, 0x83 sensor demux, 0x80 button inject
    reconnect    — lazy auto-reconnect per robustness-spec §5
    virtual      — VirtualBoard demo-mode emulator per robustness-spec §7
"""

from .frames import (
    FUNC_BTN,
    FUNC_SLIDER,
    FUNC_SENSOR,
    FUNC_UPLOAD,
    XOR_SEED,
    PATCH_MAX_LEN,
    make_slider_write_frame,
    make_button_inject_frame,
    make_program_upload_chunk,
    encode_frame,
    decode_frame,
    xor_checksum,
)

__all__ = [
    "FUNC_BTN",
    "FUNC_SLIDER",
    "FUNC_SENSOR",
    "FUNC_UPLOAD",
    "XOR_SEED",
    "PATCH_MAX_LEN",
    "make_slider_write_frame",
    "make_button_inject_frame",
    "make_program_upload_chunk",
    "encode_frame",
    "decode_frame",
    "xor_checksum",
]
