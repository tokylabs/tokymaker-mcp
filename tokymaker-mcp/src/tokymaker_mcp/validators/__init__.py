"""Phase 6b validator package.

Public surface:

- :class:`ValidationFinding`
- :class:`ValidationResult`
- :class:`ValidationContext`
- :func:`validate`
"""

from .xml_validator import (
    ValidationContext,
    ValidationFinding,
    ValidationOptions,
    ValidationResult,
    validate,
)

__all__ = [
    "ValidationContext",
    "ValidationFinding",
    "ValidationOptions",
    "ValidationResult",
    "validate",
]
