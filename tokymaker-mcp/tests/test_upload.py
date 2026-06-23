"""Chunked upload — happy path, retry, atomic-stop fallback, preflight."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

import pytest

from tokymaker_mcp.ble import frames as F
from tokymaker_mcp.ble.upload import (
    PatchTooLargeError,
    UploadFailedError,
    upload_patch,
)


def _make_valid_patch(n_words: int = 16) -> bytes:
    body = bytes()
    for i in range(n_words):
        body += struct.pack("<I", i + 1)
    body += struct.pack("<I", F.xor_checksum(body))
    return body


@dataclass
class FakeClient:
    fail_chunk_indices: set[int] = field(default_factory=set)  # indices that always fail
    fail_first_n: int = 0  # transiently fail this many writes total
    writes: list[bytes] = field(default_factory=list)
    _seen_writes: int = 0

    async def write_frame(self, frame: bytes, *, timeout_s: float | None = None) -> None:
        idx = len(self.writes)
        if idx in self.fail_chunk_indices:
            raise TimeoutError(f"injected failure at chunk {idx}")
        if self._seen_writes < self.fail_first_n:
            self._seen_writes += 1
            raise TimeoutError(f"transient failure {self._seen_writes}")
        self.writes.append(frame)


@pytest.mark.asyncio
async def test_upload_happy_path():
    patch = _make_valid_patch(64)
    client = FakeClient()
    result = await upload_patch(client, patch, chunk_size=64, per_chunk_timeout_s=1.0)
    assert result.bytes_sent == len(patch)
    assert result.chunks > 1
    assert result.retries_used == 0


@pytest.mark.asyncio
async def test_upload_progress_callback():
    patch = _make_valid_patch(32)
    client = FakeClient()
    seen = []

    async def cb(done, total):
        seen.append((done, total))

    await upload_patch(client, patch, chunk_size=64, on_progress=cb, per_chunk_timeout_s=1.0)
    assert seen
    assert seen[-1][0] == seen[-1][1]


@pytest.mark.asyncio
async def test_upload_transient_retry_succeeds():
    patch = _make_valid_patch(16)
    client = FakeClient(fail_first_n=2)
    result = await upload_patch(
        client, patch, chunk_size=64,
        retry_backoff_ms=(1, 1, 1), per_chunk_timeout_s=1.0,
    )
    assert result.retries_used == 2


@pytest.mark.asyncio
async def test_upload_all_retries_fail_atomic_stop():
    patch = _make_valid_patch(16)
    # The first chunk fails forever (index 0).
    client = FakeClient(fail_chunk_indices={0})

    with pytest.raises(UploadFailedError) as exc_info:
        await upload_patch(
            client, patch, chunk_size=64,
            retry_backoff_ms=(1, 1, 1), per_chunk_timeout_s=0.1,
        )
    # The atomic-stop attempt should still have run.
    # That's its own write (fails too because we keep failing index 0).
    assert exc_info.value.chunks_sent == 0


@pytest.mark.asyncio
async def test_upload_atomic_stop_succeeds_when_only_data_chunks_fail():
    patch = _make_valid_patch(64)

    # Fail every "data" chunk write but allow the *next* write after.
    @dataclass
    class FailDataChunks:
        writes: list[bytes] = field(default_factory=list)
        failed_enough: bool = False
        fails: int = 0

        async def write_frame(self, frame: bytes, *, timeout_s: float | None = None) -> None:
            # All data chunks (4 retries each across 4+ chunks) fail.
            if not self.failed_enough:
                self.fails += 1
                if self.fails >= 4:
                    self.failed_enough = True
                raise TimeoutError("simulated chunk failure")
            self.writes.append(frame)

    client = FailDataChunks()
    with pytest.raises(UploadFailedError) as exc_info:
        await upload_patch(
            client, patch, chunk_size=64,
            retry_backoff_ms=(1, 1, 1), per_chunk_timeout_s=0.1,
        )
    assert exc_info.value.stopped is True
    # The empty-stop write got through.
    assert len(client.writes) == 1


@pytest.mark.asyncio
async def test_upload_patch_too_large():
    huge = b"\x00" * (F.PATCH_MAX_LEN + 4)
    client = FakeClient()
    with pytest.raises(PatchTooLargeError):
        await upload_patch(client, huge)
    assert client.writes == []


@pytest.mark.asyncio
async def test_upload_rejects_unaligned_patch():
    client = FakeClient()
    with pytest.raises(ValueError):
        await upload_patch(client, b"\x00\x00\x00")


@pytest.mark.asyncio
async def test_upload_rejects_empty():
    client = FakeClient()
    with pytest.raises(ValueError):
        await upload_patch(client, b"")


@pytest.mark.asyncio
async def test_upload_chunk_size_bounds():
    patch = _make_valid_patch(8)
    client = FakeClient()
    with pytest.raises(ValueError):
        await upload_patch(client, patch, chunk_size=2)
    with pytest.raises(ValueError):
        await upload_patch(client, patch, chunk_size=600)


@pytest.mark.asyncio
async def test_upload_chunk_size_must_be_multiple_of_4():
    patch = _make_valid_patch(8)
    client = FakeClient()
    with pytest.raises(ValueError):
        await upload_patch(client, patch, chunk_size=7)


@pytest.mark.asyncio
async def test_upload_chunk_count_correct():
    patch = _make_valid_patch(64)  # 256 + 4 = 260 bytes
    client = FakeClient()
    result = await upload_patch(client, patch, chunk_size=64, per_chunk_timeout_s=1.0)
    assert result.chunks == 5  # 260 / 64 round up


@pytest.mark.asyncio
async def test_upload_browser_parity_golden_wire_sequence():
    """Phase 6h golden test: the bytes we emit MUST match what the browser
    editor's ``upload`` / ``sendNextDataBatch`` writes for the same patch.

    Browser sequence (public_v5/static/js/main.js lines 684 / 754+):
      1. BLE_sendBuffer = makeBleFrame(0xF1, codeData)
         → ``[0xF1][len_hi][len_lo][~len_hi][~len_lo] + codeData``
      2. slice BLE_sendBuffer into 512-byte chunks, writeValue each in order.

    Anti-regression for the per-chunk re-wrapping bug that bricked real boards.
    """
    # Build a 4000-byte patch (matches the bug-report scenario).
    body_words = 999  # 999 u32 = 3996 bytes of body
    body = b"".join(struct.pack("<I", i ^ 0xDEADBEEF) for i in range(body_words))
    body += struct.pack("<I", F.xor_checksum(body))  # +4 → 4000 bytes total
    assert len(body) == 4000
    assert F.verify_xor_checksum(body)

    client = FakeClient()
    result = await upload_patch(client, body, chunk_size=512, per_chunk_timeout_s=1.0)

    # Reconstruct the wire stream from the writes.
    wire = b"".join(client.writes)

    # First 5 bytes: 0xF1 header with len = 4000 (big-endian) and complement.
    assert wire[0] == 0xF1
    assert wire[1] == (4000 >> 8) & 0xFF  # 0x0F
    assert wire[2] == 4000 & 0xFF          # 0xA0
    assert wire[3] == (~wire[1]) & 0xFF    # 0xF0
    assert wire[4] == (~wire[2]) & 0xFF    # 0x5F
    # Bytes 5..4005 are the patch body verbatim.
    assert wire[5:5 + len(body)] == body
    # Nothing trailing.
    assert len(wire) == 5 + len(body)

    # Chunk shape: 5 + 4000 = 4005 bytes → 7 chunks of 512 + 1 of 421.
    # That's 8 BLE writes — same number the browser would issue.
    assert len(client.writes) == 8
    assert all(len(c) == 512 for c in client.writes[:-1])
    assert len(client.writes[-1]) == 4005 - 7 * 512  # 421

    # Reported bytes_sent excludes the 5-byte 0xF1 header.
    assert result.bytes_sent == len(body)


@pytest.mark.asyncio
async def test_upload_marks_simulated_flag():
    patch = _make_valid_patch(8)
    client = FakeClient()
    result = await upload_patch(client, patch, chunk_size=64, simulated=True)
    assert result.simulated is True
