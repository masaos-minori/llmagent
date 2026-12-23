"""tests/agent/_approval_decision.py

Boolean view of the approval decision for tests.
"""

from __future__ import annotations

from typing import Any

from agent.context import AgentContext
from agent.tool_approval import _decide_approval


async def approval_allows(
    ctx: AgentContext,
    tool_name: str,
    args: dict[str, Any],
    idempotency_key: str = "",
) -> bool:
    """Return True when _decide_approval yields a decision for the call."""
    return await _decide_approval(ctx, tool_name, args, idempotency_key) is not None
