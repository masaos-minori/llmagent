"""scripts/agent/session_lifecycle.py

Session-lifecycle state operations on AgentContext — per-session counter reset
and MCP correlation refresh, shared by the services and startup layers.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from agent.context import AgentContext


def reset_session_stats(ctx: AgentContext) -> None:
    """Reset every per-session counter (all ``RuntimeStats`` fields) to fresh values.

    Delegates to ``RuntimeStats.reset_session()`` - the single declaration of the
    per-session set. Token counters become not-measured (``None``). Used by
    conversation_service.clear_conversation, SessionTransitionService._commit /
    _commit_clear, and the startup path in repl_input_loop.
    """
    ctx.stats.reset_session()


def refresh_session_correlation(ctx: AgentContext) -> None:
    """Refresh the MCP transport correlation id after a session-id change.

    MUST be called by every flow that sets or changes the active session id: startup
    (ReplInputLoop.run), session restore, and new-session clear. No-op when MCP tools
    are disabled (tools is None) or the session id is not yet assigned.
    """
    if ctx.services_required.tools is not None and ctx.session.session_id is not None:
        ctx.services_required.tools.set_session_id(str(ctx.session.session_id))
