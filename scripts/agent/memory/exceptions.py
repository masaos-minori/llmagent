"""scripts/agent/memory/exceptions.py

Domain exceptions for the persistent memory layer.
"""

from __future__ import annotations


class MemorySchemaError(ValueError):
    """Raised when a memory row or field fails schema validation."""


class MemoryStorageError(RuntimeError):
    """Raised when a DB write operation fails."""


class InjectionValidationError(ValueError):
    """Raised when injection inputs fail validation (e.g. empty query)."""
