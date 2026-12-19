#!/usr/bin/env python3
"""scripts/agent/context.py

Shared mutable runtime state injected into AgentREPL and CommandRegistry
via dependency injection.

Structure:
  ConversationState — per-session conversation fields
  TurnState         — per-turn transient fields
  RuntimeStats      — accumulated session statistics
  AppServices       — fully-initialized service references (built by factory.py)
  AgentContext      — DI hub; composes all of the above

Access pattern:
  ctx.conv.*    — ConversationState fields (history, system_prompt_*, llm_url, …)
  ctx.turn.*    — TurnState fields (current_turn_id)
  ctx.stats.*   — RuntimeStats fields (stat_turns, stat_tool_calls, …)
  ctx.services  — AppServices (llm, tools, lifecycle, …)
  ctx.cfg       — AgentConfig
  ctx.session   — AgentSession
  ctx.capacity_monitor — CapacityMonitor (startup sampling; gates read its tracker)
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Protocol, cast

from shared.config_loader import ConfigLoader
from shared.mcp_health import McpServerHealthRegistry
from shared.runtime_paths import resolve_config_dir
from shared.runtime_tool_registry import RuntimeToolRegistry
from shared.types import LLMMessage

from agent.capacity_monitor import CapacityMonitor
from agent.config_builders import build_agent_config
from agent.message_schema import ROLE_KEY_WHITELIST, TRUSTED_SOURCES, validate_message
from agent.services.config_pending_state import PendingConfigState
from agent.session import AgentSession

if TYPE_CHECKING:
    import httpx
    from audit_store.client import AuditClient
    from shared.llm_client import LLMClient
    from shared.tool_executor import ToolExecutor

    from agent.config_dataclasses import AgentConfig
    from agent.diagnostic_store import DiagnosticStore
    from agent.history import HistoryManager
    from agent.lifecycle_protocol import LifecycleManagerProtocol
    from agent.memory.services import MemoryServices
    from agent.repository_context import RepositoryContextSnapshot
    from agent.repository_gateway import RepositoryGateway
    from agent.services.maintenance_jobs import MaintenanceJobRegistry
    from agent.tool_preparation import ReplayDirective
    from agent.turn_persistence import TurnPersistence


logger = logging.getLogger(__name__)

# Sentinel source forced into the validation view during history restore.
# Guaranteed absent from `TRUSTED_SOURCES`, so any ephemeral key on a restored
# row fails `validate_message()` and is stripped by `_sanitize_message()`.
# Restore data comes from session.sqlite, which a local actor may tamper with,
# so every restored row is treated as untrusted regardless of its embedded source.
_UNTRUSTED_RESTORE_SOURCE = "__restore_untrusted__"


# ---------------------------------------------------------------------------
# Sub-structures
# ---------------------------------------------------------------------------


def _sanitize_message(msg: LLMMessage, *, source: str = "") -> LLMMessage | None:
    """Strip keys not allowed for *msg*'s role, returning ``None`` if unsalvageable.

    Keeps only keys in ``ROLE_KEY_WHITELIST`` for the message's role, plus any
    ephemeral keys authorized for *source* via ``TRUSTED_SOURCES``. Unknown
    roles fall back to the minimal ``{"role", "content"}`` whitelist. Returns
    ``None`` when the sanitized result would be missing ``role`` or
    ``content``, signaling that the message must be dropped entirely.
    """
    role = msg.get("role")
    allowed_keys = ROLE_KEY_WHITELIST.get(role, {"role", "content"})
    allowed_ephemeral = TRUSTED_SOURCES.get(source, set())
    sanitized: dict[str, Any] = {
        key: value
        for key, value in msg.items()
        if key in allowed_keys or key in allowed_ephemeral
    }
    if "role" not in sanitized or "content" not in sanitized:
        return None
    return cast(LLMMessage, sanitized)


@dataclass
class ConversationState:
    """Per-session conversation fields.

    History access is synchronized via asyncio.Lock. The asyncio single-threaded
    model means coroutines do not interleave except at await points. If concurrent
    access ever becomes possible (e.g., multi-loop), locking must be added here.
    """

    _history_lock: asyncio.Lock | None = None
    history: list[LLMMessage] = field(default_factory=list)
    llm_url: str = ""
    debug_mode: bool = False
    plan_mode: bool = False
    system_prompt_name: str = "default"
    # Canonical system prompt text; Orchestrator syncs history[0] from this each turn.
    # Avoids direct history[0] writes from command handlers.
    system_prompt_content: str = ""
    shutdown_requested: bool = False
    is_processing: bool = False  # True while handle_turn() is executing
    undo_floor: int = (
        0  # index into history of the /undo compression boundary; 0 = none
    )
    # Set when a per-turn memory injection attempt failed; cleared by the next success.
    memory_disabled: bool = False
    # True once the one-shot memory-disabled warning was shown for this degraded period.
    memory_warning_shown: bool = False

    @property
    def _ensure_lock(self) -> asyncio.Lock:
        if self._history_lock is None:
            self._history_lock = asyncio.Lock()
        return self._history_lock

    async def append_message(self, msg: LLMMessage, *, source: str = "") -> None:
        """Validate *msg* and append it to history, sanitizing or dropping on failure.

        *source* is validation-only metadata: it authorizes trusted ephemeral
        keys (e.g. ``_memory_injected``) for the validation check, but is never
        persisted onto the stored message or written into ``self.history``.

        On validation failure the message is sanitized (disallowed/unauthorized
        keys stripped) and a warning is logged. If sanitization would leave the
        message without ``role`` or ``content``, it is dropped entirely and an
        error is logged instead of appending a partially-valid message.
        """
        async with self._ensure_lock:
            await self._append_message_locked(msg, source=source)

    async def _append_message_locked(
        self, msg: LLMMessage, *, source: str = ""
    ) -> None:
        """Append a validated message. Caller MUST hold the lock."""
        check_view: dict[str, Any] = dict(msg, source=source) if source else dict(msg)
        result = validate_message(check_view)
        if result.success:
            self.history.append(msg)
            return

        role = msg.get("role", "<unknown>")
        logger.warning(
            "Sanitizing invalid message (role=%s, source=%s): %s",
            role,
            source or "<none>",
            result.reason,
        )
        sanitized = _sanitize_message(msg, source=source)
        if sanitized is None:
            logger.error(
                "Dropping message after sanitization removed required fields (role=%s)",
                role,
            )
            return
        self.history.append(sanitized)

    async def extend_messages(
        self, msgs: list[LLMMessage], *, source: str = ""
    ) -> None:
        """Validate and append each message in *msgs* independently.

        A single invalid message among several valid ones only affects that
        message (sanitized or dropped); it does not block the others.
        """
        async with self._ensure_lock:
            for msg in msgs:
                await self._append_message_locked(msg, source=source)

    async def replace_history(
        self, msgs: list[LLMMessage], *, source: str = ""
    ) -> None:
        """Clear history, then validate and append each message in *msgs*.

        Every restored row is validated as untrusted: the per-message call forces
        ``_UNTRUSTED_RESTORE_SOURCE`` so any ephemeral key embedded in a restored
        row fails validation and is stripped by ``_sanitize_message()``, even when
        the row carries a trusted embedded ``source``.
        """
        async with self._ensure_lock:
            self.history = []
            for msg in msgs:
                await self._append_message_locked(msg, source=_UNTRUSTED_RESTORE_SOURCE)

    async def snapshot_messages(self) -> list[LLMMessage]:
        """Return a defensive copy of history, independent of later mutations.

        Used by the turn-persistence boundary to capture a stable turn-start
        memory image that survives the LLM/tool awaits of the turn.
        """
        async with self._ensure_lock:
            return [cast(LLMMessage, dict(msg)) for msg in self.history]

    async def restore_messages(self, snapshot: list[LLMMessage]) -> None:
        """Restore history to a previously captured snapshot, element-wise.

        Trusts its argument (the boundary's own turn-start snapshot) and does not
        re-validate, so the restored history equals the snapshot exactly
        (AC-004). Untrusted DB restores keep using ``replace_history``.
        """
        async with self._ensure_lock:
            self.history.clear()
            self.history.extend(snapshot)

    async def swap_history(
        self,
        new_history: list[LLMMessage],
        base_history: list[LLMMessage],
        base_len: int,
    ) -> None:
        """Atomically replace the stable history prefix with a compressed list.

        Trusted-input contract: `new_history` must come from validated history
        (the boundary's own compressed snapshot). Unlike ``replace_history``,
        this method never re-validates or sanitizes, so ephemeral and summary
        markers pass through untouched; use ``replace_history`` for untrusted
        DB restores and ``restore_messages`` for a full turn-start snapshot.

        Identity semantics:
        - ``new_history is base_history`` (nothing compressed): no-op.
        - rows appended to the live list after the snapshot
          (``base_history[base_len:]``) are preserved after the compressed
          rows, and skipped when already present in ``new_history`` by identity.
        - if another writer reassigned ``self.history`` after the snapshot,
          nothing is preserved: plain swap.
        """
        async with self._ensure_lock:
            if new_history is base_history:
                return
            extra = base_history[base_len:] if self.history is base_history else []
            new_ids = {id(m) for m in new_history}
            self.history = [*new_history, *(m for m in extra if id(m) not in new_ids)]


@dataclass
class TurnState:
    """Per-turn transient state; reset each turn by Orchestrator."""

    # UUID4 set by Orchestrator.handle_turn(); None between turns
    current_turn_id: str | None = None
    # Background tasks registered for this process; written by ConversationStateManager,
    # cleared at shutdown by ResourceShutdownCoordinator. Process-lifetime: TurnState is
    # constructed once with AgentContext (context.py:320) and is not reset between turns.
    background_tasks: set[asyncio.Task[Any]] = field(default_factory=set)
    # The atomic turn-persistence boundary for the running turn (see
    # scripts/agent/turn_persistence.py). Set by Orchestrator._execute_turn at turn
    # start; the write-routing callers route every session-DB write through it so a
    # turn is persisted all-or-nothing (AC-001). None between turns.
    persistence_boundary: TurnPersistence | None = None
    # Per-attempt side-effect flag (wfretry001): set by tool_runner before a
    # non-READ tool call, cleared at each attempt start by the workflow adapter, read
    # by the adapter's failure wrap to make side-effect-flagged failures terminal.
    # Transient process state: no DB column, no persistence-boundary write.
    attempt_side_effect: bool = False
    # Per-turn replay directives (mcpai004): assigned fresh at turn entry by the
    # workflow adapter, read by agent.tool_preparation._prepare_one. Agent-controlled —
    # the LLM never sees this object and cannot change the id it carries (REQ-002).
    # TurnState is constructed once with AgentContext and is not reset between turns,
    # so the per-turn semantics come from the adapter assigning the field.
    replay_directives: list[ReplayDirective] = field(default_factory=list)


@dataclass
class RuntimeStats:
    """Accumulated session statistics."""

    stat_turns: int = 0
    stat_tool_calls: int = 0
    stat_tool_errors: int = 0
    # Per-step latency samples (seconds); keyed by step name
    stat_latency: dict[str, list[float]] = field(default_factory=dict)
    # LLM token usage accumulated across turns; None = endpoint did not return usage
    stat_input_tokens: int | None = None
    stat_output_tokens: int | None = None
    # Per-round serialization events captured from _execute_with_dag()
    stat_serialization_events: list[dict] = field(default_factory=list)
    stat_serialization_total_overhead_ms: float = 0.0
    stat_partial_completions: int = 0

    def reset_session(self) -> None:
        """Reset all per-session counters to fresh-session values.

        Declaration rule: every field of this dataclass is per-session and is
        covered here, so a new counter field must be reset in this method.
        Token counters become not-measured (``None``), which stays
        distinguishable from a measured 0.
        """
        self.stat_turns = 0
        self.stat_tool_calls = 0
        self.stat_tool_errors = 0
        self.stat_latency = {}
        self.stat_input_tokens = None
        self.stat_output_tokens = None
        self.stat_serialization_events = []
        self.stat_serialization_total_overhead_ms = 0.0
        self.stat_partial_completions = 0


class ToolCallRecorder(Protocol):
    """Structural seam for writing agent-side tool_call_state rows.

    Implemented by agent.workflow.state_store.StateStore; deliberately not
    imported here so context.py stays import-cycle-free.

    `call_id` is the opaque uuid7 logical call id from the call's execution
    context (the same value the transport sends as X-Idempotency-Key). `args_hash`
    is the hex sha256 over canonical-JSON args — the same value
    `agent.tool_preparation._canonical_args_hash` produces at preparation — and is
    the field replay-directive reconstruction matches a reissued call against.
    `state` must come from agent.workflow.models.TOOL_CALL_STATES. A recorder failure
    for a side-effecting call is raised by the caller (fail-closed in
    tool_runner), not swallowed here.
    """

    def record_tool_call(
        self,
        task_id: str,
        call_id: str,
        tool: str,
        retry_class: str,
        args_hash: str,
    ) -> None: ...

    def finalize_tool_call(self, call_id: str, state: str) -> None: ...


@dataclass
class WorkflowState:
    """Per-session workflow runtime state; transient, not persisted.

    Display cache only — not the authoritative source of truth.
    The authoritative state is in workflow.sqlite (StateStore).
    """

    active: bool = False
    current_task_id: str | None = None
    tool_call_recorder: ToolCallRecorder | None = None
    workflow_id: str | None = None


class AppServices:
    """Fully-initialized service references built by factory.py.

    All required services are non-None.
    job_registry is the single MaintenanceJobRegistry instance the command
    mixins reach, so the one-writer-per-store guard is process-global.
    gateway is None until factory.py constructs and injects RepositoryGateway.
    pending_config is never None: factory.py passes the process-wide instance, and
    a container built without one gets its own, so a pending record is always
    readable (REQ-009).
    repository_context is None until the first turn populates it (Decision D3,
    Initial state); the read-only accessor on AgentContext exposes it.
    audit_client is the single audit-domain entry point: no consumer carries its own
    audit sink, and the unavailable state is the client's, not a None slot (REQ-002).
    memory is the Episodic Memory facade, built by factory.py only when
    ``use_memory_layer`` is true; it is intentionally None when the layer is disabled.
    """

    def __init__(
        self,
        http: httpx.AsyncClient,
        llm: LLMClient,
        tools: ToolExecutor,
        lifecycle: LifecycleManagerProtocol,
        hist_mgr: HistoryManager,
        audit_client: AuditClient,
        job_registry: MaintenanceJobRegistry,
        health_registry: McpServerHealthRegistry | None = None,
        gateway: RepositoryGateway | None = None,
        runtime_tools: RuntimeToolRegistry | None = None,
        pending_config: PendingConfigState | None = None,
        repository_context: RepositoryContextSnapshot | None = None,
        memory: MemoryServices | None = None,
    ) -> None:
        """Initialize all required service references for the agent runtime."""
        # enforce invariant — all required services must be non-None
        for _name, _value in [
            ("http", http),
            ("llm", llm),
            ("tools", tools),
            ("lifecycle", lifecycle),
            ("hist_mgr", hist_mgr),
            ("audit_client", audit_client),
            ("job_registry", job_registry),
        ]:
            if _value is None:
                raise RuntimeError(f"AppServices: required service '{_name}' is None")
        self.http = http
        self.llm = llm
        self.tools = tools
        self.lifecycle = lifecycle
        self.hist_mgr = hist_mgr
        self.audit_client = audit_client
        self.job_registry = job_registry
        self.health_registry = health_registry
        self.gateway: RepositoryGateway | None = gateway
        self.runtime_tools: RuntimeToolRegistry | None = runtime_tools
        self.pending_config: PendingConfigState = pending_config or PendingConfigState()
        # Optional by design (Decision D1): None until row 26's first-use build
        # populates it, outside the required-services invariant loop above.
        self.repository_context: RepositoryContextSnapshot | None = repository_context
        # Optional by design: None when use_memory_layer is false; outside the
        # required-services invariant loop above.
        self.memory: MemoryServices | None = memory
        # Plain-REPL session intent-store close hook (mcpdl001 REQ-007), set by
        # factory._wire_plain_repl_intent_store; closed by
        # ResourceShutdownCoordinator with the other AppServices resources.
        self.session_intent_close: Callable[[], None] | None = None


# ---------------------------------------------------------------------------
# Composite context
# ---------------------------------------------------------------------------


class AgentContext:
    """Mutable runtime state shared between AgentREPL and CommandRegistry.

    Composes ConversationState, TurnState, RuntimeStats, WorkflowState, and AppServices.
    Access sub-structures directly: ctx.conv.*, ctx.turn.*, ctx.stats.*, ctx.workflow.*.

    ctx.services is None until factory.build_agent_context() completes.
    create() restricts ConfigLoader to agent.toml before loading cfg; __init__ performs no I/O.
    """

    def __init__(self, cfg: AgentConfig) -> None:
        """Store a ready config and create the default state objects; performs no I/O."""
        self.conv = ConversationState()
        self.turn = TurnState()
        self.stats = RuntimeStats()
        self.workflow = WorkflowState()
        self.cfg = cfg
        self.session = AgentSession(db_config=self.cfg.db)

        # Capacity monitor for the stores this process owns (REQ-006): built once
        # here, never samples until refresh, so context construction stays I/O-free.
        # The gate rows reach the one RevalidationTracker through this attribute.
        self.capacity_monitor = CapacityMonitor(self.cfg.db, self.cfg.capacity)

        # Wired by Orchestrator.__init__() to its DiagnosticStore instance.
        # None until an Orchestrator is constructed with this context.
        self.diagnostics: DiagnosticStore | None = None
        # Set to AppServices by factory.build_agent_context() before first use.
        # Initialized by factory.build_agent_context() before any component
        # that depends on services is used. Never mutated after assignment.
        self.services: AppServices | None = None

    @classmethod
    def create(cls) -> AgentContext:
        """Load agent.toml under the unconditional config restriction and build the context."""
        # unconditional restriction, matching every other process entry point
        ConfigLoader.restrict_to("agent.toml")
        try:
            cfg = build_agent_config()
        except Exception as e:  # noqa: BLE001 — any config-load failure must be wrapped into one RuntimeError with context
            config_dir = resolve_config_dir()
            raise RuntimeError(
                f"Failed to load agent config ({config_dir}): {e.__class__.__name__}: {e}"
            )
        return cls(cfg)

    @property
    def services_required(self) -> AppServices:
        """Return services, raising RuntimeError when not yet initialized.

        Precondition: build_agent_context() must complete before accessing
        any service-dependent functionality. This includes tool execution,
        LLM calls, history management, audit logging, and MCP operations.
        All callers across the codebase (100+ references) depend on this
        invariant holding.
        """
        if self.services is None:
            raise RuntimeError(
                "AgentContext.services not initialized — call build_agent_context() first"
            )
        return self.services

    @property
    def repository_context(self) -> RepositoryContextSnapshot | None:
        """Return the held Repository Context snapshot, None before the first turn.

        Read-only: a turn reads the snapshot without mutating it and keeps the
        reference it started with, so a swap during a turn does not change that
        turn's injected content (Decision D3). Never raises on None; callers
        branch on it the way the memory service path does. Diagnostics rows
        (rows 14 to 16) read only the aggregate counters through it —
        source_count, aggregate_size, candidate_count, selected_count,
        exclusion_reasons — not content.
        """
        if self.services is None:
            return None
        return self.services.repository_context
