"""Process-local circuit breaker primitive.

Per robustness-spec §6.4: 5 consecutive failures trip the breaker for
30 s; any call while tripped returns ``backend_circuit_open`` without
touching the network.
"""

from __future__ import annotations

import time
from dataclasses import dataclass


class CircuitOpenError(RuntimeError):
    def __init__(self, retry_in_seconds: float):
        super().__init__(
            f"Circuit open; retry in {retry_in_seconds:.1f}s."
        )
        self.retry_in_seconds = retry_in_seconds


@dataclass
class CircuitBreaker:
    threshold: int = 5
    trip_seconds: float = 30.0

    failures: int = 0
    opened_at: float = 0.0

    def is_open(self) -> bool:
        if self.opened_at == 0.0:
            return False
        if time.monotonic() - self.opened_at >= self.trip_seconds:
            # Half-open: clear state and let the next call try.
            self.opened_at = 0.0
            self.failures = 0
            return False
        return True

    def retry_in(self) -> float:
        if self.opened_at == 0.0:
            return 0.0
        return max(0.0, self.trip_seconds - (time.monotonic() - self.opened_at))

    def ensure_closed(self) -> None:
        """Raise CircuitOpenError if the breaker is tripped."""
        if self.is_open():
            raise CircuitOpenError(self.retry_in())

    def on_success(self) -> None:
        self.failures = 0
        self.opened_at = 0.0

    def on_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.opened_at = time.monotonic()
