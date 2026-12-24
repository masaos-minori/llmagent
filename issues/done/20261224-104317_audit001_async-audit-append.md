# Move the remaining turn-path audit appends off the event loop

## Priority
High

## Summary
Extend the tested turn-path write-offload contract (flowrev001) to the three remaining
audit-append groups that still execute synchronously on the asyncio event loop: the
turn_start/turn_end events, the approval-decision events, and the session-title fallback
event. Add one async append entry point next to `append_event`, migrate the three groups
to await it, so a slow audit Writer no longer stalls the event loop for up to its 5 s
request timeout per append.

## Background
- `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md` established the
  turn-path offload posture: `StateStore` calls and the tool-loop audit appends
  (`record_tool_intent`, `record_tool_exec`, the round record) leave the event loop.
  `tests/agent/test_turn_path_write_offload.py` pins this as a contract
  (`pytestmark = pytest.mark.contract`): appends run on `agent.tool_audit`'s dedicated
  single-worker `append_executor()`, submission order is completion order, and typed
  failures surface at the awaited call site.
- `AuditClient.append` reaches `SocketWriter.append`, a blocking Unix-socket round trip
  with `DEFAULT_REQUEST_TIMEOUT_SECONDS = 5.0` (`scripts/audit_store/ipc_protocol.py:32`,
  applied via `sock.settimeout` at `scripts/audit_store/socket_writer.py:102`); a slow
  audit Writer can stall a caller up to 5 s per append.
- The documented threading boundary
  (`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, "Threading
  boundary") states the event loop never executes turn-path blocking store/audit work;
  sibling turn-path modules already offload.
- The already-migrated paths do not block the loop (verified 2026-12-24 by reading
  `scripts/agent/tool_runner.py:109,111,248` and `scripts/agent/tool_result_audit.py:151`):
  intent/exec/round-record run under `run_store_call`, and the transport-failure
  diagnostics write offloads via `run_in_executor(append_executor(), ...)`.

Adversarial verification (2026-12-24):
- A fourth group is missing from the Issue: `audit_stage_completed` runs synchronously on the loop in `WorkflowEngineAdapter._run_execute_stage`.
- Offloading a whole `audit_approval` call to `append_executor()`, which the Issue offers as an option, deadlocks: the call submits to the same single worker and waits.
- A plain `run_in_executor` await can cancel a queued job, so a cancelled turn could lose a record that the synchronous call always wrote.
- `audit_workflow_start` is already off the loop (it runs inside `run_store_call`).

## Problem
Three turn-path audit groups still run the blocking `append_event` (a `.result()` wait on
the append worker, `scripts/agent/tool_audit.py:260`) directly on the event loop (line
numbers from `grep -n` reads of the cited files, 2026-12-24):

1. Turn events: `AuditEventEmitter.emit_turn_start` / `emit_turn_end`
   (`scripts/agent/audit_event_emitter.py:81,147`) are `async def` but call `append_event`
   synchronously; `scripts/agent/orchestrator.py:174` awaits them on the loop.
2. Approval events: `tool_approval._decide_approval` (async,
   `scripts/agent/tool_approval.py:201`) calls the sync `audit_approval` at five sites
   (L225,241,255,273,302); `run_approval_checks` awaits `_decide_approval` directly (no
   offload, L343ff) and is reached from `tool_runner._run_approval_gate`
   (`scripts/agent/tool_runner.py:545-560`) on the loop.
3. Title fallback event: `commands/session_title.py:_emit_fallback_audit` (sync, `append_event`
   at L66) is called from `async def generate` (L126) on the loop.

Each append blocks the loop for the Writer round trip; under audit Writer latency — a
liveness dependency, because the audit design is fail-closed — all concurrent turn work
(LLM streaming, sibling tool calls, cancellation handling, shutdown races) waits behind
every append.

## Reason for Change
The offload posture is an established, contract-tested decision (flowrev001), not a design
choice; these three groups are consistency gaps against it. The fix reuses the exact
pattern the contract test already demonstrates
(`loop.run_in_executor(append_executor(), _append_core, ...)`,
`tests/agent/test_turn_path_write_offload.py:180-182`), and the `append_executor()`
docstring already anticipates it ("for turn-path call sites in other Agent modules ...
Callers must await the result"). Normal-case impact is sub-millisecond per append and no
incident is cited; the risk is the structural up-to-5 s-per-append coupling when the audit
Writer degrades.

## Implementation Intent
Add one async entry point next to `append_event` in `scripts/agent/tool_audit.py` (e.g.
`append_event_async(ctx, event, *, mandatory)`) that submits `_append_core` to
`append_executor()` via `run_in_executor` and awaits it — mirroring
`record_transport_failure` and the `run_store_call` contract. Migrate the three groups:

- `emit_turn_start` / `emit_turn_end`: await the async entry; the `current_turn_id`
  mutation stays on the loop.
- `_decide_approval`: offload each `audit_approval` call — either an async sibling of
  `audit_approval` or offloading the whole sync call at the five sites; either satisfies
  the acceptance criteria.
- `_emit_fallback_audit`: make it async (its single caller `generate` is already async) or
  offload at the call site.

Keep the sync `append_event` for non-loop callers (startup, shutdown, store-offload worker
threads). Do not change `AuditClient`/`SocketWriter`, `run_store_call`, or the
already-offloaded intent/exec paths.

## Target Files or Areas
- `scripts/agent/tool_audit.py` (async entry point)
- `scripts/agent/audit_event_emitter.py`
- `scripts/agent/tool_approval.py`
- `scripts/agent/commands/session_title.py`
- `tests/agent/test_turn_path_write_offload.py` (contract extension)
- Existing tests pinning the migrated paths (`grep -ln` over tests for
  `append_event|audit_tool_exec|emit_turn_start|_decide_approval|_emit_fallback_audit|audit_approval`,
  2026-12-24): `tests/agent/test_tool_audit.py`, `tests/agent/test_orchestrator.py`,
  `tests/agent/test_tool_approval_paths.py`, `tests/agent/test_tool_approval_preflight.py`,
  `tests/integration/test_audit_emission_migration.py`

## Required Changes
- Add `append_event_async` (or equivalently named) to `tool_audit.py`: submit `_append_core`
  to `append_executor()`, await via `run_in_executor`; mandatory semantics unchanged.
- Migrate `emit_turn_start` / `emit_turn_end` to the async entry.
- Migrate the five `audit_approval` call sites in `_decide_approval` (async wrapper or
  call-site offload).
- Migrate `_emit_fallback_audit` (async, or offload at its single async caller).
- Extend `test_turn_path_write_offload.py`: assert the three groups' appends run on the
  append worker and that the loop keeps running while an append is held.

## Constraints
- Audit ordering: the single append worker is unchanged; submission order remains arrival
  order (contract test `test_gathered_group_appends_arrive_in_submission_order`).
- Per-call intent-before-exec ordering is preserved by the existing await chain; the
  store-offload path is not touched.
- Fail-closed: `AuditUnavailableError` / `AuditAppendUnknownError` must surface at the
  awaiting call site (contract test `test_audit_failure_surfaces_at_the_awaited_call_site`).
- The `record_tool_intent` ack contract ("the caller must not enter `dispatch_starting`
  before it returns") is unchanged — that path stays on `run_store_call`.
- The `audit_store` package (client, socket_writer, proto, store) is not modified.

## Acceptance Criteria
- No turn-path audit append executes `append_event`'s blocking `.result()` on the event
  loop thread: the three migrated groups await the offloaded entry (verified by inspection
  of the four source files and by the extended contract test).
- The extended contract test proves: (a) turn_start/turn_end, approval, and title-fallback
  appends execute on the `audit-append` worker; (b) a concurrent asyncio task makes
  progress while an append is held (loop liveness).
- All existing tests for the migrated paths pass; no pinned expectation about synchronous
  append behavior is edited except where the contract extension requires it.
- ruff and mypy clean; full validation sequence per `rules/toolchain.md`.

## Testing Expectations
- Unit: the async entry returns the record hash; `mandatory=False` counts and reports
  off-loop; typed refusals propagate through the await.
- Contract extension in `tests/agent/test_turn_path_write_offload.py` following the
  `_RecordingClient` thread-name capture pattern.
- Regression: `tests/agent/test_tool_audit.py`, `tests/agent/test_orchestrator.py`,
  `tests/agent/test_tool_approval_paths.py`, `tests/agent/test_tool_approval_preflight.py`,
  `tests/integration/test_audit_emission_migration.py`.
- Manual verification: none.

## Documentation Impact
Check whether the threading-boundary section of
`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` and
`docs/41_db/db_10_audit_store.md` describe turn-path audit appends as loop-synchronous;
if so, extend the boundary statement to cover them (behavior statement only, per the Docs
content policy — no implementation detail).

## Out of Scope
- `audit_store` package changes (client, socket_writer, proto, store).
- `run_store_call` / the store-offload worker and the tool_runner intent/exec/round-record
  paths (already off-loop).
- `record_transport_failure` (already offloads via the append executor).
- Sync callers outside the turn path (startup, shutdown, MCP servers, maintenance CLI).
- Removing the sync `append_event` entry point.
- Consolidating the 12-argument `build_event` / `audit_tool_exec` signatures into a fields
  dataclass (maintainability only, no operational impact).

## Dependencies
N/A: none. Sibling check (2026-12-24, `uv run python tools/view_workitem.py list --dir all
--since 20261124 --grep "tool_audit|audit_event_emitter|tool_result_audit|tool_approval|tool_runner|session_title"`):
only completed archived procedures touch these files; `issues/` and `plans/` are empty.
flowrev001 (`issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md`) is
the completed precedent this issue extends.

## Unresolved Questions
- Whether the two named docs pin the loop-synchronous audit posture: `Needs confirmation`
  at implementation time (grep both docs; update only if they do).
- The exact test seam for the approval-group loop-liveness assertion (holding fake writer):
  implementation choice; the contract test's `_RecordingClient` is the reference pattern.

## AI Implementation Instruction
Keep the change minimal and confined to the four listed source files plus tests. Do not
modify the `audit_store` package, `run_store_call`, or the already-offloaded paths.
Preserve audit ordering, fail-closed semantics, and the intent ack contract exactly. If
migrating a group breaks a pinned test expectation about synchronous behavior, stop and
report rather than editing the expectation. Do not implement out-of-scope items.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-104317
- **Related target files**: scripts/agent/tool_audit.py, scripts/agent/audit_event_emitter.py, scripts/agent/tool_approval.py, scripts/agent/commands/session_title.py, tests/agent/test_turn_path_write_offload.py