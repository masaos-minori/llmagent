#!/usr/bin/env python3
"""scripts/agent/memory/types.py — Embedding result and failure-kind types.

The embedding path's own outcome vocabulary: `EmbeddingResult` carries one attempt's
result and `EmbeddingErrorKind` names why an attempt produced no vector.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class EmbeddingErrorKind(StrEnum):
    """Enumeration of embedding failure reasons.

    StrEnum allows: result.error_kind == "disabled" → True without .value access.
    """

    DISABLED = "disabled"
    CIRCUIT_OPEN = "circuit_open"
    TIMEOUT = "timeout"
    HTTP_ERROR = "http_error"
    INVALID_RESPONSE = "invalid_response"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class EmbeddingResult:
    """Result of an embedding generation attempt."""

    success: bool
    embedding: list[float] | None = None
    error_kind: EmbeddingErrorKind | None = None
