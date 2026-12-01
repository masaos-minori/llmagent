#!/usr/bin/env python3
"""scripts/agent/conversation_state_manager.py

Conversation history manipulation: ephemeral cleanup, system prompt sync,
user message append, memory injection, repository reference injection, and
history compression.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import TYPE_CHECKING, Any

from shared.runtime_paths import resolve_repo_root
from shared.types import LLMMessage

from agent.bg_task_monitor import bind_task_identity, new_task_identity
from agent.memory.snippet_filter import build_memory_block
from agent.message_schema import validate_message
from agent.repository_context import build_candidate, frame, select, swap

logger = logging.getLogger(__name__)

if TYPE_CHECKING:
    from agent.context import AgentContext
    from agent.diagnostic_store import DiagnosticStore

# Ephemeral keys used to identify messages that should be cleaned up between turns.
_EPHEMERAL_KEYS: frozenset[str] = frozenset({"_ephemeral", "_memory_injected"})

# Task type of the first-turn background task (the session title generator).
_FIRST_TURN_TASK_TYPE = "session_title"


class ConversationStateManager:
    """Manages conversation history state across turns.

    Responsibilities:
      - Clear ephemeral/memory-injected messages from previous turn
      - Sync system prompt into history[0] before each turn
      - Append user message and increment turn counter
      - Handle first-turn background task spawning
      - Inject memory blocks and the framed repository reference block per turn
      - Inject MDQ/RAG mode hints via classify_and_inject_mode
    """

    # Class attribute so _clear_previous_turn_ephemeral_messages can reference it
    # without needing an instance.
    _EPHEMERAL_KEYS = _EPHEMERAL_KEYS

    def __init__(
        self,
        ctx: AgentContext,
        *,
        diagnostic_store: DiagnosticStore | None = None,
        tasks: set[asyncio.Task[Any]],
        on_discard: Callable[[asyncio.Task[Any]], None],
        tracer: Any = None,
        on_first_turn: Callable[[str], Any] | None = None,
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        """Initialize the conversation state manager."""
        self._ctx = ctx
        self._diagnostic_store = diagnostic_store
        self._tasks = tasks
        self._on_discard = on_discard
        self._tracer = tracer
        self._on_first_turn = on_first_turn
        self._on_error = on_error

    @property
    def ephemeral_keys(self) -> frozenset[str]:
        """Return the set of ephemeral keys used for message filtering."""
        return self._EPHEMERAL_KEYS

    def clear_previous_turn_ephemeral_messages(self) -> None:
        """Strip ephemeral/memory-injected system messages left over from the previous turn."""
        ctx = self._ctx
        ctx.conv.history = [
            m
            for m in ctx.conv.history
            if not any(k in self._EPHEMERAL_KEYS for k in m.keys())
        ]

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

    async def append_user_message(self, line: str) -> None:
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
        boundary = ctx.turn.persistence_boundary
        assert boundary is not None, "persistence boundary not set for this turn"  # noqa: B101 — boundary required inside a turn; None means writes bypass the atomic boundary
        await boundary.save("user", line)

    async def handle_memory_injection(self, line: str) -> None:
        """Inject memory-based context into the conversation."""
        ctx = self._ctx
        if ctx.services_required.memory is not None:
            previously_degraded = ctx.conv.memory_disabled
            try:
                memory_snippets = await ctx.services_required.memory.on_user_prompt(
                    query=line,
                    session_id=ctx.session.session_id,
                )
                if memory_snippets:
                    memory_block = build_memory_block(
                        [snippet.text for snippet in memory_snippets]
                    )
                    if memory_block:
                        await ctx.conv.append_message(
                            {
                                "role": "system",
                                "content": memory_block,
                                "_memory_injected": True,
                            },
                            source="memory_injection",
                        )
            except Exception as e:  # noqa: BLE001 — catching all exceptions during memory injection to avoid blocking the turn
                # Warn only on the healthy-to-degraded transition; a persistent
                # failure retries every turn and logs at debug level.
                if previously_degraded:
                    logger.debug("Memory injection failed: %s", e)
                else:
                    logger.warning("Memory injection failed: %s", e)
                ctx.conv.memory_disabled = True
                if not ctx.conv.memory_warning_shown:
                    ctx.conv.memory_warning_shown = True
            else:
                # A successful attempt clears the degraded state and re-arms the
                # one-shot warning flag for the next degradation period.
                if previously_degraded:
                    ctx.conv.memory_disabled = False
                    ctx.conv.memory_warning_shown = False
                    logger.warning("Memory injection recovered; degraded state cleared")

        await self._inject_repository_reference(line)

    async def _inject_repository_reference(self, line: str) -> None:
        """Append the framed Repository Context reference block for this turn (REQ-003).

        The snapshot is read through the read-only accessor; the first turn builds the
        initial candidate here, which is what keeps Decision D1's no-signature-change rule
        for `AppServices`. Selection and framing are reached only through the package public
        API, so the role decision stays inside the framing module and this step passes the
        same source and ephemeral key the memory block uses.

        Its own failure boundary, not the memory one: a rejected or unsafe candidate appends
        nothing and must not set the memory degraded flag, so the memory path's recovery
        behavior stays unchanged. Nothing is appended when the section is disabled, when the
        turn budget is not configured (0), or when the selection is empty.
        """
        ctx = self._ctx
        repo_cfg = ctx.cfg.repository_context
        if not repo_cfg.repository_context_enabled:
            return
        # The per-turn budget is the configured token limit; 0 is not configured, so the
        # selector is not called and no block is appended.
        budget = ctx.cfg.llm.context_token_limit
        if not budget:
            return
        try:
            snapshot = ctx.repository_context
            if snapshot is None:
                snapshot = swap(None, build_candidate(repo_cfg, resolve_repo_root()))
            result = select(snapshot, line, budget)
            # The per-turn counters live on the copy the selector returns, and the
            # diagnostics rows read that copy through the accessor (Decision D3).
            ctx.services_required.repository_context = result.snapshot
            if not result.selected:
                return
            block = "\n".join(frame(section) for section in result.selected)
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

    async def handle_history_compression(self) -> None:
        """Compress conversation history if it exceeds configured limits.

        Persists the compressed history through the turn's atomic persistence
        boundary (via ``replace_messages``) only when compression actually
        changed something (compressed_count > 0) — a no-op compress leaves the
        session's stored history untouched. The result reaches the history only
        through the lock-guarded ``swap_history``, so messages appended during
        the ``compress`` await are preserved.
        """
        ctx = self._ctx
        if ctx.services_required.hist_mgr is not None:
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
                boundary = ctx.turn.persistence_boundary
                assert boundary is not None, (
                    "persistence boundary not set for this turn"
                )  # noqa: B101 — boundary required inside a turn; None means writes bypass the atomic boundary
                await boundary.replace_messages(ctx.conv.history)
                # establish the /undo boundary at the end of the new snapshot
                # (rows 02/04): nothing in the compressed snapshot is undoable;
                # only turns appended after this point are undoable.
                ctx.conv.undo_floor = len(ctx.conv.history)

    @contextmanager
    def tool_override(self, allowed: list[str] | None) -> Iterator[None]:
        """Temporarily override allowed_tools for the duration of a turn."""
        original = self._ctx.cfg.tool.allowed_tools
        if allowed is not None:
            self._ctx.cfg.tool.allowed_tools = allowed
        try:
            yield
        finally:
            self._ctx.cfg.tool.allowed_tools = original
