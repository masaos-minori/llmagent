"""scripts/agent/tool_models.py

Immutable DTO models for the tool execution subsystem.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ToolExecutionResult:
    """Result of executing one tool call."""

    tc_id: str
    name: str
    args: dict[str, Any]
    full_text: str
    is_error: bool
    llm_text: str
