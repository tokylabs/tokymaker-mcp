"""URL-length preflight helper."""

from __future__ import annotations

from urllib.parse import quote


def encoded_url_length(base_url: str, cpp_source: str) -> int:
    return len(f"{base_url.rstrip('/')}/sendCode?code={quote(cpp_source)}")


def preflight_url_length(
    base_url: str, cpp_source: str, *, safety_limit_bytes: int = 7800
) -> int:
    """Return the encoded URL length; raise ``ValueError`` if it exceeds limit."""
    n = encoded_url_length(base_url, cpp_source)
    if n > safety_limit_bytes:
        raise ValueError(
            f"URL length {n} bytes exceeds safety limit {safety_limit_bytes} bytes."
        )
    return n
