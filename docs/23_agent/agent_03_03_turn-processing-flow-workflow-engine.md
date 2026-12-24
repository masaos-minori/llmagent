---
title: "Agent Turn Processing Flow - Workflow Engine Integration & Turn-by-turn State Changes"
area: agent
tags:
  - agent
  - turn-processing
  - workflow-engine
related:
  - agent_03_01_turn-processing-flow-overview.md
  - agent_03_02_turn-processing-flow-llm-tool-loop.md
  - agent_00_document-guide.md
  - eventbus_00_document-guide.md
  - agent_02_runtime-architecture.md
  - adr_02_02_001_agent-workflow-engine-mandatory.md
  - agent_10_04_operations-and-observability-validation-and-troubleshooting.md
---
# Agent Turn Processing Flow - Workflow Engine Integration & Turn-by-turn State Changes

- Runtime Architecture → [agent_02_runtime-architecture.md](agent_02_runtime-architecture.md)

## Purpose

To document the partial completion model, workflow engine integration, and state changes occurring during each agent turn. This includes the design decision for mandatory workflow execution, how human approval relates to the workflow (tool-level only), and the persistence characteristics of turn states.

## Design Intent

### Mandatory Workflow Execution

See [ADR-001](../10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md) for rationale, alternatives, tradeoffs, and invariants.

### Workflow State Semantics

Workflow state means "started" (not "completed"). It is used to prevent duplicate execution of stages. A `processed_events` record is created during each stage execution to prevent re-execution of the same stage.

### Resuming Existing Tasks

The adapter accepts an `existing_task_id` and reuses that `TaskRecord` instead of creating a new task. No production caller and no operator command supplies it, so every turn creates a new task; the path is kept by owner decision. When an id is given, only the following two cases are rejected:

- If the task is not found → `RuntimeError`
- If the task status is `halted` → `RuntimeError` — the `halted` state is a terminal/paused state and must not be automatically resumed without explicit user action.

Any `RuntimeError` is not caught by the caller's `except` block and propagates further up.

### Approval

Human approval is decided before a Tool executes, by the tool-level approval (see [agent_06_02_tool-execution-and-approval-approval.md](agent_06_02_tool-execution-and-approval-approval.md) and [agent_06_04_tool-execution-and-approval-canonical.md](agent_06_04_tool-execution-and-approval-canonical.md)), inside the `execute` stage; the risk rules are in `config/agent.toml`. The workflow has no approval stage: `plan`, `execute`, and `verify` run in sequence, and a turn that runs write Tools completes without operator action.

A workflow definition that contains the `require_approval` key is rejected at load time (`WorkflowLoadError`), and Agent startup is aborted.

Every tool-level approval decision is written to the audit log as a `tool_approval` event that carries the `workflow_id`, the turn in `turn_id`, and the workflow task in `task_id`.

## Responsibility Boundary

### Partial Completion Model

Partial completion occurs when an LLM response stream is interrupted before all content is received. It is a property of the LLM response and sets no task status; the workflow outcome of a turn is in [Task Status Transitions](#task-status-transitions).

| Trigger | Storage Location | Display Method | `stat_partial_completions` |
|---|---|---|---|
| `LLMTransportError` while `partial_text` is non-empty | `session_diagnostics` table | stats subcommand | +1 |
| `LLMTransportError` while `partial_text` is empty (before stream start) | Not stored (user message popped from history) | Error message visible to user | No change |

**Critical Invariant:** Partial content is NEVER added to `ctx.conv.history`. By isolating it to the diagnostic channel, subsequent LLM context is not polluted.

### Workflow Status

`Orchestrator.workflow_status()` returns a dict with a single key `tracking`:

- `"running"` while a workflow task executes within the current turn
- `"enabled"` otherwise, including right after startup; the workflow definition is always loaded because `Orchestrator` construction aborts startup when it fails to load

The startup banner prints this value, or `unknown` when no `Orchestrator` exists yet.

### Task Status Transitions

The persisted turn outcome lives in the workflow `tasks` table. Each outcome has exactly one writer.
The outward turn result is the typed tuple `(answer, error_kind, is_partial)`; on engine halt and
timeout exits its `error_kind` is `workflow_halted` and `workflow_timeout` respectively, and on an
LLM-level stage failure it is the LLM error kind itself — no terminal-failure turn returns an empty
`error_kind` alongside a `halted` or `failed` task.

| Turn exit | `tasks.status` | Written by | Reason |
|---|---|---|---|
| All stages complete | `completed` | workflow engine | so that the record is written at the moment the transition happens and no second owner has to re-derive it |
| A stage raises and the engine re-raises it (e.g. an LLM-level failure, persisted on the attempt row with kind `llm_failure`, or a failure whose kind is not in `retry_policy.retry_on`) | `failed` | workflow engine | the engine observes the failing stage directly, and writes `failed` exactly once |
| A retryable stage exhausts `max_attempts`, or a stage deadline expires, or the failure is side-effect-flagged | `halted` | workflow engine | the engine stops the run itself |
| The turn is cancelled at any point after the task row is created, including during turn entry | `halted` | turn adapter | the engine cannot observe cancellation, so the adapter records the stop in the existing terminal vocabulary instead of introducing a new status; it waits for a task creation already in progress so that the row can be marked |
| Turn-entry preparation fails after the task row exists | `halted` | turn adapter | no stage ran, but the turn failed terminally and the adapter records the same end state as a stage halt; the turn result carries `error_kind` `workflow_halted` |
| Task creation, resumption, or activation fails before the engine starts, including a rejected resume of a `halted` task | `pending` | neither | no status write, so a freshly created row keeps `pending` |

- A successful turn produces exactly one `completed` write.
- Cancellation is recorded `halted` on purpose: no `cancelled` status exists, and `halted` is already
  the terminal, non-resumable state described in [Resuming Existing Tasks](#resuming-existing-tasks)
  and in `## Operational Notes`. The adapter makes exactly two status writes, both `halted`: a cancellation at any point after the task row exists, and a turn-entry preparation failure.
- Status write failure: a write by the workflow engine is not guarded. The storage fault propagates out of the turn, and no second write
  rescues it. Both adapter writes, for a cancellation and for a turn-entry preparation failure, are best-effort: a failure is logged at error level
  with the task id, and the cancellation or the routed halt still propagates (Explicit in code —
  `scripts/agent/workflow_engine_adapter.py`).
- A cancelled turn is distinguishable from a retry-exhausted halt by the attempt records: the
  abandoned attempt carries no error classification, while halted engine exits persist a kind
  (`timeout` or `exception`) on the final attempt row.

### Workflow Stages

| Stage | Responsibility | Mandatory |
|---|---|---|
| plan | Idempotency/bookkeeping only before execution; no LLM calls | Yes |
| execute | LLM invocation, tool execution loop (per-attempt; retried per the retry policy) | Yes |
| verify | Required hook: the adapter supplies an empty callback (`verify_fn` returns `None`); no verification work runs there today | Yes |

> Turn-entry preparation — clearing the previous turn's ephemeral messages, injecting memory,
> classifying the turn mode, appending the user message, and compressing history — runs once per
> turn before the engine runs. It is not a stage and is not re-run when the `execute` stage is
> retried. A preparation failure marks the task `halted` and the turn returns `error_kind`
> `workflow_halted` (see "Task Status Transitions"), while a cancellation propagates to the
> caller instead.

### Turn-End and Teardown Ownership

The engine's `verify` stage runs because the definition validator requires all three stage ids (`_REQUIRED_STAGES` in `workflow_loader.py`), and today it performs no verification work of its own. Turn-end work and workflow teardown belong to the Orchestrator's `_execute_turn` bracket, not to the adapter:

- `turn_end` is emitted by the bracket on every exit path, not by the `verify` stage.
- The bracket deactivates the workflow; the `finally` of `execute_turn` does not.
- The bracket clears `ctx.workflow.*`; `_handle_workflow_halt` only logs and forwards the halt to `on_error`.

### Retry Mechanism

All `plan`/`execute`/`verify` stages go through the same retry loop function. Stages where `retryable` is `false` (default: `plan` and `verify`) are executed once and raise an exception immediately upon failure. For stages where `retryable` is `true` (default: `execute`), retry behavior is determined by the retry policy:

- `max_attempts`: Maximum number of attempts
- Backoff strategy is currently implemented as "fixed" only: the retry wait is the same delay on every attempt
- `retry_wait_sec`: Delay between retries
- `retry_on`: the list of failure kinds that are eligible for retry, drawn from `exception`,
  `timeout`, and `llm_failure`. An empty list means "retry nothing": every failure is terminal. A failure whose kind is not in
  `retry_on` is terminal at once — no retry wait and no further attempt.
- Every failed attempt consumes one `max_attempts` unit, regardless of its kind.
- A stage deadline expiry is classified by the deadline's own expired state and persisted with kind
  `timeout`; a `TimeoutError` raised by the stage callback itself is kind `exception`, not relabeled
  as a deadline timeout. Under the shipped policy a deadline expiry is therefore terminal, while a
  callback-raised `TimeoutError` is retried.
- Attempt-row kinds (`timeout` / `exception` / `llm_failure`) are distinct from the outward turn
  kinds (`workflow_halted` / `workflow_timeout` / the LLM error kind).

> A retry of the `execute` stage re-runs only LLM/tool execution. Turn-entry preparation runs once
> per turn before the engine runs; it is not re-run on a retry, is not retried itself, and is not
> bounded by `execute.timeout_sec`. Memory search and history compression keep their own timeouts.

### Workflow Loader Validation Rules

When loading workflow definitions from `config/workflows/*.json`:

- `name`, `version`, `stages`, and `retry_policy` are all required keys; a definition missing any of them stops loading with a workflow load error that names the field. `stages` must be a non-empty list of uniquely identified stages, which must include `plan`, `execute`, and `verify`; each stage must be a JSON object and declares `timeout_sec` and `retryable`, with `timeout_sec` an integer of at least 1 and `retryable` a boolean (not a string, number, or null). The empty-stages invariant is owned by the model; the loader enforces the non-empty-list requirement at the config path
- `retry_policy.max_attempts` and `retry_policy.retry_wait_sec` must both be integers, not booleans, floats, or strings, with `max_attempts` at least 1 and `retry_wait_sec` at least 0
- Each stage must be an object and `retry_policy` must itself be an object; a stage or `retry_policy` of any other JSON type stops loading with a workflow load error that names the field
- A value that fails this validation stops loading with a workflow load error that names the field and the offending value, so every caller observes the same error type, including the startup preflight `check_workflow_definition`, which reports the refusal as a `RuntimeError` whose `__cause__` is the workflow load error
- `retry_policy.retry_on` is required and must be a list of strings drawn from `exception`, `timeout`,
  and `llm_failure`; an absent key is rejected
- The `require_approval` key must not be present: the workflow has no approval stage

See also: the [Workflow Deployment Runbook](agent_10_04_operations-and-observability-validation-and-troubleshooting.md#workflow-deployment-runbook) for recovery steps when a rule is violated.

## Key Constraints

### Startup Recovery

During `Orchestrator.__init__()`, `StateStore.recover_stale_attempts()` is called with no arguments; the store uses its own connection internally. It classifies every `running` attempt row and repairs attempt records; in the same transaction it also reconciles every claimed task whose last live attempt was just failed — still `running` with no remaining live attempt — from `running` to `failed`, reported as `tasks_reconciled` in the startup recovery summary log line. `halted` or `completed` tasks and tasks with a remaining live attempt are never reconciled. The summary line is emitted once for every completed pass, including a pass that recovered nothing.

- Expired lease means stale. An attempt is stale when its `lease_expires_at` is in the past. The lease is stamped at attempt start as `started_at` plus the stage `timeout_sec` plus a 30 s margin (`workflow_engine._LEASE_MARGIN_SEC`), so a lease never expires while its own stage is still executing. A live lease is never recovered, even when `started_at` is hours old.
- Stamping comes from the sole production writer: `begin_stage_if_new()` writes `owner_id` and `lease_expires_at` in the same transaction that inserts the attempt row (`scripts/agent/workflow/attempt_ops.py`), and the `WorkflowEngine` is the only production caller — it always supplies an explicit lease duration — so every production attempt row carries both columns.
- There is no heartbeat and no lease renewal: once stamped at attempt start, a lease is never extended while its owner runs.
- Recovery deletes the `processed_events` rows only for the attempts it marks `failed` — an attempt with a live lease keeps its event rows — so a resumed stage re-executes instead of being permanently skipped (`scripts/agent/workflow/recovery_ops.py::_classify_running_attempts()`). This logical recovery is separate from physical database recovery, which is documented in [db_07](../41_db/db_07_api_and_operations-recovery-and-reference.md).
- Unparseable timestamps are reported, not touched: rows whose `started_at` or `lease_expires_at` cannot be parsed are logged with the attempt id, counted as `unparseable` in the same startup recovery summary log line, and left `running` for the manual path below.
- Takeover is a conditional compare-and-swap UPDATE pinned to the `owner_id` and `lease_expires_at` values seen by the classify pass, with `status='running'` required; concurrent recoverers converge to exactly one winner.

Timestamp contract: workflow timestamps are written as `YYYY-MM-DDTHH:MM:SSZ` by the shared clock and parsed only by `scripts/shared/json_utils.parse_iso_utc`, which rejects naive input; recovery never uses host-local time.

Manual recovery for rows left `running` due to an unparseable `started_at` or `lease_expires_at`: identify the owning process from `owner_id` (`hostname-pid-random`), confirm the process is gone, then correct the row via manual SQL against the workflow database. There is no automated takeover for these rows. Lease-less rows do not exist: the sole production writer always supplies a lease, and a database whose shape lacks the lease columns is refused by the startup fingerprint gate and recreated, not manually repaired.

## Operational Notes

- The `halted` state is a terminal state reached when a retryable stage exhausts `max_attempts`, a
  stage deadline expires, or a failure is side-effect-flagged; automatic resumption is not performed.
  Any other failure whose kind is not in `retry_policy.retry_on` leaves the task `failed`.
- A retry never follows an attempted non-READ tool call: every non-READ operation (including
  unclassified `UNKNOWN` tools) sets the per-attempt side-effect flag before execution, and a failure
  after the flag is set is made terminal rather than retried. This conservative rule may be relaxed
  later by an owner decision; until then it is the shipped behavior.
- An LLM-level stage failure is persisted on the attempt row with kind `llm_failure`, leaves the task
  `failed` — written exactly once, by the engine — and surfaces outward as the LLM error kind on the
  typed turn result.
- `halted` is also the recorded outcome of a cancelled turn. The adapter records it because the engine
  does not observe cancellation, and it uses the same terminal state so the resume guard needs no new
  case.
- A persisted task status is written by one owner per outcome; see [Task Status Transitions](#task-status-transitions).

## Known Limitations

- Only "fixed" backoff strategy is implemented for retries.
- A cancelled turn leaves its in-flight attempt open until the next process start, when startup recovery closes it after the attempt's lease expires. Once that attempt is failed and no live attempt remains, the same pass reconciles the parent task from `running` to `failed`; `halted` or `completed` tasks are not reconciled.

---

## Turn-by-turn State Changes

Per-turn state changes follow the step order in [agent_03_01](agent_03_01_turn-processing-flow-overview.md); the persistence and reset semantics of each state field are below.

### Turn State Mutation Reference

| State Field | Modification Timing | Persistence | Remarks |
|---|---|---|---|
| `ctx.conv.history` | Each LLM/tool round (addition) | Yes — saved to SQLite per message | Also subject to compression by HistoryManager |
| `ctx.turn.current_turn_id` | At TurnStart (UUID4) / TurnEnd (None) | No — in-memory only | Used for correlation within a turn |
| `ctx.turn.attempt_side_effect` | Set before a non-READ tool call executes; cleared at each `execute`-stage attempt start | No — in-memory only | Makes a failure after an attempted side effect terminal instead of retried |
| `ctx.stats.stat_turns` | After each user message addition | No — in-memory (reported via stats command) | Resets on session restart |
| `ctx.stats.stat_partial_completions` | On LLM stream interruption | No — in-memory; partial content is stored in `session_diagnostics` | Resets on session restart |
| `session.title` | First turn (asynchronous background task) | Yes — SQLite `sessions.title` | Non-blocking; falls back to truncating first input if LLM fails |

All `RuntimeStats` fields are per-session counters and are reset at every session
transition (`/clear new`, `/session load`) by `RuntimeStats.reset_session()` in
`scripts/agent/context.py`, so the "Resets on session restart" claims above hold
for every `ctx.stats` row. The counters owned by `LLMClient` and `HistoryManager`
(`parse_errors`, `heartbeat_timeouts`, `reconnects`, `compress_count`,
`fallback_truncate_count`) are process-lifetime: they survive transitions and are
labeled as such in the persisted summary via the `counter_scopes` key
(`agent_10_05`).

## Keywords

- partial-completion model
- workflowengine integration
- state changes per turn
- turn-state mutation reference
- ADR-001
- workflow execution mandatory
