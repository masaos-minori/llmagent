"""tests/agent/test_context_payload.py

The caller's side of the assembly: the summary step, its failure, and storing the
state (ADR-021).

Source: docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md
"""

from __future__ import annotations

from collections.abc import Generator
from types import SimpleNamespace
from typing import cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from agent.context import AgentContext, ConversationState, TurnState
from agent.context_assembly import STAGE_DROP, STAGE_SUMMARY, TokenCounter
from agent.context_payload import build_payload
from agent.reduction_state import ReductionState, summary_content
from agent.turn_persistence import TurnPersistence
from shared.token_counter import TokenizerUnavailableError
from shared.types import LLMMessage

pytestmark = pytest.mark.contract

_HISTORY: list[LLMMessage] = [
    {"role": "user", "content": "u" * 500},
    {"role": "assistant", "content": "a" * 100},
    {"role": "user", "content": "now"},
]


async def _size(messages: list[LLMMessage], _tools: object = None) -> int:
    return sum(len(str(m.get("content") or "")) for m in messages)


@pytest.fixture
def counter() -> Generator[None]:
    with patch(
        "agent.context_payload.token_counter",
        return_value=TokenCounter(request=_size, messages=_size),
    ):
        yield


def _ctx(summary: str | None) -> tuple[AgentContext, AsyncMock, MagicMock]:
    conv = ConversationState()
    conv.history = [dict(m) for m in _HISTORY]  # type: ignore[misc] — copies of TypedDicts
    summarize = AsyncMock(return_value=summary)
    hist_mgr = SimpleNamespace(summarize=summarize, stat_fallback_truncate_count=0)
    ctx = SimpleNamespace(
        conv=conv,
        turn=TurnState(),
        session=SimpleNamespace(session_id=None),
        services_required=SimpleNamespace(hist_mgr=hist_mgr),
        cfg=SimpleNamespace(
            llm=SimpleNamespace(
                llm_context_window_tokens=300,
                llm_response_reserve_tokens=0,
                llm_safety_margin_tokens=0,
                context_high_watermark=0.8,
                context_low_watermark=0.6,
                context_protected_tokens=0,
                llm_compress_max_tokens=10,
            )
        ),
    )
    boundary = MagicMock(spec=TurnPersistence)
    boundary.turn_start_message_id = 0
    return cast(AgentContext, ctx), summarize, boundary


async def test_a_summary_replaces_the_oldest_turns_and_is_stored(
    counter: None,
) -> None:
    ctx, summarize, boundary = _ctx(summary_content("goal"))

    messages = await build_payload(ctx, [], boundary=boundary)

    summarize.assert_awaited_once()
    assert [m["content"] for m in messages] == [summary_content("goal"), "now"]
    expected = ReductionState(covered_rows=2, summary=summary_content("goal"))
    assert ctx.conv.reduction == expected
    boundary.save_reduction.assert_awaited_once_with(ReductionState(), expected)
    assert ctx.conv.last_assembly is not None
    assert ctx.conv.last_assembly.removed == {STAGE_SUMMARY: 2}
    assert len(ctx.conv.history) == len(_HISTORY)


async def test_a_failed_summary_drops_the_oldest_turns(counter: None) -> None:
    ctx, _summarize, boundary = _ctx(None)

    messages = await build_payload(ctx, [], boundary=boundary)

    assert [m["content"] for m in messages] == ["now"]
    assert ctx.conv.reduction == ReductionState(covered_rows=2)
    assert ctx.conv.last_assembly is not None
    assert ctx.conv.last_assembly.removed == {STAGE_DROP: 2}
    assert ctx.services_required.hist_mgr.stat_fallback_truncate_count == 1


async def test_an_unreachable_tokenizer_leaves_the_payload_unreduced() -> None:
    async def _fail(*_args: object) -> int:
        raise TokenizerUnavailableError("down")

    ctx, summarize, boundary = _ctx(summary_content("goal"))
    with patch(
        "agent.context_payload.token_counter",
        return_value=TokenCounter(request=_fail, messages=_fail),
    ):
        messages = await build_payload(ctx, [], boundary=boundary)

    assert messages == _HISTORY
    assert ctx.conv.reduction == ReductionState()
    summarize.assert_not_awaited()
