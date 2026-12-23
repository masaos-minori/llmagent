"""scripts/agent/tool_call_identity.py — call identity and retry-class classification.

The decisions that name a call and classify it live here so tool_runner keeps execution
orchestration only (ADR-018 draft, python-refactoring Path C). Private helpers whose
only callers are tool_runner and tool_state_rows.
"""

from __future__ import annotations

from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.tool_metadata import retry_policy_is_retryable

from agent.tool_policy import find_runtime_tool
from agent.tool_preparation import PreparedToolCall


def _logical_call_id(pc: PreparedToolCall) -> str:
    """The call's logical call id from the preparation-phase execution context.

    Sole key for the tool_call_state row and the audit idempotency_key field
    (mcpdl001 REQ-003): the same uuid7 the transport sends as
    X-Idempotency-Key. Nothing is derived — the old key derivations collided.
    """
    return pc.context.call_id


def _classify_retry_class(tool_name: str, registry: RuntimeToolRegistry | None) -> str:
    """Declared retry_policy decides the dedup retry class; fail-safe non_retryable."""
    tool = find_runtime_tool(registry, tool_name)
    declared = tool.retry_policy if tool is not None else None
    return "retryable" if retry_policy_is_retryable(declared) else "non_retryable"
