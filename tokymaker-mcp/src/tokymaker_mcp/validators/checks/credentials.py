"""Check 18 — WiFi credentials in plaintext."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import block_fields, block_id, blocks_of_type, finding


_PLACEHOLDER_SSIDS = {"", "YOUR_SSID", "SSID", "WIFI_SSID", "REPLACE_ME"}
_PLACEHOLDER_PWS = {"", "YOUR_PASSWORD", "PASSWORD", "WIFI_PASSWORD", "REPLACE_ME"}


def check_wifi_credentials_plaintext(ctx: ValidationContext) -> List[ValidationFinding]:
    out = []
    for b in blocks_of_type(ctx, "wifi_set"):
        f = block_fields(b)
        ssid = f.get("SSID") or f.get("NAME") or ""
        pw = f.get("PASSWORD") or f.get("PWD") or ""
        if ssid and ssid not in _PLACEHOLDER_SSIDS:
            out.append(
                finding(
                    "wifi_credentials_plaintext",
                    message=f"Real-looking SSID in XML: '{ssid}'.",
                    block_id_=block_id(b),
                    ssid_preview=ssid[:12],
                )
            )
            return out  # one finding is enough
        if pw and pw not in _PLACEHOLDER_PWS:
            out.append(
                finding(
                    "wifi_credentials_plaintext",
                    message="Real-looking WiFi password in XML.",
                    block_id_=block_id(b),
                )
            )
    return out
