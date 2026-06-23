"""BLE frame encode/decode + XOR checksum tests (Phase 6c)."""

from __future__ import annotations

import struct

import pytest

from tokymaker_mcp.ble import frames as F


def test_encode_frame_layout():
    raw = F.encode_frame(0x81, bytes([0, 200]))
    assert raw[0] == 0x81
    assert raw[1] == 0x00
    assert raw[2] == 0x02
    assert raw[3] == 0xFF
    assert raw[4] == 0xFD
    assert raw[5:] == bytes([0, 200])


def test_decode_frame_roundtrip():
    raw = F.encode_frame(0xF1, b"hello")
    f = F.decode_frame(raw)
    assert f.func_id == 0xF1
    assert f.payload == b"hello"


def test_decode_frame_complement_mismatch():
    raw = bytearray(F.encode_frame(0x80, b"\x01\x00"))
    raw[3] = 0  # break the complement
    with pytest.raises(ValueError):
        F.decode_frame(bytes(raw))


def test_decode_frame_too_short():
    with pytest.raises(ValueError):
        F.decode_frame(b"\x80")


def test_encode_frame_invalid_func_id():
    with pytest.raises(ValueError):
        F.encode_frame(-1, b"")
    with pytest.raises(ValueError):
        F.encode_frame(0x100, b"")


def test_make_slider_write_frame():
    raw = F.make_slider_write_frame(2, 128)
    f = F.decode_frame(raw)
    assert f.func_id == F.FUNC_SLIDER
    assert f.payload == bytes([2, 128])


def test_make_slider_write_frame_bad_slot():
    with pytest.raises(ValueError):
        F.make_slider_write_frame(3, 0)


def test_make_slider_write_frame_bad_value():
    with pytest.raises(ValueError):
        F.make_slider_write_frame(0, 256)


def test_make_button_inject_frame():
    raw = F.make_button_inject_frame(7, 1)
    f = F.decode_frame(raw)
    assert f.func_id == F.FUNC_BTN
    assert f.payload == bytes([7, 1])


def test_xor_checksum_alignment():
    with pytest.raises(ValueError):
        F.xor_checksum(b"\x00\x00\x00")


def test_xor_checksum_self_consistency():
    body = struct.pack("<I", 0x12345678) + struct.pack("<I", 0xCAFEBABE)
    checksum = F.xor_checksum(body)
    body2 = body + struct.pack("<I", checksum)
    assert F.verify_xor_checksum(body2)


def test_empty_stop_patch_self_check():
    patch = F.make_empty_stop_patch()
    f = F.decode_frame(patch)
    assert f.func_id == F.FUNC_UPLOAD
    # The decoded payload is the patch body (header stripped).
    assert F.verify_xor_checksum(f.payload)


def test_sensor_frame_roundtrip():
    frame = F.encode_sensor_frame("temp", 1234)
    decoded = F.decode_frame(frame)
    assert decoded.func_id == F.FUNC_SENSOR
    name, value = F.decode_sensor_frame(decoded.payload)
    assert name == "temp"
    assert value == 1234


def test_decode_sensor_frame_missing_null():
    with pytest.raises(ValueError):
        F.decode_sensor_frame(b"nonull")
