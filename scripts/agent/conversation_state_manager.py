#!/usr/bin/env python3
"""scripts/agent/conversation_state_manager.py

Conversation history manipulation: ephemeral cleanup, system prompt sync,
user message append, and collecting the turn's reference material (memory entries and
Repository Context sections) for the payload assembly. Selection, exact counting, and
framing of the Repository Context live in `agent/repository_reference.py`.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

from shared.types import LLMMessage

from agent.bg_task_monitor import bind_task_identity, new_task_identity
from agent.message_schema import is_ephemeral_message, validate_message
from agent.repository_reference import build_repository_reference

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
      - Collect the memory entries and Repository Context sections of each turn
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
        ctx.turn.reset_reference_material()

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
        """Collect the turn's reference material: memory, then Repository Context.

        The one hook the Orchestrator and the workflow engine adapter both call, so both
        entry points share it.
        """
        await self._inject_episodic_memory(line)
        await self._select_repository_reference(line)

    async def _inject_episodic_memory(self, line: str) -> None:
        """Keep this turn's ranked memory entries for the payload assembly.

        Nothing is kept when memory is absent or returns no snippets. Its own failure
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
            ctx.turn.memory_entries = [snippet.text for snippet in snippets or []]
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

    async def _select_repository_reference(self, line: str) -> None:
        """Keep this turn's framed Repository Context sections for the assembly.

        Selection and framing come from `build_repository_reference`. Its own failure
        boundary: a rejected or unsafe candidate keeps nothing.
        """
        ctx = self._ctx
        try:
            ctx.turn.reference_sections = await build_repository_reference(ctx, line)
        except Exception as e:  # noqa: BLE001 — an unsafe or rejected candidate must not block the turn
            logger.debug("Repository context injection skipped: %s", e)
