"""tests/agent/test_conversation_state_manager.py

The per-turn injection hook of `agent/conversation_state_manager.py`: the episodic memory
step appends the framed block attributed to Episodic Memory and contains a failure as a
one-shot degraded state, and the memory block precedes the repository block. The
Repository Context selection itself is tested in `tests/agent/test_repository_reference.py`.

Requirement citation: `issues/done/20261204-154038_amem012_selector-exact-count-supply.md`.
"""

from __future__ import annotations

import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from agent.context_budget import REDUCTION_ORDER, BudgetCategory
from agent.llm_turn_runner import LLMTurnRunner
from agent.memory.models import MemorySnippet
from agent.memory.snippet_filter import build_memory_block
from shared.types import LLMMessage

from tests.agent._state_manager_stubs import StubCtx, make_config, make_manager

pytestmark = pytest.mark.contract


class TestEpisodicMemoryInjection:
    """The per-turn episodic step: it appends the framed block, attributes it to the
    Episodic Memory category, and contains a failure as a one-shot degraded state."""

    @staticmethod
    def _memory(*texts: str) -> SimpleNamespace:
        snippets = [MemorySnippet(text=t) for t in texts]
        return SimpleNamespace(on_user_prompt=AsyncMock(return_value=snippets))

    @staticmethod
    def _ctx(memory: object | None) -> StubCtx:
        return StubCtx(make_config(enabled=False), memory=memory)

    @pytest.mark.asyncio
    async def test_appends_the_framed_block_attributed_to_episodic_memory(
        self,
    ) -> None:
        memory = self._memory("fix the build", "rerun the gate")
        ctx = self._ctx(memory)
        appended: list[tuple[LLMMessage, str]] = []
        original = ctx.conv.append_message

        async def record(msg: LLMMessage, *, source: str = "") -> None:
            appended.append((msg, source))
            await original(msg, source=source)

        ctx.conv.append_message = record

        await make_manager(ctx).handle_memory_injection("how do I fix the build")

        memory.on_user_prompt.assert_awaited_once_with(
            query="how do I fix the build", session_id="test-session"
        )
        ((msg, source),) = appended
        assert source == "memory_injection"
        assert msg["role"] == "system"
        assert msg["_memory_injected"] is True
        assert msg["content"] == build_memory_block(["fix the build", "rerun the gate"])
        category = LLMTurnRunner._message_category(msg, 0, 99)
        assert category is BudgetCategory.EPISODIC_MEMORY

    @pytest.mark.asyncio
    async def test_nothing_is_appended_without_memory_or_snippets(self) -> None:
        absent = self._ctx(None)
        await make_manager(absent).handle_memory_injection("q")
        assert absent.conv.history == []

        empty = self._ctx(self._memory())
        await make_manager(empty).handle_memory_injection("q")
        assert empty.conv.history == []
        assert empty.conv.memory_disabled is False

    @pytest.mark.asyncio
    async def test_the_memory_block_precedes_the_repository_block(self) -> None:
        ctx = self._ctx(self._memory("a note"))
        manager = make_manager(ctx)

        async def reference(line: str) -> None:
            await ctx.conv.append_message(
                {"role": "system", "content": "repo", "_memory_injected": True},
                source="memory_injection",
            )

        manager._append_repository_reference = reference  # type: ignore[method-assign] — test double for the second half of the hook

        await manager.handle_memory_injection("q")

        contents = [m["content"] for m in ctx.conv.history]
        assert contents[0].startswith("--- USER MEMORY ---")
        assert contents[1] == "repo"

    def test_the_budget_stage_reduces_memory_before_repository_context(self) -> None:
        order = [entry.category for entry in REDUCTION_ORDER]
        assert order.index(BudgetCategory.EPISODIC_MEMORY) < order.index(
            BudgetCategory.REPOSITORY_CONTEXT
        )

    @pytest.mark.asyncio
    async def test_a_failure_degrades_once_and_recovery_clears_the_state(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        memory = SimpleNamespace(
            on_user_prompt=AsyncMock(side_effect=RuntimeError("embed down"))
        )
        ctx = self._ctx(memory)
        manager = make_manager(ctx)

        with caplog.at_level(logging.DEBUG, logger="agent.conversation_state_manager"):
            await manager.handle_memory_injection("q")
            assert ctx.conv.memory_disabled is True
            # The REPL, not this step, shows the one-shot notice and sets the flag.
            assert ctx.conv.memory_warning_shown is False
            ctx.conv.memory_warning_shown = True
            first = [r for r in caplog.records if r.levelno == logging.WARNING]
            assert len(first) == 1

            await manager.handle_memory_injection("q")
            warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
            assert len(warnings) == 1  # the persisting failure logs at debug only

            memory.on_user_prompt.side_effect = None
            memory.on_user_prompt.return_value = []
            await manager.handle_memory_injection("q")

        assert ctx.conv.memory_disabled is False
        assert ctx.conv.memory_warning_shown is False
        assert "recovered" in caplog.records[-1].getMessage()
        assert ctx.conv.history == []
