"""scripts/agent/context_payload.py — Caller side of context assembly.

The caller's side of the assembly function (ADR-021): collects the inputs from the
context, runs the summary step when the assembly asks for it, and stores the new
reduction state through the turn's persistence boundary.
"""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import TYPE_CHECKING, Any

from shared.token_counter import (
    TokenizerUnavailableError,
    get_exact_request_token_count,
    get_exact_token_count,
)
from shared.types import LLMMessage

from agent.context_assembly import (
    STAGE_DROP,
    STAGE_SUMMARY,
    AssemblyInputs,
    AssemblyLimits,
    AssemblyResult,
    SummaryStep,
    TokenCounter,
    assemble_context,
    compactable_rows,
)
from agent.context_budget import REASON_TOKENIZER_FAILURE
from agent.diagnostic_store import DiagnosticStore
from agent.history import HistoryCompressionError
from agent.reduction_state import ReductionState, stored_row_count
from agent.session_persister import LogWarningSink, SessionPersister

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.turn_persistence import TurnPersistence

logger = logging.getLogger(__name__)


def token_counter(ctx: AgentContext) -> TokenCounter:
    """Return the exact counter of this deployment's tokenizer."""
    url = ctx.cfg.llm.tokenize_url

    async def request(messages: list[LLMMessage], tools: list[dict[str, Any]]) -> int:
        http = ctx.services_required.http
        if http is None:
            raise TokenizerUnavailableError(REASON_TOKENIZER_FAILURE)
        return await get_exact_request_token_count(
            messages, tools, url, http, reason=REASON_TOKENIZER_FAILURE
        )

    async def messages(rows: list[LLMMessage]) -> int:
        http = ctx.services_required.http
        if http is None:
            raise TokenizerUnavailableError(REASON_TOKENIZER_FAILURE)
        return await get_exact_token_count(
            rows, url, http, reason=REASON_TOKENIZER_FAILURE
        )

    return TokenCounter(request=request, messages=messages)


async def _zero_request(messages: list[LLMMessage], tools: list[dict[str, Any]]) -> int:
    return 0


async def _zero_messages(rows: list[LLMMessage]) -> int:
    return 0


# Used when nothing can be measured: the payload is built without further reduction
# and the budget check, which needs the same tokenizer, fails the call closed.
_UNMEASURED = TokenCounter(request=_zero_request, messages=_zero_messages)


def _limits(ctx: AgentContext) -> AssemblyLimits:
    cfg = ctx.cfg.llm
    window = cfg.llm_context_window_tokens or 0
    return AssemblyLimits(
        input_limit=window
        - (cfg.llm_response_reserve_tokens or 0)
        - (cfg.llm_safety_margin_tokens or 0),
        high_watermark=cfg.context_high_watermark,
        low_watermark=cfg.context_low_watermark,
        protected_tokens=cfg.context_protected_tokens,
        summary_reserve=cfg.llm_compress_max_tokens,
    )


async def _extract_before_coverage(
    ctx: AgentContext, boundary: TurnPersistence
) -> None:
    """Extract memories from the earlier turns' rows before a summary covers them."""
    session_id = ctx.session.session_id
    if session_id is None:
        return
    store = ctx.diagnostics or DiagnosticStore(
        diagnostics_cfg=ctx.cfg.diagnostics, db_config=ctx.cfg.db
    )
    persister = SessionPersister(
        ctx, store, LogWarningSink(), capacity=ctx.capacity_monitor.tracker
    )
    await persister.persist_rows_before_coverage(
        session_id, boundary.turn_start_message_id, ctx.turn.current_turn_id
    )


async def _summarize(
    ctx: AgentContext,
    state: ReductionState,
    rows: list[LLMMessage],
    boundary: TurnPersistence,
) -> ReductionState | None:
    """Return the state with *rows* covered by a new summary, or None."""
    hist_mgr = ctx.services_required.hist_mgr
    if hist_mgr is None:
        return None
    await _extract_before_coverage(ctx, boundary)
    summary = await hist_mgr.summarize(state.summary, rows)
    if summary is None:
        return None
    return replace(
        state,
        summary=summary,
        covered_rows=state.covered_rows + stored_row_count(rows),
    )


async def build_payload(
    ctx: AgentContext,
    tool_defs: list[dict[str, Any]],
    *,
    boundary: TurnPersistence,
    control_entry: LLMMessage | None = None,
) -> list[LLMMessage]:
    """Return the messages to send, storing any reduction made on the way."""
    inputs = AssemblyInputs(
        history=ctx.conv.history,
        state=ctx.conv.reduction,
        memory_entries=ctx.turn.memory_entries,
        reference_sections=ctx.turn.reference_sections,
        control_entry=control_entry,
        tool_defs=tool_defs,
        memory_dropped=ctx.turn.memory_dropped,
        sections_dropped=ctx.turn.sections_dropped,
    )
    limits = _limits(ctx)
    counter = token_counter(ctx)
    try:
        result = await assemble_context(inputs, limits, counter)
        if result.rows_to_summarize:
            result = await _assemble_with_summary(
                ctx, inputs, result, limits, counter, boundary
            )
    except TokenizerUnavailableError as exc:
        logger.warning("Context assembly could not measure the payload: %s", exc)
        result = await assemble_context(inputs, limits, _UNMEASURED)
    await _store(ctx, result, boundary)
    return result.messages


async def _assemble_with_summary(
    ctx: AgentContext,
    inputs: AssemblyInputs,
    first: AssemblyResult,
    limits: AssemblyLimits,
    counter: TokenCounter,
    boundary: TurnPersistence,
) -> AssemblyResult:
    summarized = await _summarize(ctx, first.state, first.rows_to_summarize, boundary)
    step = SummaryStep.FAILED if summarized is None else SummaryStep.DONE
    second = await assemble_context(
        replace(
            inputs,
            state=summarized or first.state,
            memory_dropped=first.memory_dropped,
            sections_dropped=first.sections_dropped,
        ),
        limits,
        counter,
        step,
    )
    removed = dict(first.report.removed)
    for stage, count in second.report.removed.items():
        removed[stage] = removed.get(stage, 0) + count
    if summarized is not None:
        removed[STAGE_SUMMARY] = len(first.rows_to_summarize)
    return replace(second, report=replace(second.report, removed=removed))


async def _store(
    ctx: AgentContext, result: AssemblyResult, boundary: TurnPersistence
) -> None:
    before = ctx.conv.reduction
    ctx.conv.reduction = result.state
    ctx.conv.last_assembly = result.report
    ctx.turn.memory_dropped = result.memory_dropped
    ctx.turn.sections_dropped = result.sections_dropped
    if result.report.removed:
        logger.info("Context reduced: %s", result.report.removed)
    hist_mgr = ctx.services_required.hist_mgr
    if STAGE_DROP in result.report.removed and hist_mgr is not None:
        hist_mgr.stat_fallback_truncate_count += 1
    await boundary.save_reduction(before, result.state)


async def compact(ctx: AgentContext, boundary: TurnPersistence) -> int:
    """Move every unprotected earlier turn into the summary; return the row count.

    Returns 0 when there is nothing to move. Raises HistoryCompressionError when no
    summary can be produced, leaving the state unchanged.
    """
    state = ctx.conv.reduction
    try:
        rows = await compactable_rows(
            ctx.conv.history,
            state,
            ctx.cfg.llm.context_protected_tokens,
            token_counter(ctx),
        )
    except TokenizerUnavailableError as exc:
        raise HistoryCompressionError(str(exc)) from exc
    if not rows:
        return 0
    summarized = await _summarize(ctx, state, rows, boundary)
    if summarized is None:
        raise HistoryCompressionError("no summary could be produced")
    ctx.conv.reduction = summarized
    await boundary.save_reduction(state, summarized)
    return len(rows)
