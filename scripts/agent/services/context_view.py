"""scripts/agent/services/context_view.py

Context state aggregation service for /context command.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator, Mapping
from typing import TYPE_CHECKING, Any

from shared.git_helper import get_repo_info
from shared.json_utils import serialized_length, tool_call_serialized_length
from shared.token_estimation import RATIO_SYSTEM, RATIO_TEXT, RATIO_TOOL_CALL
from shared.types import LLMMessage

from agent.services.exceptions import ContextStateBuildError
from agent.services.models import ContextBudget, ContextStateView

if TYPE_CHECKING:
    from agent.context import AgentContext


def _int_safe(obj: object | None, attr: str, default: int = 0) -> int:
    """Return int(getattr(obj, attr)) if obj is not None, else default.

    Handles MagicMock and other non-numeric types gracefully.
    """
    if obj is None:
        return default
    val = getattr(obj, attr, None)
    if val is None:
        return default
    # Only accept actual int values; reject MagicMock, float, etc.
    if not isinstance(val, int):
        return default
    return val


def _int_or_none_safe(obj: object | None, attr: str) -> int | None:
    """Return int(getattr(obj, attr)) when it is a real int, else None.

    Used for the effective budget values, where an unresolved value is reported as
    ``None`` rather than as zero, so a reader can tell that nothing was resolved.
    """
    val = _int_safe(obj, attr, -1)
    return val if val >= 0 else None


def _iter_message_parts(
    messages: list[LLMMessage],
) -> Iterator[tuple[str, str, list[Any]]]:
    """Yield (role, text, tool_calls) for each message, normalizing missing/non-str content."""
    for m in messages:
        role = m.get("role", "")
        content_raw = m.get("content")
        text = content_raw if isinstance(content_raw, str) else ""
        tool_calls = m.get("tool_calls") or []
        yield role, text, tool_calls


def budget_breakdown(messages: list[LLMMessage]) -> ContextBudget:
    """Compute per-category character counts (system / history / tool_messages)."""
    system = 0
    history = 0
    tool_messages = 0
    for role, text, tool_calls in _iter_message_parts(messages):
        if role == "system":
            system += len(text)
        elif role == "tool":
            tool_messages += len(text)
        elif role == "assistant":
            history += len(text)
            if tool_calls:
                tool_messages += serialized_length(tool_calls)
        else:
            history += len(text)
    return ContextBudget(system=system, history=history, tool_messages=tool_messages)


def _category_percentages(
    counts: Mapping[str, int | None],
    window: int | None,
) -> dict[str, int]:
    """Share of the effective window for each category the view has a count for.

    Only the categories this module owns are reported: the view does not receive the
    per-category counts of the memory stages, so nothing is invented for them, and a
    category with no content contributes nothing. An empty ``counts`` or an unresolved
    window yields an empty mapping, so an enabled section that has not run a turn yet
    stays the empty form rather than raising.
    """
    if not window:
        return {}
    return {
        name: round(count / window * 100)
        for name, count in counts.items()
        if count is not None
    }


def _build_budget(
    messages: list[LLMMessage],
    token_is_exact: bool,
    *,
    window: int | None = None,
    reserve: int | None = None,
    margin: int | None = None,
) -> ContextBudget:
    """Build ContextBudget with optional token breakdown.

    When ``token_is_exact`` is True (LLM usage or /tokenize provided exact counts),
    only character breakdown is returned.  When False, category-aware token
    estimates are included alongside character counts.

    ``reserve`` and ``margin`` are the effective values the caller resolved; this module
    does not derive them. Percentages come from the counts available here, so they are
    populated only on the estimate path, and the caller reports the exactness through
    ``ContextStateView.token_is_exact``.
    """
    char_budget = budget_breakdown(messages)
    if token_is_exact:
        return dataclasses.replace(
            char_budget, token_reserve=reserve, token_margin=margin
        )
    ts, th, tt = _token_breakdown(messages)
    counts = {
        "system": ts,
        "history": th,
        "tool_messages": tt,
    }
    return ContextBudget(
        system=char_budget.system,
        history=char_budget.history,
        tool_messages=char_budget.tool_messages,
        token_system=ts,
        token_history=th,
        token_tool_messages=tt,
        token_reserve=reserve,
        token_margin=margin,
        percentages=_category_percentages(counts, window),
    )


def _token_breakdown(
    messages: list[LLMMessage],
) -> tuple[int | None, int | None, int | None]:
    """Estimate per-category token counts using category-aware ratios.

    Returns ``(token_system, token_history, token_tool_messages)`` or
    ``(None, None, None)`` when there is no content to estimate.

    Maps the internal token estimator categories (text, tool_calls, system)
    to budget display categories (system, history, tool_messages):

    - system → system
    - text from user/assistant/tool → history or tool_messages by role
    - tool_calls JSON → tool_messages
    """
    sys_tokens = 0
    hist_tokens = 0
    tool_tokens = 0

    for role, text, tool_calls in _iter_message_parts(messages):
        if role == "system":
            if text:
                sys_tokens += int(len(text) / RATIO_SYSTEM)
        elif role == "assistant" and tool_calls:
            if text:
                hist_tokens += int(len(text) / RATIO_TEXT)
            for tc in tool_calls:
                tool_tokens += int(tool_call_serialized_length(tc) / RATIO_TOOL_CALL)
        elif role == "tool":
            if text:
                tool_tokens += int(len(text) / RATIO_TEXT)
        else:
            # user, assistant (text-only)
            if text:
                hist_tokens += int(len(text) / RATIO_TEXT)

    return sys_tokens or None, hist_tokens or None, tool_tokens or None


def _format_memory_status(ctx: AgentContext) -> str:
    """Return a one-line summary of the memory layer state."""
    from agent.memory.count_ops import count_by_type, count_entries

    if ctx.services_required.memory is None:
        return "disabled"
    store = ctx.services_required.memory.store
    by_type = count_by_type(db_config=ctx.cfg.db)
    return (
        f"enabled (entries={count_entries(db_config=ctx.cfg.db)},"
        f" semantic={by_type.get('semantic', 0)},"
        f" episodic={by_type.get('episodic', 0)},"
        f" vec_entries={store.count_vec()})"
    )


def format_repository_context_status(ctx: AgentContext) -> str:
    """Return a one-line summary of the Repository Context aggregate state.

    Counts and sizes only: no source path, no content, and no secret value (REQ-004). The
    snapshot is read through the read-only accessor on `AgentContext`, so this module never
    rebuilds it and never reads package internals. A section that is enabled but has not
    run a turn yet has no snapshot, so the formatter reports the empty form rather than
    raising; the value is the same shape as `mem_status` because the print block writes one
    string per label.
    """
    if not ctx.cfg.repository_context.repository_context_enabled:
        return "disabled"
    snapshot = ctx.repository_context
    if snapshot is None:
        return "enabled (not loaded)"
    return f"enabled (sources={snapshot.source_count}, chars={snapshot.aggregate_size})"


def _extract_sys_preview(messages: list[LLMMessage]) -> str:
    """Extract a short preview from the first system message."""
    for m in messages:
        if m["role"] == "system":
            content_raw = m.get("content")
            return content_raw[:80] if isinstance(content_raw, str) else ""
    return ""


def collect_context_state(
    ctx: AgentContext,
    *,
    window: int | None = None,
    reserve: int | None = None,
    margin: int | None = None,
) -> ContextStateView:
    """Aggregate runtime context data for /context display.

    The effective budget values come from the frozen snapshot on the context, which is
    already resolved, or from the values the caller passes; this module does not resolve or
    derive configuration itself.

    Raises ContextStateBuildError when hist_mgr is not configured.
    """
    if ctx.services_required.hist_mgr is None:
        raise ContextStateBuildError("hist_mgr is not configured")
    history = ctx.conv.history
    total_chars = ctx.services_required.hist_mgr.count_chars(history)
    compress_count = ctx.services_required.hist_mgr.stat_compress_count
    fallback_truncate_count = (
        ctx.services_required.hist_mgr.stat_fallback_truncate_count
    )
    token_is_exact = ctx.stats.stat_input_tokens is not None
    token_estimate = ctx.services_required.hist_mgr.count_tokens(
        history, ctx.stats.stat_input_tokens
    )
    effective_window = (
        window
        if window is not None
        else _int_or_none_safe(ctx.cfg.llm, "llm_context_window_tokens")
    )
    effective_reserve = (
        reserve
        if reserve is not None
        else _int_or_none_safe(ctx.cfg.llm, "llm_response_reserve_tokens")
    )
    effective_margin = (
        margin
        if margin is not None
        else _int_or_none_safe(ctx.cfg.llm, "llm_safety_margin_tokens")
    )
    repo_result = get_repo_info()
    return ContextStateView(
        total_chars=total_chars,
        compress_limit=ctx.cfg.llm.context_char_limit,
        n_msgs=len(history),
        sys_preview=_extract_sys_preview(history),
        compress_count=compress_count,
        fallback_truncate_count=fallback_truncate_count,
        partial_completions=_int_safe(ctx.stats, "stat_partial_completions", 0),
        token_is_exact=token_is_exact,
        token_estimate=token_estimate,
        token_limit=ctx.cfg.llm.context_token_limit,
        tokenize_configured=bool(ctx.cfg.llm.tokenize_url),
        mem_status=_format_memory_status(ctx),
        repo_status=format_repository_context_status(ctx),
        git_branch=repo_result.data["branch"]
        if (repo_result.success and repo_result.data)
        else None,
        git_commit=repo_result.data["commit"]
        if (repo_result.success and repo_result.data)
        else None,
        breakdown=_build_budget(
            history,
            token_is_exact,
            window=effective_window,
            reserve=effective_reserve,
            margin=effective_margin,
        ),
    )
