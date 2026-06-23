"""Tokymaker BLE wire-frame helpers.

Implements the funcId frame protocol per firmware-api.md §2 and §5 and
validated-facts.md (BLE frames). One module, no dependencies, pure-Python so
both real and virtual clients share the encoder.

Frame layout (Profile B, char 0xEE01):
    [funcId (1B)][len_hi (1B)][len_lo (1B)][~len_hi (1B)][~len_lo (1B)] payload...

For 0xF1 (program upload) the payload is the per-spec patch binary, ending
with the 32-bit XOR checksum word seeded with 0xA50615A5 (firmware-api §5).

For 0x80 / 0x81 the payload is a fixed 2-byte tuple `[id, value]`.

For 0x83 (device → host) the firmware emits webApp/sensor frames demuxed by
``demuxWebAppFrames``: a variable-name string (null-terminated) followed by a
2-byte little-endian value (validated-facts: 0x83 demux).
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Constants (firmware-api §2, §5; validated-facts)
# ---------------------------------------------------------------------------

FUNC_BTN = 0x80        # FUNC_CMD_REMOTE_BTN     — host → device
FUNC_SLIDER = 0x81     # FUNC_CMD_REMOTE_SLIDER  — host → device
FUNC_SENSOR = 0x83     # webApp/sensor frames    — device → host
FUNC_UPLOAD = 0xF1     # TRANSCATION_LOADCODE    — host → device

XOR_SEED = 0xA50615A5        # patch checksum seed, firmware-api §5
PATCH_MAX_LEN = 0x4000       # 16 KB cap, userPatch.cpp:16

DEFAULT_BTN_PREFIX = bytes([0xFF, 0xFD])  # firmware-api §10, validated-facts


# ---------------------------------------------------------------------------
# Checksum
# ---------------------------------------------------------------------------


def xor_checksum(payload_words: bytes, seed: int = XOR_SEED) -> int:
    """Compute the 32-bit XOR checksum over 4-byte little-endian words.

    Per firmware-api §5: ``XOR(0xA50615A5, all u32 words above) == 0`` after
    appending the checksum word. So the returned value is the word the
    sender must append.

    ``payload_words`` MUST be 4-byte aligned. Raises ``ValueError`` if not.
    """
    if len(payload_words) % 4 != 0:
        raise ValueError(
            f"xor_checksum requires 4-byte aligned input, got {len(payload_words)} bytes"
        )
    acc = seed & 0xFFFFFFFF
    for i in range(0, len(payload_words), 4):
        (w,) = struct.unpack_from("<I", payload_words, i)
        acc ^= w
    return acc & 0xFFFFFFFF


def verify_xor_checksum(payload_with_checksum: bytes, seed: int = XOR_SEED) -> bool:
    """Return True iff appending checksum yields XOR=0 with seed."""
    if len(payload_with_checksum) % 4 != 0:
        return False
    return xor_checksum(payload_with_checksum, seed) == 0


# ---------------------------------------------------------------------------
# Frame encode / decode
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Frame:
    func_id: int
    payload: bytes

    def encode(self) -> bytes:
        return encode_frame(self.func_id, self.payload)


def encode_frame(func_id: int, payload: bytes) -> bytes:
    """Encode a single BLE frame.

    Layout per firmware-api §5 (which generalizes to all funcIds ≥ 0x80):
        [funcId][len_hi][len_lo][~len_hi][~len_lo] + payload

    `length` is the payload length (excludes the 5-byte header).
    """
    if not 0 <= func_id <= 0xFF:
        raise ValueError(f"func_id out of range: {func_id}")
    n = len(payload)
    if not 0 <= n <= 0xFFFF:
        raise ValueError(f"payload length out of range: {n}")
    hi = (n >> 8) & 0xFF
    lo = n & 0xFF
    return bytes([func_id, hi, lo, (~hi) & 0xFF, (~lo) & 0xFF]) + payload


def decode_frame(raw: bytes) -> Frame:
    """Decode a single BLE frame; raise ValueError on header mismatch.

    Strict: requires at least the 5-byte header and the full payload.
    """
    if len(raw) < 5:
        raise ValueError(f"frame too short: {len(raw)} bytes")
    func_id = raw[0]
    hi, lo, nhi, nlo = raw[1], raw[2], raw[3], raw[4]
    if (~hi) & 0xFF != nhi or (~lo) & 0xFF != nlo:
        raise ValueError("frame length complement mismatch")
    n = (hi << 8) | lo
    if len(raw) < 5 + n:
        raise ValueError(f"frame truncated: declared {n}, got {len(raw) - 5}")
    return Frame(func_id=func_id, payload=bytes(raw[5 : 5 + n]))


# ---------------------------------------------------------------------------
# Higher-level helpers
# ---------------------------------------------------------------------------


def make_slider_write_frame(slot: int, value: int) -> bytes:
    """Encode a `0x81` slider-write frame.

    firmware-api §10: ``[0x81, 0x00, 0x02, 0xFF, 0xFD, slot, value]``. slot ∈
    {0,1,2}, value ∈ 0..255. Out-of-range raises ValueError so callers can
    return a clean ``invalid_filter`` to the LLM.
    """
    if slot not in (0, 1, 2):
        raise ValueError(f"slider slot must be 0..2, got {slot}")
    if not 0 <= int(value) <= 255:
        raise ValueError(f"slider value must be 0..255, got {value}")
    return encode_frame(FUNC_SLIDER, bytes([int(slot), int(value)]))


def make_button_inject_frame(button_id: int, state: int) -> bytes:
    """Encode a `0x80` remote-button frame.

    firmware-api §10: ``[0x80, 0x00, 0x02, 0xFF, 0xFD, id, state]``.
    """
    if not 0 <= int(button_id) <= 255:
        raise ValueError(f"button_id must be 0..255, got {button_id}")
    if int(state) not in (0, 1):
        raise ValueError(f"state must be 0 or 1, got {state}")
    return encode_frame(FUNC_BTN, bytes([int(button_id), int(state)]))


def make_program_upload_chunk(chunk_data: bytes, seq: int) -> bytes:
    """Encode a `0xF1` upload chunk wrapped in the standard frame envelope.

    ``seq`` is informational (passed back via on_progress) — the firmware does
    not number chunks; the wire just expects the bytes streamed in 4-byte
    chunks (see firmware-api §5). We still wrap each chunk in the standard
    header so a sniffer can demux on the air. Callers MUST ensure the *whole*
    patch passes the XOR checksum once concatenated.
    """
    if not isinstance(chunk_data, (bytes, bytearray)):
        raise TypeError("chunk_data must be bytes")
    return encode_frame(FUNC_UPLOAD, bytes(chunk_data))


def make_empty_stop_patch() -> bytes:
    """The minimal 'stop the program' patch.

    Per robustness-spec §3: "the closest wire-level stop is to upload a
    4-byte minimal patch wrapped in funcId 0xF1 that returns immediately".

    We build the smallest payload that passes the XOR check: one zero u32
    word + the checksum word that makes XOR-with-seed == 0. That's exactly
    the seed itself.
    """
    body = struct.pack("<I", 0)
    checksum = xor_checksum(body)
    body += struct.pack("<I", checksum)
    assert verify_xor_checksum(body), "empty stop patch failed self-check"
    return encode_frame(FUNC_UPLOAD, body)


def decode_sensor_frame(payload: bytes) -> tuple[str, int]:
    """Demux a single 0x83 webApp/sensor frame payload.

    Mirrors ``demuxWebAppFrames`` (firmware-api §3): a null-terminated ASCII
    variable name followed by a 2-byte little-endian value.

    Returns (name, value). Raises ValueError on malformed input.
    """
    try:
        nul = payload.index(0)
    except ValueError as exc:
        raise ValueError("sensor frame missing null terminator") from exc
    name = payload[:nul].decode("ascii", errors="replace")
    rest = payload[nul + 1 :]
    if len(rest) < 2:
        raise ValueError("sensor frame missing 2-byte value")
    (value,) = struct.unpack_from("<H", rest, 0)
    return name, value


def encode_sensor_frame(name: str, value: int) -> bytes:
    """Inverse of ``decode_sensor_frame`` — for the virtual board."""
    if not name:
        raise ValueError("sensor name must be non-empty")
    if not 0 <= int(value) <= 0xFFFF:
        raise ValueError(f"sensor value must be 0..65535, got {value}")
    payload = name.encode("ascii", errors="replace") + b"\x00" + struct.pack("<H", int(value))
    return encode_frame(FUNC_SENSOR, payload)
