## Goal
- No audit append on the turn path waits for the audit Writer on the event loop.

## Priority
High

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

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
Add one awaitable append entry and move every turn-path append that still runs on the loop onto it.

## Requirements
- `REQ-001`: The turn_start, turn_end, tool_approval, stage_completed, and session-title fallback appends run on the append worker and the loop keeps running meanwhile.
- `REQ-002`: A cancellation during an append still lets the record be written and the turn-end view callback run, and a failure after cancellation is reported.
- `REQ-003`: The threading-boundary document covers the approval, turn, and title appends and the cancellation rule.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/tool_audit.py` | Modify: add `append_event_async`; make `audit_approval` and `audit_stage_completed` async. | Both append through the blocking entry. | REQ-001, REQ-002; AC-1, AC-2 | `append_event` waits on `.result()` (checked in Step 2) | `tests/agent/test_tool_audit.py` | Verified |
| `scripts/agent/audit_event_emitter.py` | Modify: await the async entry for turn_start and turn_end. | Both run on the loop. | REQ-001; AC-1 | `emit_turn_start` and `emit_turn_end` (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `scripts/agent/tool_approval.py` | Modify: await the five `audit_approval` calls. | They run on the loop. | REQ-001; AC-1 | `_decide_approval` (checked in Step 2) | `tests/agent/test_tool_approval_paths.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: await `audit_stage_completed`. | It runs on the loop and the Issue does not list it. | REQ-001; AC-1 | `_run_execute_stage` (checked in Step 2) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `scripts/agent/commands/session_title.py` | Modify: make `_emit_fallback_audit` async and await it. | It runs on the loop. | REQ-001; AC-1 | `generate` (checked in Step 2) | `tests/agent/test_turn_path_write_offload.py` | Verified |
| `tests/agent/test_turn_path_write_offload.py` | Modify: add the five-event, liveness, and cancellation cases. | The contract lives here. | REQ-001, REQ-002; AC-1, AC-2 | the `_RecordingClient` pattern (checked in Step 2) | `tests/agent/test_turn_path_write_offload.py` | Verified |
| `tests/agent/test_tool_audit.py` | Modify: await `audit_approval`. | The function becomes async. | REQ-001; AC-1 | direct calls (checked in Step 2) | `tests/agent/test_tool_audit.py` | Verified |
| `tests/agent/test_tool_approval_preflight.py` | Modify: await `audit_approval`. | The function becomes async. | REQ-001; AC-1 | `_audit_approval` calls (checked in Step 2) | `tests/agent/test_tool_approval_preflight.py` | Verified |
| `tests/agent/test_audit_log_format.py` | Modify: await `audit_approval`. | The function becomes async. | REQ-001; AC-1 | direct calls (checked in Step 2) | `tests/agent/test_audit_log_format.py` | Verified |
| `tests/agent/test_orchestrator.py` | Modify: replace the `audit_stage_completed` mock with an async mock. | A plain mock cannot be awaited. | REQ-001; AC-1 | the adapter patch (checked in Step 2) | `tests/agent/test_orchestrator.py` | Verified |
| `tests/agent/workflow/test_adapter_guards.py` | Modify: use async mocks for `audit_stage_completed`. | A plain mock cannot be awaited. | REQ-001; AC-1 | the adapter patches (checked in Step 2) | `tests/agent/workflow/test_adapter_guards.py` | Verified |
| `tests/agent/workflow/test_session_diagnostics_wiring.py` | Modify: use an async mock for `audit_stage_completed`. | A plain mock cannot be awaited. | REQ-001; AC-1 | the adapter patch (checked in Step 2) | `tests/agent/workflow/test_session_diagnostics_wiring.py` | Verified |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify: name the covered paths and the cancellation rule. | It already claims offload for the turn path. | REQ-003; AC-3 | Threading boundary (checked in Step 2) | N/A: no test covers it | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/store_offload.py` | The store worker that already offloads other appends | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The contract test shows each of the five events appended on the `audit-append` worker while another task progresses.
- `AC-2` (`REQ-002`): A test cancels a waiting caller while an earlier append holds the worker: both records arrive, and a cancelled turn_end still runs the callback.
- `AC-3` (`REQ-003`): db_04 states the covered paths and the rule.

## Tests
- Offload of each event, loop liveness, cancellation, and the existing suites with only call-style edits.

## Documentation Impact
db_04 only; db_10 states nothing about the loop.

## Assumptions
- Intent and completion records and workflow_start already run on the store worker.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/tool_audit.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/audit_event_emitter.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/tool_approval.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Low | N/A | N/A | rsynced |
| `scripts/agent/commands/session_title.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_turn_path_write_offload.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_audit.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_tool_approval_preflight.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_audit_log_format.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/test_orchestrator.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_adapter_guards.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/workflow/test_session_diagnostics_wiring.py` | Modify | Low | N/A | N/A | rsynced |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify | Low | N/A | N/A | not applicable |

## Design
`append_event_async` submits `_append_core` to `append_executor()` and awaits it through `asyncio.shield`, so a cancellation never drops a queued record; when the caller is cancelled, a later append failure is logged and counted by a done callback. `audit_approval` and `audit_stage_completed` become async in place (no sync production caller remains). Whole sync audit functions are never submitted to `append_executor()`: they submit to that single worker and wait, which deadlocks. `append_event` stays for worker-thread and non-loop callers. `emit_turn_end` still runs the turn-end view callback when it is cancelled during the append, then re-raises. The new await after the answer is saved is a cancellation point: a cancel there rolls the turn back like any other cancel, and the stage_completed record is still written.

Amended 2026-12-24 by adversarial verification before procedure generation.

## Implementation steps
1. **Phase 1: Code, tests, and documents**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002, REQ-003; `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_approval.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/commands/session_title.py`, `tests/agent/test_turn_path_write_offload.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_audit_log_format.py`, `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_session_diagnostics_wiring.py`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/ tests/integration/test_audit_emission_migration.py` | pass | not run |
| scripts/ | Static | `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | pass | clean at HEAD |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: A cancellation drops a queued audit record → **Mitigation**: Shield the submitted append.
- **Risk**: Deadlock on the single append worker → **Mitigation**: Only `_append_core` is submitted to it.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Code, tests, and documents | Completed | — | 20261224-112537 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-112107_01_scripts_agent_tool_audit.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_02_scripts_agent_audit_event_emitter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_03_scripts_agent_tool_approval.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_04_scripts_agent_workflow_engine_adapter.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_05_scripts_agent_commands_session_title.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_08_tests_agent_test_tool_approval_preflight.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_09_tests_agent_test_audit_log_format.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_12_tests_agent_workflow_test_session_diagnostics_wiring.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261224-112107_13_docs_41_db_db_04_api_and_operations-module-boundaries-and-helper.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-104317_audit001_async-audit-append.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-111622
- **Evidence revision**: b261eb7d09f2bffb008659958a37a03209c307eb
- **Related target files**: `scripts/agent/tool_audit.py`, `scripts/agent/audit_event_emitter.py`, `scripts/agent/tool_approval.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/commands/session_title.py`, `tests/agent/test_turn_path_write_offload.py`, `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_approval_preflight.py`, `tests/agent/test_audit_log_format.py`, `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_session_diagnostics_wiring.py`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/tool_audit.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/tool_audit.py` | 1 | AC-1, AC-2 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/audit_event_emitter.py` | 1 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/tool_approval.py` | 1 | AC-1 | `tests/agent/test_tool_approval_paths.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/workflow_engine_adapter.py` | 1 | AC-1 | `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `scripts/agent/commands/session_title.py` | 1 | AC-1 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-2 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `tests/agent/test_turn_path_write_offload.py` | 1 | AC-1, AC-2 | `tests/agent/test_turn_path_write_offload.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_audit.py` | 1 | AC-1 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_tool_approval_preflight.py` | 1 | AC-1 | `tests/agent/test_tool_approval_preflight.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_audit_log_format.py` | 1 | AC-1 | `tests/agent/test_audit_log_format.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/test_orchestrator.py` | 1 | AC-1 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/workflow/test_adapter_guards.py` | 1 | AC-1 | `tests/agent/workflow/test_adapter_guards.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/workflow/test_session_diagnostics_wiring.py` | 1 | AC-1 | `tests/agent/workflow/test_session_diagnostics_wiring.py` | Confirmed by repository evidence |
| REQ-003 | Required Changes | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 1 | AC-3 | targeted tests | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-112107 -->
