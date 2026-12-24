---
title: "Agent Runtime Architecture"
area: agent
tags:
  - agent
  - runtime
  - architecture
related:
  - agent_01_system-overview.md
  - agent_00_document-guide.md
  - agent_11_01_memory-overview-and-modes.md
  - agent_12_reference-api.md
  - agent_03_01_turn-processing-flow-overview.md
---
# Agent Runtime Architecture

## Purpose

Describes the primary runtime components, their dependencies, and responsibility boundaries, enabling engineers and AI to identify where specific behaviors are implemented.

> **Scope of this chapter:** Runtime behavior, module graph, data flow, and component lifecycles. For function signatures, parameter types, and return values → see [agent_12 Reference API](agent_12_reference-api.md).

## Responsibility Boundary

### Component Responsibilities

- **Owned State**: AgentREPL owns the input loop and UI state; AgentContext owns shared mutable state and component references; each service owns its own runtime state.
- **Allowed Dependency Direction**: AgentREPL depends on StartupOrchestrator, AgentContext, CLIView, Orchestrator; Orchestrator depends on LlmTurnExecutor; AgentContext depends on LLMClient, ToolExecutor, HistoryManager, ServerLifecycleRouter; no circular dependencies among services.
- **Reason for Process Separation**: Decoupling StartupOrchestrator from AgentREPL allows complexity during startup (service checks, MCP server startup) to be separated from REPL's responsibility, so the REPL focuses solely on UI concerns; decoupling Orchestrator from LlmTurnExecutor separates turn-level coordination from LLM streaming and tool loop execution.
- **Design Boundaries Requiring Joint Review**: Architecture decisions affecting multiple subsystems require joint review; cross-component state transitions require coordinated testing when any component's contract changes.

## Key Constraints

- Workflow definition load failure in `Orchestrator.__init__()` raises `RuntimeError` and stops startup.
- Parallel/serial determination of tool calls is made by the scheduler, not by `ToolExecutor`; the rules are canonical in [agent_06_01](agent_06_01_tool-execution-and-approval-execution.md). Each serialization is logged as `ROUND_SERIALIZATION` with a reason (Explicit in code — `scripts/agent/tool_scheduler.py`).

## Operational Notes

- `AgentContext.diagnostics` is `None` until `Orchestrator.__init__()` assigns the `DiagnosticStore`.
- `handle_turn()` executes the plan/execute/verify stages via the workflow engine (`verify` is a required stage with no work of its own today). (See [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md) for details.)

## Known Limitations

- The user is notified when a background task reaches the consecutive failure threshold. (See [agent_03_01_turn-processing-flow-overview.md](agent_03_01_turn-processing-flow-overview.md) for details.)

## Preflight Gate Coverage

Every non-READ execution path must pass `check_preflight()` before a tool is executed. Because an untested path may bypass the gate, any new path requires a test or a documented exemption.

### Enforcement Points

- `RepositoryGateway.execute()` (`scripts/agent/repository_gateway.py`): the primary gate for write/delete/API-write operations.
- `run_approval_checks()` in `scripts/agent/tool_approval.py` (through `_decide_approval()`): runs preflight before the approval decision.

### Exempt Paths

- READ operations pass through the gateway without preflight: read-only tools are exempt by design.
- The dry-run preview executed by tool-level approval is exempt: it is a read-only operation with no separate preview method.

### Maintenance Rule

Standardizing all write/delete/API-write operations through the gateway is the target model. A change to gate placement must update this section as part of its acceptance criteria.

## Runtime Extension Points, Lifecycle and Shutdown

### Responsibility Boundary

#### Component Responsibilities

##### AgentREPL (`agent/repl.py`)

- Manages the input/dispatch loop: reads lines → commands or LLM turns.
- Manages graceful shutdown.
- Contains no business logic. Responsible only for UI loop, command dispatch, and output display; all startup sequences are delegated to `StartupOrchestrator`, so the REPL functions purely as an I/O layer.

##### StartupOrchestrator (`agent/startup.py`)

- Encapsulates all startup orchestration processes extracted from `AgentREPL`.

##### Orchestrator (`agent/orchestrator.py`)

- Handles end-to-end processing of a single user turn.
- Manages the flow: memory injection → user message addition → history compression → LLM turn.
- Delegates LLM streaming and the tool loop to the single `LlmTurnExecutor` instance it constructs and injects; each turn's loop body runs in a fresh per-turn runner created by that executor and not retained afterwards.
- Issues the `turn_start` / `turn_end` audit events from its `_execute_turn` bracket ([agent_10_02](agent_10_02_operations-and-observability-audit-and-otel.md)).

##### AgentContext (`agent/context.py`)

The hub for shared mutable state and component references. All services are injected via `factory.build_agent_context()`. State is grouped by lifetime: session-scoped conversation state (`ctx.conv`, including history and plan mode), per-turn state (`ctx.turn`, whose turn ID is `None` between turns), cumulative runtime statistics (`ctx.stats`), transient workflow state (`ctx.workflow`), hot-reloadable configuration (`ctx.cfg`), the session handle (`ctx.session`), and the injected service instances (`ctx.services`). Persistence and scope semantics of this state: [agent_04_01](agent_04_01_state-and-persistence-state-model.md) and [agent_04_02](agent_04_02_state-and-persistence-history-compression.md); field definitions: `scripts/agent/context.py`.

##### LLMClient (`shared/llm_client.py`)

- Constructs request payloads (messages + tool_defs + temperature + max_tokens).
- SSE streaming (incremental UTF-8, heartbeat tracking).
- Reconnects upon recoverable errors.
- Detects and reports partial completions.

##### ToolExecutor (`shared/tool_executor.py`)

- MCP routing and call dispatch only (scheduling: see Key Constraints).
- Resolves tool name → server key.
- Tracks health status per server.

##### HistoryManager (`agent/history.py`)

- Counts conversation history size (character count or token count).
- Produces the conversation summary when context assembly asks for one.

##### Context assembly (`agent/context_assembly.py`, `agent/context_payload.py`)

- Builds the messages of every LLM call and reduces variable content to the token budget
  ([agent_04_02](agent_04_02_state-and-persistence-history-compression.md)).

##### CommandRegistry (`agent/commands/registry.py`)

Dispatches built-in commands.

##### CLIView (`agent/cli_view.py`)

- Responsible only for the presentation layer, containing no business logic.
- Provides `Writer` and `Reader` protocols for testability.
- Receives callbacks from `Orchestrator`, `HistoryManager`, and `LLMClient`.

##### LifecycleState (`agent/lifecycle.py`)

An enum representing transport state (`STARTING`, `RUNNING`, `STOPPING`, `STOPPED`, `EXIT_UNCONFIRMED`, `SIGNAL_NOT_DELIVERED`, `FAILED`, `UNKNOWN`) shared among lifecycle managers. `STOPPING` marks a termination in progress; `EXIT_UNCONFIRMED` and `SIGNAL_NOT_DELIVERED` mark an attempt that proved no exit and keep the process tracked.

Valid transitions: `STOPPED → STARTING/FAILED/STOPPED`, `STARTING → RUNNING/FAILED/STOPPED/EXIT_UNCONFIRMED/SIGNAL_NOT_DELIVERED`, `RUNNING → STOPPED/FAILED/STARTING/STOPPING`, `STOPPING → STOPPED/EXIT_UNCONFIRMED/SIGNAL_NOT_DELIVERED`, `EXIT_UNCONFIRMED → STARTING/STOPPED`, `SIGNAL_NOT_DELIVERED → STARTING/STOPPED`, `FAILED → STARTING/STOPPED`, `UNKNOWN → any`. An invalid transition is rejected: `assert_valid_transition()` in `agent/lifecycle.py` raises `ValueError`, and `_set_state` of the router catches it, logs a warning, and leaves the stored state unchanged. The first state recorded for a server key is stored without validation. The validator owns the transition rules; the router owns the stored states and the reaction to a rejection (Verified by test — `tests/agent/test_agent_factory.py`).

##### AgentSession (`agent/session.py`)

- CRUD for `sessions` and `messages` tables.
- Deletion/listing of RAG documents is not handled here; it goes through `rag-pipeline-mcp`.
- Returns message lists for session restoration.

##### Memory Services (`agent/memory/`)

An optional subsystem enabled when `use_memory_layer=True`, accessed via `ctx.services.memory`. It injects recalled memory snippets and extracts and persists Episodic events at session end (see [agent_11_01](agent_11_01_memory-overview-and-modes.md)). Episodic events are stored in `session.sqlite` with derived FTS5 and optional KNN indexes; session-end persistence writes no JSONL file (ADR-008 DD-24). Repository Context is a separate mechanism that this subsystem does not own.

### Key Constraints

#### Shutdown

Graceful shutdown is controlled via flags. On a signal, the `shutdown_requested` flag and the shared shutdown event are set. At the prompt this ends the loop immediately (`TestSignalDuringPromptEndsLoop`); during a turn the in-flight dispatch is cancelled and the wait for that cancellation is bounded by the remaining time of the shared shutdown budget, falling back to `_GRACEFUL_TIMEOUT_S` when no budget is attached to the loop (`TestMidTurnSignalIsBounded`).

The bound keeps a slow or non-cooperative turn from hanging the loop indefinitely, rather than performing a direct system exit; handlers do not block.

The ordered shutdown steps are in [agent_10_01](agent_10_01_operations-and-observability-startup-and-health.md#resource-cleanup-on-shutdown).

#### Startup Validation Pipeline

Service checks accumulate results in `StartupValidationResult`; FATAL handling and rollback of started MCP subprocesses are in [agent_10_01](agent_10_01_operations-and-observability-startup-and-health.md).

#### Lifecycle Implementation

`LifecycleManagerProtocol` (structural subtyping) is the lifecycle contract. The production implementation is `_ServerLifecycleRouter` in `agent/lifecycle_router.py` (constructed by `agent/factory.py`); HTTP subprocess startup, health polling, restart, and termination are delegated to `agent/http_lifecycle.py`.

Each managed HTTP subprocess is owned by exactly one `ManagedProcessRecord` (`agent/http_lifecycle_process_record.py`); the lifecycle manager holds the stderr log handle, and the log manager holds its path. Record release, unconfirmed-exit handling, manual cleanup, and shutdown-time refusal of starts and restarts are defined in [Process Ownership](../22_mcp/mcp_03_04_tool-call-tracing-and-lifecycle.md). The record holds the internal stderr log path, while the public snapshot exposes a logical identifier for the same file, so a status surface never prints the absolute log location. The pid stays displayed in normal output because the manual-cleanup path needs it; the pgid appears only in the error-log line that carries the manual action, not in the displayed row. Raw detail is available only through the existing `/debug verbose` log-level opt-in (`agent/commands/cmd_debug.py`).

A failed HTTP subprocess start is recorded in router state per server key. While the cooldown window after that failure is open, `ensure_ready` raises `ServerCooldownError` reporting the remaining cooldown, and a manual `restart` is ignored until the window elapses; a successful start clears the recorded failure. Rejections are surfaced in operations: [agent_10_05](agent_10_05_operations-and-observability-monitoring.md) Troubleshooting.

Termination ownership is process-level: each HTTP subprocess is started in its own process group/session, and shutdown terminates it with `os.killpg` using the group ID (`pgid`) held in that server's `ManagedProcessRecord`. This covers the subprocess only, not in-process threads or async tasks.

## Keywords

- agent
- runtime
- architecture
- lifecycle
