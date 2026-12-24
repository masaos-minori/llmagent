"""scripts/agent/services/session_restore.py

Session restore builder — rebuild the history of a stored session off to the side.

The live context is never written here; the transition service commits the result.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, cast

from agent.context import ConversationState
from agent.history import is_conversation_summary
from agent.services.exceptions import SessionNoMessagesError, SessionNotFoundError
from agent.services.models import SessionRestoreResult

if TYPE_CHECKING:
    from shared.types import LLMMessage

    from agent.context import AgentContext

logger = logging.getLogger(__name__)

# Identifiable signature written into tool-result rows synthesized at load
# time for assistant tool_calls that were never answered (interrupted turn).
INTERRUPTED_TOOL_CALL_MARKER = (
    "[interrupted] tool call did not complete before session termination"
)


def _scan_tool_run(
    messages: list[LLMMessage], start: int
) -> tuple[int, set[str], dict[str, str]]:
    """Scan the tool rows from *start*; return the end index, answered ids, and names."""
    answered: set[str] = set()
    names: dict[str, str] = {}
    end = start
    while end < len(messages) and messages[end].get("role") == "tool":
        tool_call_id = messages[end].get("tool_call_id")
        if tool_call_id is not None:
            answered.add(tool_call_id)
            name = messages[end].get("name")
            if name is not None:
                names[tool_call_id] = name
        end += 1
    return end, answered, names


def _interrupted_rows(
    tool_calls: list[Any], answered: set[str], names: dict[str, str]
) -> list[LLMMessage]:
    """Build a marker tool row for every called id that has no answer."""
    rows: list[LLMMessage] = []
    for tool_call in tool_calls:
        tool_call_id = tool_call["id"]
        if tool_call_id in answered:
            continue
        row: LLMMessage = {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": INTERRUPTED_TOOL_CALL_MARKER,
        }
        name = names.get(tool_call_id)
        if name is not None:
            row["name"] = name
        rows.append(row)
    return rows


def repair_orphan_tool_calls(
    messages: list[LLMMessage],
    session_id: int,
) -> list[LLMMessage]:
    """Pair assistant tool_calls rows with tool-result rows at load time.

    For every assistant row carrying ``tool_calls``, the immediately following
    contiguous ``role="tool"`` run answers some of the called ids; unanswered
    ids get a synthesized tool row (marker constant content) appended right
    after the run, mirroring ``tool_preparation._reject`` synthetic failures.
    Pure function over the fetched list: no DB write, so a second load
    reproduces identical output.

    Returns the repaired list. Logs one warning with the session id and total
    synthesized count when nonzero.
    """
    repaired: list[LLMMessage] = []
    total_synthesized = 0
    i = 0
    n = len(messages)
    while i < n:
        msg = messages[i]
        if msg.get("role") == "assistant" and msg.get("tool_calls"):
            j, answered, names = _scan_tool_run(messages, i + 1)
            repaired.append(msg)
            repaired.extend(messages[i + 1 : j])
            rows = _interrupted_rows(msg["tool_calls"], answered, names)
            repaired.extend(rows)
            total_synthesized += len(rows)
            i = j
            continue
        repaired.append(msg)
        i += 1
    if total_synthesized:
        logger.warning(
            "Session %s repaired %d orphaned tool call(s) at load",
            session_id,
            total_synthesized,
        )
    return repaired


def _restored_summary_msgs(
    repaired: list[LLMMessage], session_id: int
) -> list[LLMMessage]:
    """Return the canonical summary row to re-insert after the prompt, or [].

    Keeps the last summary-shaped row (the most recent compression) and warns
    once when older extra summary rows are dropped (Plan: single-summary rule).
    The row is rebuilt with only ``role``/``content`` so it carries no stored
    markers (untrusted-restore).
    """
    summary_rows = [m for m in repaired if is_conversation_summary(m)]
    if len(summary_rows) > 1:
        logger.warning(
            "Session %s dropped %d extra summary row(s); kept the most recent",
            session_id,
            len(summary_rows) - 1,
        )
    return (
        [{"role": "system", "content": summary_rows[-1]["content"]}]
        if summary_rows
        else []
    )


@dataclass(frozen=True)
class RestoredSessionState:
    """State rebuilt from a stored session, ready to be committed atomically.

    Built off to the side: producing it never touches the live context.
    """

    result: SessionRestoreResult
    history: tuple[LLMMessage, ...]


async def _validated_history(candidate: list[LLMMessage]) -> list[LLMMessage]:
    """Run ``candidate`` through the untrusted-restore validation on a scratch state."""
    scratch = ConversationState()
    await scratch.replace_history(candidate)
    return list(scratch.history)


async def restore_session(ctx: AgentContext, session_id: int) -> RestoredSessionState:
    """Build the restored state of a stored session without mutating ``ctx``.

    The caller (``SessionTransitionService``) commits the returned state. Reads
    only: the live history, session id, correlation id and statistics
    are never written here.

    Raises SessionNotFoundError when the session does not exist.
    Raises SessionNoMessagesError when the session exists but has no messages.
    """
    messages, session_found = ctx.session.fetch_messages(session_id)
    if not session_found:
        raise SessionNotFoundError(f"Session {session_id} not found.")
    if not messages:
        raise SessionNoMessagesError(f"Session {session_id} has no messages.")
    # Pair orphaned tool_calls rows so the restored history is always well-formed.
    repaired = repair_orphan_tool_calls(messages, session_id)
    candidate: list[LLMMessage] = repaired
    if ctx.conv.system_prompt_content:
        system_msgs: list[LLMMessage] = cast(
            "list[LLMMessage]",
            [{"role": "system", "content": ctx.conv.system_prompt_content}],
        )
        non_system = [m for m in repaired if m["role"] != "system"]
        candidate = (
            system_msgs + _restored_summary_msgs(repaired, session_id) + non_system
        )
    history = await _validated_history(candidate)
    logger.info("Session %s loaded: %s messages", session_id, len(messages))
    result = SessionRestoreResult(
        session_id=session_id,
        fetched=len(messages),
        synthesized=len(repaired) - len(messages),
        dropped=len(candidate) - len(history),
        restored=len(history),
    )
    return RestoredSessionState(result=result, history=tuple(history))
