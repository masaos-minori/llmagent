#!/usr/bin/env python3
"""scripts/agent/context_budget_gate.py

Context-budget gate — the single enforcement point: the final payload is measured and evaluated
immediately before every `llm.stream()` await, so an oversized payload is rejected before
a request is sent. `check_final_payload_budget` is the only public entry point and the
module keeps no state between calls. The point performs no reduction itself, because the
reduction stages belong to the memory, selector and history owners, so a payload that
would need one does not fit and fails closed.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING, Any

from shared.json_utils import dumps
from shared.token_counter import (
    TokenizerUnavailableError,
    get_exact_request_token_count,
    get_exact_token_count,
)
from shared.types import LLMMessage

from agent.context_budget import (
    REASON_IRREDUCIBLE_OVERFLOW,
    REASON_MODEL_LIMIT_FAILURE,
    REASON_TOKENIZER_FAILURE,
    BudgetCategory,
    BudgetCounts,
    BudgetResult,
    evaluate_budget,
)
from agent.memory.snippet_filter import MEMORY_BLOCK_HEADER
from agent.repository_context import BLOCK_START
from agent.turn_result import ContextBudgetExceededError

if TYPE_CHECKING:
    from agent.context import AgentContext

logger = logging.getLogger(__name__)


def _payload_category_groups(
    history: list[LLMMessage],
) -> dict[BudgetCategory, list[LLMMessage]]:
    """Group the outgoing messages by budget category.

    Both injected blocks arrive as system-role messages, so the block markers of the
    owning modules are what separates Repository Context from Episodic Memory here.
    Empty groups are not created.
    """
    current_input_index = -1
    for index in range(len(history) - 1, -1, -1):
        if history[index].get("role") == "user":
            current_input_index = index
            break

    groups: dict[BudgetCategory, list[LLMMessage]] = {}
    for index, message in enumerate(history):
        category = _message_category(message, index, current_input_index)
        groups.setdefault(category, []).append(message)
    return groups


def _message_category(
    message: LLMMessage, index: int, current_input_index: int
) -> BudgetCategory:
    """Attribute one message to a category from its role and its block marker."""
    if message.get("_memory_injected"):
        content = message.get("content") or ""
        if content.startswith(BLOCK_START):
            return BudgetCategory.REPOSITORY_CONTEXT
        if content.startswith(MEMORY_BLOCK_HEADER):
            return BudgetCategory.EPISODIC_MEMORY
        # An injected block with a marker of neither owner cannot be attributed to a
        # category, so it stays in the category it was assembled from.
        return BudgetCategory.CONVERSATION_HISTORY

    # Typed as `str`: the budget contract has a Developer category that the
    # message type's role literal does not list.
    role: str = message.get("role", "")
    if role == "developer":
        return BudgetCategory.DEVELOPER
    if role == "tool":
        return BudgetCategory.TOOL_RESULTS
    if role == "system":
        return BudgetCategory.SYSTEM
    if role == "user":
        if index == current_input_index:
            return BudgetCategory.CURRENT_USER_INPUT
        return BudgetCategory.CONVERSATION_HISTORY
    return BudgetCategory.CONVERSATION_HISTORY


async def _measure_payload(
    ctx: AgentContext,
    history: list[LLMMessage],
    tool_defs: list[dict[str, Any]],
) -> dict[BudgetCategory, int]:
    """Measure each category, then the whole rendered request, with the exact tokenizer.

    A decision never rests on an estimate, so an unavailable tokenizer is a fail-closed
    condition here rather than a fallback; the counts already measured stay in the
    aggregate payload of the raised error.
    """
    llm_cfg = ctx.cfg.llm
    http = ctx.services_required.http
    if http is None:
        raise ContextBudgetExceededError(REASON_TOKENIZER_FAILURE)

    counts: dict[BudgetCategory, int] = {}
    try:
        for category, group in _payload_category_groups(history).items():
            counts[category] = await get_exact_token_count(
                group,
                llm_cfg.tokenize_url,
                http,
                reason=REASON_TOKENIZER_FAILURE,
                category_count=len(group),
            )
        if tool_defs:
            counts[BudgetCategory.TOOL_SCHEMAS] = await get_exact_token_count(
                dumps(tool_defs),
                llm_cfg.tokenize_url,
                http,
                reason=REASON_TOKENIZER_FAILURE,
                category_count=len(tool_defs),
            )
        total = await get_exact_request_token_count(
            history,
            tool_defs,
            llm_cfg.tokenize_url,
            http,
            reason=REASON_TOKENIZER_FAILURE,
        )
    except TokenizerUnavailableError as exc:
        raise ContextBudgetExceededError(
            REASON_TOKENIZER_FAILURE,
            window=llm_cfg.llm_context_window_tokens,
            effective_limit=_effective_limit(llm_cfg),
            counts=counts,
        ) from exc
    # The template adds role markers and tool instructions that belong to no single
    # message. They are fixed text, so they count as a protected category.
    overhead = total - sum(counts.values())
    if overhead > 0:
        category = BudgetCategory.TOOL_SCHEMAS if tool_defs else BudgetCategory.SYSTEM
        counts[category] = counts.get(category, 0) + overhead
    return counts


def _effective_limit(llm_cfg: Any) -> int | None:
    """Return the effective limit, or None when the window is not resolved."""
    window = llm_cfg.llm_context_window_tokens
    return (
        None
        if window is None
        else window
        - llm_cfg.llm_response_reserve_tokens
        - llm_cfg.llm_safety_margin_tokens
    )


async def check_final_payload_budget(
    ctx: AgentContext,
    history: list[LLMMessage],
    tool_defs: list[dict[str, Any]],
) -> None:
    """Raise the typed error when the payload about to be sent does not fit.

    Called immediately before every `llm.stream()` await, so the decision reads the
    payload as it is at that moment and no budget state is cached across attempts.
    The mandatory part of a partially protected category is not visible from the
    payload, and this point performs no reduction, so a payload that would need one
    is not considered to fit.
    """
    llm_cfg = ctx.cfg.llm
    window = llm_cfg.llm_context_window_tokens
    reserve = llm_cfg.llm_response_reserve_tokens
    margin = llm_cfg.llm_safety_margin_tokens
    if not window or not reserve or not margin:
        # An unresolved effective budget leaves no ceiling to enforce.
        raise ContextBudgetExceededError(REASON_MODEL_LIMIT_FAILURE)

    counts = await _measure_payload(ctx, history, tool_defs)
    result = evaluate_budget(
        window=window,
        reserve=reserve,
        margin=margin,
        counts=BudgetCounts(counts=counts),
    )
    if result.fail_closed:
        await _record_budget_reason(ctx, result, result.reason)
        raise ContextBudgetExceededError(
            result.reason,
            window=result.window,
            effective_limit=result.effective_limit,
            counts=result.counts,
            stages=_stage_pairs(result),
        )
    if any(reduction.tokens_reduced for reduction in result.reductions):
        await _record_budget_reason(ctx, result, REASON_IRREDUCIBLE_OVERFLOW)
        raise ContextBudgetExceededError(
            REASON_IRREDUCIBLE_OVERFLOW,
            window=result.window,
            effective_limit=result.effective_limit,
            counts=result.counts,
            stages=_stage_pairs(result),
        )


def _stage_pairs(result: BudgetResult) -> tuple[tuple[str, int], ...]:
    """Return the `(stage name, tokens reduced)` pairs of one evaluation."""
    return tuple(
        (reduction.stage, reduction.tokens_reduced) for reduction in result.reductions
    )


async def _record_budget_reason(
    ctx: AgentContext, result: BudgetResult, reason: str
) -> None:
    """Persist one refused evaluation as a `budget_reason` row, best effort.

    The row holds the reason, the per-category counts, and the stage reductions, written
    off the event loop. A missing store writes nothing; a write failure logs a warning and
    the caller still raises the typed error.
    """
    diagnostics = ctx.diagnostics
    if diagnostics is None:
        return
    try:
        await asyncio.to_thread(
            diagnostics.save_budget_reason,
            ctx.session.session_id,
            reason=reason,
            counts=result.counts,
            reductions=result.reductions,
        )
    except Exception:  # noqa: BLE001 — best-effort diagnostic; a refusal or I/O failure must not mask the budget error
        logger.warning(
            "Failed to persist budget_reason diagnostic for %s",
            ctx.session.session_id,
            exc_info=True,
        )
