#!/usr/bin/env python3
"""scripts/agent/conversation_state_manager.py

Conversation history manipulation: ephemeral cleanup, system prompt sync,
user message append, memory injection, appending the repository reference block, and
history compression. Selection, exact counting, and framing of the Repository Context
block live in `agent/repository_reference.py`.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from shared.types import LLMMessage

from agent.bg_task_monitor import bind_task_identity, new_task_identity
from agent.memory.snippet_filter import build_memory_block
from agent.message_schema import is_ephemeral_message, validate_message
from agent.repository_reference import build_repository_reference
from agent.turn_persistence import commit_compressed_history

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.turn_persistence import TurnPersistence

# Task type of the first-turn background task (the session title generator).
_FIRST_TURN_TASK_TYPE = "session_title"


class ConversationStateManager:
    """Manages conversation history state across turns.

    Responsibilities:
      - Clear ephemeral/memory-injected messages from previous turn
      - Sync system prompt into history[0] before each turn
      - Append user message and increment turn counter
      - Handle first-turn background task spawning
      - Inject the episodic memory block and append the repository reference block per turn
      - Inject MDQ/RAG mode hints via classify_and_inject_mode
    """

    def __init__(
        self,
        ctx: AgentContext,
        *,
        tasks: set[asyncio.Task[Any]],
        on_discard: Callable[[asyncio.Task[Any]], None],
        on_first_turn: Callable[[str], Any] | None = None,
    ) -> None:
        """Initialize the conversation state manager."""
        self._ctx = ctx
        self._tasks = tasks
        self._on_discard = on_discard
        self._on_first_turn = on_first_turn

    def clear_previous_turn_ephemeral_messages(self) -> None:
        """Strip ephemeral/memory-injected system messages left over from the previous turn."""
        ctx = self._ctx
        ctx.conv.history = [m for m in ctx.conv.history if not is_ephemeral_message(m)]

    def sync_system_prompt(self) -> None:
        """Sync history[0] from ctx.conv.system_prompt_content before each turn."""
        ctx = self._ctx
        if not ctx.conv.system_prompt_content:
            return
        if ctx.conv.history and ctx.conv.history[0]["role"] == "system":
            ctx.conv.history[0]["content"] = ctx.conv.system_prompt_content
        else:
            msg: LLMMessage = {
                "role": "system",
                "content": ctx.conv.system_prompt_content,
            }
            result = validate_message(dict(msg))
            if not result.success:
                logger.error(
                    "Dropping system prompt sync message that failed validation: %s",
                    result.reason,
                )
                return
            ctx.conv.history.insert(0, msg)

    async def append_user_message(
        self, line: str, *, boundary: TurnPersistence
    ) -> None:
        """Append user message to history, sync system prompt, and increment turn counter."""
        ctx = self._ctx
        self.sync_system_prompt()
        await ctx.conv.append_message({"role": "user", "content": line})
        ctx.stats.stat_turns += 1
        if ctx.stats.stat_turns == 1 and self._on_first_turn is not None:
            # The first-turn task is the session title generator. Its identity is
            # bound for the create_task call only; the task copies that context, so
            # the title code and the monitor read the session and generation that
            # created it (agent.bg_task_monitor.bind_task_identity).
            target = ctx.session.capture_target()
            identity = new_task_identity(
                _FIRST_TURN_TASK_TYPE, target.session_id, target.generation
            )
            with bind_task_identity(identity):
                _task = asyncio.create_task(
                    self._on_first_turn(line),
                    name=getattr(self._on_first_turn, "__name__", "unknown_bg_task"),
                )
            self._tasks.add(_task)
            _task.add_done_callback(self._on_discard)
        # Persist through the turn's atomic boundary (SEQ-06) so the user row is
        # part of the turn's all-or-nothing unit instead of an independent commit.
        await boundary.save("user", line)

    async def handle_memory_injection(self, line: str) -> None:
        """Run the per-turn injection step: episodic memory, then Repository Context.

        The one hook the Orchestrator and the workflow engine adapter both call, so both
        entry points share it. The episodic block is appended first so the budget stage
        meets the categories in their reduction order.
        """
        await self._inject_episodic_memory(line)
        await self._append_repository_reference(line)

    async def _inject_episodic_memory(self, line: str) -> None:
        """Append the framed episodic memory block for this turn, if the layer is wired.

        Nothing is appended when memory is absent or returns no snippets. Its own failure
        boundary: an exception never blocks the turn. The first failure of a degraded
        period warns, a persisting failure logs at debug, and the next success clears the
        degraded state and logs one recovery warning.
        """
        ctx = self._ctx
        memory = ctx.services_required.memory
        if memory is None:
            return
        previously_degraded = ctx.conv.memory_disabled
        try:
            snippets = await memory.on_user_prompt(
                query=line, session_id=ctx.session.session_id
            )
            if snippets:
                block = build_memory_block([snippet.text for snippet in snippets])
                if block:
                    await ctx.conv.append_message(
                        {
                            "role": "system",
                            "content": block,
                            "_memory_injected": True,
                        },
                        source="memory_injection",
                    )
        except Exception as e:  # noqa: BLE001 — memory injection must never block the turn
            if previously_degraded:
                logger.debug("Memory injection failed: %s", e)
            else:
                logger.warning("Memory injection failed: %s", e)
            ctx.conv.memory_disabled = True
        else:
            if previously_degraded:
                ctx.conv.memory_disabled = False
                ctx.conv.memory_warning_shown = False
                logger.warning("Memory injection recovered; degraded state cleared")

    async def _append_repository_reference(self, line: str) -> None:
        """Append the Repository Context reference block for this turn, if there is one.

        The block comes from `build_repository_reference`; this step only appends it, with
        the same source and ephemeral key retained for injected system blocks. Its own
        failure boundary: a rejected or unsafe candidate appends nothing.
        """
        ctx = self._ctx
        try:
            block = await build_repository_reference(ctx, line)
            if block is not None:
                await ctx.conv.append_message(
                    {
                        "role": "system",
                        "content": block,
                        "_memory_injected": True,
                    },
                    source="memory_injection",
                )
        except Exception as e:  # noqa: BLE001 — an unsafe or rejected candidate must not block the turn
            logger.debug("Repository context injection skipped: %s", e)

    async def handle_history_compression(self, *, boundary: TurnPersistence) -> None:
        """Compress conversation history if it exceeds configured limits.

        Persists the compressed history through the turn's atomic persistence
        boundary (via ``replace_messages``) only when compression actually
        changed something (compressed_count > 0) — a no-op compress leaves the
        session's stored history untouched. The result reaches the history only
        through the lock-guarded ``swap_history``, so messages appended during
        the ``compress`` await are preserved.
        """
        ctx = self._ctx
        base_history = ctx.conv.history
        base_len = len(base_history)
        new_history, result = await ctx.services_required.hist_mgr.compress(
            base_history
        )
        await ctx.conv.swap_history(new_history, base_history, base_len)
        if result.compressed_count > 0:
            # Persist the compressed snapshot through the turn's atomic
            # boundary (SEQ-06); a mid-turn compression failure is then
            # compensated like any other turn write (AC-006).
            # The helper also establishes the /undo boundary at the end of
            # the new snapshot (rows 02/04).
            await commit_compressed_history(boundary, ctx.conv, ctx.conv.history)
