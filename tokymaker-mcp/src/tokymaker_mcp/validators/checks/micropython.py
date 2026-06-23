"""MicroPython carrier note."""

from __future__ import annotations

from typing import List

from ..xml_validator import ValidationContext, ValidationFinding
from ._helpers import blocks_of_type, finding


def check_toky_micropython_present(ctx: ValidationContext) -> List[ValidationFinding]:
    if blocks_of_type(ctx, "toky_micropython"):
        return [
            finding(
                "toky_micropython_present",
                message="Program contains `toky_micropython` — downstream checks are best-effort.",
            )
        ]
    return []
