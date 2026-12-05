#!/usr/bin/env python3
"""scripts/agent/memory/types.py

Data types for the persistent semantic memory layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class SourceType(StrEnum):
    """Taxonomy of memory source types.

    StrEnum allows: SourceType.RULE == "rule" → True, enabling comparison
    with string literals without explicit .value access.
    """

    CONVERSATION = "conversation"
    DECISION = "decision"
    RULE = "rule"
    FAILURE = "failure"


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
