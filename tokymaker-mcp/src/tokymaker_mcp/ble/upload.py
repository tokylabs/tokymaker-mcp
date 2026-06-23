"""Chunked program upload over BLE (funcId 0xF1).

Implements robustness-spec §4 (upload reliability + atomic guarantee).

WIRE PROTOCOL (firmware ground truth — tokymaker-firmware/main/main.cpp
``DataFrame_t::parse``, the browser editor — public_v5/static/js/main.js
``upload``/``sendNextDataBatch``):

The firmware runs a streaming byte-by-byte parser. ONE logical frame is sent
per upload:

    [0xF1][len_hi][len_lo][~len_hi & 0xFF][~len_lo & 0xFF][patch bytes...]

where ``len = len(patch_bytes)`` (big-endian, htons in firmware). The patch
body ends with the XOR-checksum trailer word (seed 0xA50615A5).

The browser builds ``BLE_sendBuffer = makeBleFrame(0xF1, codeData)`` ONCE,
then slices THAT combined buffer into 512-byte BLE writes — *not* one frame
per write. The 0xF1 header appears at offset 0 of the very first chunk; all
subsequent chunks are pure continuation bytes from the same logical frame.

If we re-wrap every chunk with its own ``[0xF1][len][~len]`` header, the
firmware parser sees those header bytes as patch payload, dataLen counts
through them, the XOR check fails, and at worst the board flashes a corrupt
patch (= brick → recovery mode).

  * preflight: patch length ≤ ``PATCH_MAX_LEN`` (16 KB)
  * build the single wire frame ``[header || patch]``
  * split that buffer into ≤ 512 B BLE writes (configurable; matches browser)
  * per-chunk write retry: up to 3× with backoff [100, 200, 400] ms
    (firmware is stateful across chunks: re-sending a *failed* chunk is
    fine because the firmware only counts bytes received against dataLen;
    it does not de-duplicate, so retries must only be on a *failed* write,
    never on one we already saw succeed)
  * on whole-upload failure: send the empty-stop patch so the board is left
    in a defined state (atomicity guarantee, robustness-spec §3 + §4.5)
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional, Protocol

from .frames import (
    FUNC_UPLOAD,
    PATCH_MAX_LEN,
    encode_frame,
    make_empty_stop_patch,
    verify_xor_checksum,
)

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------


class PatchTooLargeError(Exception):
    """Patch exceeds PATCH_MAX_LEN (16 KB)."""


class UploadFailedError(Exception):
    """All retries exhausted. ``stopped`` indicates whether the atomic
    empty-stop patch was sent successfully."""

    def __init__(self, message: str, *, stopped: bool, chunks_sent: int):
        super().__init__(message)
        self.stopped = stopped
        self.chunks_sent = chunks_sent


# ---------------------------------------------------------------------------
# Protocol of the "client" we need
# ---------------------------------------------------------------------------


class _Writable(Protocol):
    async def write_frame(self, frame: bytes, *, timeout_s: float | None = None) -> None: ...


@dataclass
class UploadResult:
    bytes_sent: int
    elapsed_ms: int
    retries_used: int
    chunks: int
    simulated: bool = False


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


async def upload_patch(
    client: _Writable,
    patch_bin: bytes,
    *,
    chunk_size: int = 512,
    retry_backoff_ms: tuple[int, ...] = (100, 200, 400),
    per_chunk_timeout_s: float = 5.0,
    on_progress: Optional[Callable[[int, int], Awaitable[None] | None]] = None,
    simulated: bool = False,
) -> UploadResult:
    """Upload a 0xF1 patch to ``client`` in chunks with retry + atomic stop.

    ``patch_bin`` should be the *raw patch body* (4-byte aligned, ending in
    the XOR checksum word). The function wraps it for the wire.

    On success: returns ``UploadResult``.
    On size violation: raises ``PatchTooLargeError`` (no writes attempted).
    On exhausted retries: attempts a final empty-stop patch then raises
    ``UploadFailedError(stopped=...)``.
    """
    if len(patch_bin) == 0:
        raise ValueError("patch_bin is empty; pass make_empty_stop_patch() for an explicit stop")
    if len(patch_bin) > PATCH_MAX_LEN:
        raise PatchTooLargeError(
            f"patch is {len(patch_bin)} bytes, max is {PATCH_MAX_LEN} bytes ({PATCH_MAX_LEN // 1024} KB)"
        )
    if len(patch_bin) % 4 != 0:
        raise ValueError("patch_bin must be 4-byte aligned")
    if not verify_xor_checksum(patch_bin):
        # Not strictly required — the firmware will reject, but earlier is friendlier.
        log.warning("upload_patch: XOR checksum does not validate; firmware will reject")
    if chunk_size < 4 or chunk_size > 512:
        raise ValueError("chunk_size must be in [4, 512]")
    if chunk_size % 4 != 0:
        raise ValueError("chunk_size must be a multiple of 4")

    started = time.monotonic()
    # Build the single logical wire frame ONCE: [0xF1][len][~len] + patch.
    # Browser parity: main.js line 684 `BLE_sendBuffer = makeBleFrame(...)`,
    # then slices THIS combined buffer into 512B BLE writes (line 754+).
    wire = encode_frame(FUNC_UPLOAD, patch_bin)
    chunks = [wire[i : i + chunk_size] for i in range(0, len(wire), chunk_size)]
    retries_used = 0
    sent = 0

    for idx, chunk in enumerate(chunks):
        frame = chunk  # raw bytes from the single wire buffer, no re-wrapping
        delay_ms_list = list(retry_backoff_ms)
        last_exc: Optional[BaseException] = None
        for attempt in range(len(delay_ms_list) + 1):
            try:
                await client.write_frame(frame, timeout_s=per_chunk_timeout_s)
                sent += len(chunk)
                if on_progress is not None:
                    cb = on_progress(idx + 1, len(chunks))
                    if asyncio.iscoroutine(cb):
                        await cb
                break  # success
            except Exception as exc:
                last_exc = exc
                if attempt >= len(delay_ms_list):
                    # All retries exhausted on this chunk → atomic-stop, then bubble up.
                    log.error(
                        "upload_patch chunk %d/%d failed after %d retries: %r",
                        idx + 1, len(chunks), len(delay_ms_list), exc,
                    )
                    stopped = await _try_atomic_stop(client)
                    raise UploadFailedError(
                        f"chunk {idx + 1}/{len(chunks)} failed after retries: {exc!r}",
                        stopped=stopped,
                        chunks_sent=idx,
                    ) from exc
                retries_used += 1
                backoff = delay_ms_list[attempt] / 1000.0
                log.warning(
                    "upload_patch chunk %d/%d attempt %d failed (%r); retrying in %d ms",
                    idx + 1, len(chunks), attempt + 1, exc, delay_ms_list[attempt],
                )
                await asyncio.sleep(backoff)
        else:  # pragma: no cover - loop only exits via break or raise
            raise UploadFailedError(
                f"chunk {idx + 1}/{len(chunks)}: unreachable", stopped=False, chunks_sent=idx
            ) from last_exc

    elapsed_ms = int((time.monotonic() - started) * 1000)
    # Report patch bytes (excluding the 5-byte 0xF1 header) for caller-facing
    # progress — that's what robustness-spec §4 means by "bytes_sent".
    return UploadResult(
        bytes_sent=max(0, sent - 5) if sent >= 5 else 0,
        elapsed_ms=elapsed_ms,
        retries_used=retries_used,
        chunks=len(chunks),
        simulated=simulated,
    )


async def _try_atomic_stop(client: _Writable) -> bool:
    """Best-effort empty-stop after a failed upload (robustness-spec §4.5)."""
    try:
        await client.write_frame(make_empty_stop_patch(), timeout_s=2.0)
        return True
    except Exception:  # pragma: no cover - if even stop fails we just report
        log.exception("atomic empty-stop after upload failure also failed")
        return False


async def stop_program(client: _Writable) -> None:
    """Send the empty-stop patch unconditionally."""
    await client.write_frame(make_empty_stop_patch(), timeout_s=2.0)
