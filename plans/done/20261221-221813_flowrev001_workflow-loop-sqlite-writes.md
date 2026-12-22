## Goal
- Close the documented-threading-boundary gap: make every turn-path workflow-SQLite write and every turn-path audit-Writer append execute off the event loop through serialized worker calls, so the code matches `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` "Threading boundary" and a busy workflow DB or a slow audit Writer can no longer stall the event loop. The Issue's posture decision is recorded here (Design): offload, not an authorized event-loop exception.

## Priority
Medium

## Scope
- **In-Scope**: offload the turn-path `StateStore` connection operations (`update_task_status`, `begin_stage_if_new`, `finish_attempt`, `record_artifact`, `create_task`, `get_task_by_id`, `record_tool_call`, `finalize_tool_call`) called from async call sites; offload the turn-path audit-Writer appends (`record_tool_intent`, `record_tool_exec`, `_record_round_exec`, `audit_workflow_start`, `record_transport_failure`); serialize `StateStore` connection use against concurrent offloaded calls; update the threading-boundary doc.
- **Out-of-Scope**: the `session.sqlite` turn writes (already offloaded by `scripts/agent/turn_persistence.py`); startup/shutdown-thread `StateStore` calls (`recover_stale_attempts`, shutdown interrupt handling) which never run on the event loop; the tool-loop audit *content* (unchanged); `ragvec002` (different subsystem); any change to `SQLiteHelper`, `SocketWriter`, or `audit_store` internals.
- **Dependencies**: N/A: none. flowrev002 (unguarded halted write) touches the same call sites; plans are sequenced by row order in this table and its sister plan, not by a hard dependency.

## Background
`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` "Threading boundary" states "The event loop never executes turn-path SQLite calls" and permits only one exception form: a cross-thread-reused connection opened `check_same_thread=False` and used sequentially. The workflow engine and tool loop currently violate the rule: async call sites perform synchronous `StateStore` writes and synchronous audit-socket appends on the loop thread.

## Problem
`WorkflowEngine.run`/`_run_stage` call `StateStore.update_task_status`, `begin_stage_if_new`, `finish_attempt`, `record_artifact` synchronously on the loop against one long-lived connection; `WorkflowEngineAdapter.execute_turn` writes `create_task`/status transitions the same way; the tool loop's `record_tool_intent`/`record_tool_exec`/`_record_round_exec` block on the audit Writer socket with a 5 s timeout, and `record_tool_call`/`finalize_tool_call` write `tool_call_state` rows on the loop. A workflow-DB lock (busy_timeout 30 s, shared with rotation/checkpoint processes) or a busy Writer can freeze the event loop for that duration.

## Reason for Change
The Issue (Medium) asks for an explicit recorded decision. Production runs show the workflow DB is shared with maintenance processes, so the stall risk is real; the repo already ships the offload pattern for session writes (`turn_persistence`, `tool_run_recorder` serialization events), making the offload option the low-risk, contract-compliant choice.

## Implementation Intent
Keep `StateStore`'s synchronous API for non-async callers. Open its connection `check_same_thread=False` and serialize all connection use with an internal lock. At async turn-path call sites, run the store operations through `asyncio.to_thread`. Give `agent.tool_audit` a dedicated single-worker executor for Writer appends so append arrival order stays deterministic, and route the turn-path append helpers through it with `await`. No sink's write content, ordering contract, or failure semantics change.

## Requirements
- `REQ-001`: `StateStore` opens its workflow connection with `check_same_thread=False` and serializes every connection operation with an internal lock, so offloaded calls from several worker threads never touch the connection concurrently.
- `REQ-002`: Every turn-path `StateStore` operation reachable from an async call site (engine status/attempt/artifact writes, adapter `create_task`/`get_task_by_id`/exit-status writes, tool-loop `record_tool_call`/`finalize_tool_call`) executes off the event loop via `await asyncio.to_thread(...)`.
- `REQ-003`: The `StateStore` synchronous public API stays unchanged for non-async callers (orchestrator startup recovery, shutdown coordinator, session diagnostics, sync tests); the offload happens at async call sites, not by replacing the sync methods.
- `REQ-004`: `scripts/agent/tool_audit.py` owns one dedicated single-worker executor; the turn-path appends `record_tool_intent`, `record_tool_exec`, `audit_workflow_start`, the round-exec record, and `record_transport_failure` submit to it and are awaited, preserving append arrival order and existing timeout/failure semantics.
- `REQ-005`: A new regression test proves turn-path store writes and audit appends run on a worker thread (not the loop thread), are serialized (never concurrent on the store connection), and preserve per-call ordering under a gathered tool group.
- `REQ-006`: The threading-boundary section records the two shipped patterns (serialized `StateStore` cross-thread reuse as the authorized exception; dedicated audit-append executor) and the recorded posture decision.
- `REQ-007`: Existing characterization suites (`tests/agent/workflow/`, `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_preparation.py`, integration audit-correlation tests) pass unchanged in observable behavior.
- `REQ-008`: Full validation and deployment hand-off: gates, diff-cover to threshold, deploy per the deploy skill with the agent restart prerequisite.

## Implementation Target Files
**Freeze status**: Frozen
Amended 2026-12-22 (scope): added tests/agent/test_tool_loop_guard_wiring.py — The row 07 offload moved the guard increment behind an executor await, so the pinned visibility now depends on scheduler timing (red under CPU contention 4/8, deterministic at HEAD 6/6); approved by the owner 2026-12-22
Amended 2026-12-22 (fallout): added scripts/shared/store_offload.py — The offload mechanism chosen by the owner (dedicated single-worker executor, prefix store-offload) requires a shared module not enumerated when the table was frozen; completion order must be observable for the FIFO pins (REQ-005)

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Modify: open connection `check_same_thread=False`; add an internal serialization lock around all connection operations | Long-lived shared connection used from offloaded worker threads must stay sequentially used only | REQ-001; REQ-003 | `scripts/agent/workflow/state_store.py` `__init__` opens `SQLiteHelper(target="workflow")` once (`self._db.open(write_mode=True, row_factory=True)`), `update_task_status`, `begin_stage_if_new`, `finish_attempt`, `record_artifact`, `record_tool_call`, `finalize_tool_call`, `interrupt_when` (checked in Step 2) | `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py` | Verified |
| `scripts/agent/workflow/workflow_engine.py` | Modify: `run` and `_run_stage` await the store writes via `asyncio.to_thread` | Engine status/attempt/artifact writes execute on the loop today | REQ-002 | `scripts/agent/workflow/workflow_engine.py` `async def run` (`self._store.update_task_status(...)` "running"/"halted"/"failed"/"completed"), `async def _run_stage` (`begin_stage_if_new`, `finish_attempt` x5, `record_artifact`) (checked in Step 2) | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Verified |
| `scripts/agent/workflow_engine_adapter.py` | Modify: `execute_turn` awaits the turn-entry task creation/read and the exit-status write offloaded | `_init_workflow_task` (sync, `create_task`/`get_task_by_id`/`audit_workflow_start`) and `_record_exit_status` (sync, `update_task_status`) run on the loop inside `async def execute_turn` | REQ-002; REQ-004 | `scripts/agent/workflow_engine_adapter.py` `async def execute_turn` calls `self._init_workflow_task(` and `self._record_exit_status(exit_reason, task)`; `_run_turn_entry` halt write `self._state_store.update_task_status(task.task_id, "halted")` (checked in Step 2, Step 3) | `tests/agent/test_orchestrator.py`, `tests/agent/workflow/test_adapter_guards.py`, `tests/agent/workflow/test_adapter_store_ownership.py` | Verified |
| `scripts/agent/tool_audit.py` | Modify: add the dedicated single-worker append executor; offload `audit_workflow_start` and route `record_transport_failure` through the same executor | Turn-path Writer appends must leave the loop while keeping append arrival order deterministic | REQ-004 | `scripts/agent/tool_audit.py` `def append_event` (blocking client call), `def audit_workflow_start` (line ~347); `scripts/agent/tool_result_audit.py` `async def record_transport_failure` already offloads via `asyncio.to_thread` (`(checked in Step 2, Step 3)`) | `tests/agent/test_tool_audit.py` | Verified |
| `scripts/agent/tool_result_audit.py` | Modify: `record_tool_intent` and `record_tool_exec` become awaitable offloads submitting to the `tool_audit` executor | Both block on the Writer socket (5 s timeout) on the loop today | REQ-004 | `scripts/agent/tool_result_audit.py` `def record_tool_intent` (calls `append_event`), `def record_tool_exec` (checked in Step 2) | `tests/agent/test_tool_audit.py`, `tests/agent/test_tool_preparation.py` | Verified |
| `scripts/agent/tool_run_recorder.py` | Modify: `_record_round_exec` becomes awaitable offload through the `tool_audit` executor | Round-exec audit append runs synchronously on the loop next to the already-offloaded serialization events | REQ-004 | `scripts/agent/tool_run_recorder.py` `async def _record_round_serialization_events` (already `await asyncio.to_thread` per event), `def _record_round_exec` (checked in Step 2) | `tests/integration/test_shell_audit_correlation.py`, `tests/agent/test_dedup_audit_correlation.py` | Verified |
| `scripts/agent/tool_runner.py` | Modify: async call sites await the offloaded helpers (`_record_pending_state`, `_finalize_state` recorder writes, intent gate, exec record) | Tool-loop `tool_call_state` writes and audit appends run synchronously on the loop, including inside gathered groups | REQ-002; REQ-004 | `scripts/agent/tool_runner.py` intent gate calls `record_tool_intent(...)`; `_run_group_calls` gathers `_recorded_call` concurrently; `_record_pending_state`/`_finalize_state` call `recorder.record_tool_call(`/`recorder.finalize_tool_call(` (`recorder` is the `StateStore` wired at `scripts/agent/factory.py` `ctx.workflow.tool_call_recorder = store`); `def _record_round_exec(` call site after the awaited serialization events (checked in Step 2, Step 3) | `tests/agent/test_tool_preparation.py`, `tests/agent/test_dedup_audit_correlation.py` | Verified |
| `tests/agent/test_turn_path_write_offload.py` | Create: regression tests for offload, serialization, and ordering | New file: no test currently asserts the loop never performs these writes | REQ-005 | `scripts/agent/turn_persistence.py` module docstring documents the offload pattern this test mirrors (checked in Step 3) | itself | Verified |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify: threading-boundary section records the shipped `StateStore` serialized-reuse pattern and the audit-append executor | The doc must match the shipped posture decision | REQ-006 | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` "Threading boundary" ("The event loop never executes turn-path SQLite calls.", single authorized exception paragraph) (checked in Step 2) | N/A: doc file | Verified |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify: replace the fixed-sleep race in the non-serial parametrization with a recorded-completion event so the cross-call visibility pin is deterministic under the row 07 offload | The row 07 offload moved the guard increment behind an executor await, so the pinned visibility now depends on scheduler timing (red under CPU contention 4/8, deterministic at HEAD 6/6); approved by the owner 2026-12-22 | REQ-007 / AC-7 | tests/agent/test_tool_loop_guard_wiring.py:112-115 (sleep-based observation); scripts/agent/tool_runner.py:412-414 (run_store_call), 437 (guard.record_tool_result) | itself | Verified |
| `scripts/shared/store_offload.py` | New: helper module exposing run_store_call, the single-worker store executor shared by rows 02/03/05/06/07 | The offload mechanism chosen by the owner (dedicated single-worker executor, prefix store-offload) requires a shared module not enumerated when the table was frozen; completion order must be observable for the FIFO pins (REQ-005) | REQ-005 / AC-5 | scripts/shared/store_offload.py:run_store_call; call sites in scripts/agent/workflow/workflow_engine.py:244-260, scripts/agent/tool_runner.py:157-163 | `tests/agent/test_turn_path_write_offload.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/helper.py` | `check_same_thread` semantics (`open()`/`__init__` options), write-gate consultation on every write entry, `interrupt_when` | REQ-001 |
| `scripts/audit_store/socket_writer.py` | `threading.Lock` already serializes socket exchanges; `DEFAULT_REQUEST_TIMEOUT_SECONDS = 5.0` failure budget stays unchanged | REQ-004 |
| `scripts/audit_store/ipc_protocol.py` | timeout constant the append paths inherit | REQ-004 |
| `scripts/agent/context.py` | `ToolCallRecorder` protocol (sync) implemented by `StateStore`; stays sync under REQ-003 | REQ-002; REQ-003 |
| `scripts/agent/turn_persistence.py` | the shipped offload pattern and its ordering language to mirror | REQ-005 |
| `scripts/agent/factory.py` | `ctx.workflow.tool_call_recorder = store` wiring proves recorder == `StateStore` | REQ-002 |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | engine/recovery behavior described there stays valid (startup-thread recovery is out-of-scope) | REQ-003 |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | DB-ownership text (`workflow.sqlite` owned by `StateStore`) must remain consistent | REQ-006 |

## Acceptance Criteria
- `AC-1` (REQ-001): a store operation issued from a worker thread while another is in flight never raises `sqlite3.ProgrammingError` or interleaves; the internal lock is held for the full operation.
- `AC-2` (REQ-002): with an injected slow store method (e.g. 100 ms sleep), a heartbeat coroutine keeps running on the loop while the write completes off-thread, for each listed operation.
- `AC-3` (REQ-003): every existing `StateStore` sync caller and test continues to pass without signature changes.
- `AC-4` (REQ-004): appends from a gathered group arrive at the Writer in the same relative order they were submitted; `record_transport_failure` no longer uses the default executor.
- `AC-5` (REQ-005): the new test file passes in the suite; loop-thread identity assertion fails against the pre-change code path (verified by running it before the production edits land, as a red regression baseline).
- `AC-6` (REQ-006): the doc's threading-boundary section describes exactly the shipped patterns and names the posture decision.
- `AC-7` (REQ-007): characterization suites pass unchanged.

## Tests
- New `tests/agent/test_turn_path_write_offload.py` (REQ-005): (a) thread-identity — patch the store/append seams to record `threading.get_ident()` and assert it differs from the loop thread for each turn-path call; (b) serialization — two concurrent `await`ed `tool_call_state` writes from a gathered group execute one after another on the store (observed with a barrier that would deadlock under concurrent connection use if the lock were missing, so it must not deadlock); (c) ordering — intent/exec/round appends from a gathered group arrive in submission order; (d) failure semantics preserved — `AuditUnavailableError` and `IntentRecordUnavailableError` still surface at the same call sites after the await.
- Existing suites as characterization (REQ-007): `uv run pytest tests/agent/workflow tests/agent/test_tool_audit.py tests/agent/test_tool_preparation.py -q`, plus the audit-correlation integration tests (`-m integration` run per `rules/toolchain.md`).

## Documentation Impact
Required: the DB "module boundaries and helper" doc (docs/00_index.md task area: DB API/operations; `check_docs_consistency.py --domain db`) gains the shipped offload patterns in its "Threading boundary" section (`REQ-006`); the agent workflow-engine and platform-database docs are checked for consistency but need no text change (they describe ownership and recovery, which stay). Doc target row: `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`.

## Assumptions
- The posture decision is "offload" (Design D1); the Issue authorizes either recorded outcome, and the repo precedent plus the 30 s busy_timeout make offload the recommended path the owner is asked to confirm only if they object.
- The asyncio default executor remains adequately sized for the added store offloads (they are serialized by the store lock, so throughput is bounded by the store, not the pool).
- `check_same_thread=False` on the workflow connection does not weaken any other guarantee: WAL, busy_timeout, write gate, and `interrupt_when` are thread-agnostic.
- Single-turn-at-a-time orchestration means no second event loop exists; one worker executor per concern is sufficient.
- Step 8b overlap judgment (report-only, `check_plan_target_overlaps.py`): the active plans mcpcallrev002 (`tool_result_audit.py` shared length constant, `tool_runner.py` `_emit_tool_result` logging), mcpcallrev003 (`_execute_with_dag` return-shape deletion), mcpcallrev004, mcpcallrev005, mcpcallrev006 (`tool_run_recorder.py` label literal) target the same files but different functions/aspects from this Plan's threading offload; judged compatible (Step 8b).

## Unknowns
| ID | Unknown Description | Evidence missing | Resolution path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether any audit-consumption tool assumes strict global arrival order of `audit.sqlite` events across concurrent tool groups (not just per-call correlation) | No consumer asserts global seq order found in `scripts/` or `tests/`; an external consumer is unverifiable from this repo | Implementation runs the correlation integration tests; if one fails, scope the ordering fix to a shared append executor in `tool_audit` (already the chosen design) | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Modify | Medium | 10 | High (98% single author) | not applicable (rsynced) |
| `scripts/agent/workflow/workflow_engine.py` | Modify | Medium | 7 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/workflow_engine_adapter.py` | Modify | Medium | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_audit.py` | Modify | Medium | 7 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/tool_result_audit.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_run_recorder.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/tool_runner.py` | Modify | High | 7 | High (95% single author) | not applicable (rsynced) |
| `tests/agent/test_turn_path_write_offload.py` | Create | Low | N/A (new file) | N/A (new file) | not applicable (rsynced) |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_tool_loop_guard_wiring.py` | Modify | Not assessed (amendment 2026-12-22) | N/A | N/A | Not assessed (amendment 2026-12-22) |
| `scripts/shared/store_offload.py` | Modify | Not assessed (amendment 2026-12-22) | N/A | N/A | Not assessed (amendment 2026-12-22) |

## Design
Consumer scan (Step 3, `tools/scan_change_consumers.py` per symbol `update_task_status`, `begin_stage_if_new`, `finish_attempt`, `record_artifact`, `record_tool_call`, `finalize_tool_call`): candidates are ADR test citations plus `scripts/agent/startup_mcp_starter.py` (`record_tool_call`/`finalize_tool_call` citation row) — `scripts/agent/startup_mcp_starter.py` is not affected: it calls the sync API on the startup thread (REQ-003 keeps sync methods); not affected: `tests/` pins are characterization consumers of the unchanged sync API. No persisted-schema change (no DDL, no column change) — `rules/persisted-schema-change.md` not loaded.

Predictable fallout check (Step 3): module size — current sizes `workflow_engine.py` 17719 B, `workflow_engine_adapter.py` 18858 B, `state_store.py` 21128 B, `tool_runner.py` 28129 B (tightest, ~4.6 KB headroom), `tool_result_audit.py` 5739 B, `tool_run_recorder.py` 6170 B, `tool_audit.py` 20253 B; all under the 32768 B gate and the planned edits are call-site awaits, so no split row (keep `tool_runner.py` growth small). Skill size: no covered instruction file gains text. Pinned counts: no `tests/` count pin on audit or tool-call-state row totals found. Tool inventory: none changed. Generated blocks: docs domain `db`/`agent` consistency gates cover the doc row.

Decision D1 (posture): offload turn-path writes (recommended) vs record them as authorized event-loop exceptions. Chosen: offload. Ground: the db_04 rule already states the event loop never executes turn-path SQLite calls; the workflow DB carries `sqlite_busy_timeout_ms = 30000` (`config/agent.toml`) and is shared with rotation/checkpoint writers; `turn_persistence` and `tool_run_recorder` prove the pattern ships. Compatibility impact: none to callers (sync API kept).
Decision D2 (`StateStore` connection safety): internal `threading.Lock` around every connection operation + `check_same_thread=False`, satisfying the doc's single authorized exception ("used sequentially only, never concurrently") under `asyncio.to_thread` offload. Rejected: per-call short-lived connections for workflow DB (would break `interrupt_when`/shutdown-coordination on the long-lived connection); per-method async API replacing sync API (ripples into the `ToolCallRecorder` protocol fakes in tests and startup-thread callers).
Decision D3 (audit append ordering): a dedicated single-worker executor owned by `scripts/agent/tool_audit.py`; `append_event` call sites for turn-path events submit to it and await. Rejected: bare `asyncio.to_thread` per append (default multi-worker pool would let gathered groups scramble Writer arrival order and seq assignment). `SocketWriter`'s existing lock and 5 s timeout stay as-is (it already tolerates multi-thread clients).
Ordering contract: per-call ordering is preserved by sequential `await`s; cross-call order within a gathered group is preserved by FIFO submission to the single-worker audit executor and by the store lock for `tool_call_state` rows.
Validation quality baseline (Step 5): tree clean against `master` (`e0364488b`), so `diff-cover` measures no changed lines before implementation; suite baseline recorded 2026-12-21 at `8f5dad4e0`: 20308 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7). Implementation must raise diff coverage of changed `scripts/` lines to the 90% threshold.
Architecture (Step 5, `lint-imports` contracts): no new cross-layer imports (all edits stay within `agent.*`; `agent` must not import `mcp_servers` etc. — unchanged). Operational dependency inspection: production agent (started for the REQ-008 verification) holds `/opt/llm/db/workflow.sqlite` and the audit Writer socket; planning is code-only, and the deployment step restarts the agent, which releases both (`fuser` check of the sqlite file not run: tool not confirmed on host; recorded as not run).

## Implementation steps
1. **Phase 1: Store serialization foundation**
   - [ ] Add the internal lock and `check_same_thread=False` connection open in `scripts/agent/workflow/state_store.py` (REQ-001; `scripts/agent/workflow/state_store.py`). Sync behavior and API unchanged; run `uv run pytest tests/agent/workflow -q` as a characterization gate before the next phase.
2. **Phase 2: Turn-path call-site offloads**
   - [ ] Await `asyncio.to_thread` store calls in `run`/`_run_stage` in `scripts/agent/workflow/workflow_engine.py` (REQ-002; `scripts/agent/workflow/workflow_engine.py`).
   - [ ] Offload the turn-entry create/read/audit-start and the exit-status/halt writes in `scripts/agent/workflow_engine_adapter.py` (REQ-002; REQ-004; `scripts/agent/workflow_engine_adapter.py`).
   - [ ] Add the dedicated append executor and offload `audit_workflow_start` / route `record_transport_failure` in `scripts/agent/tool_audit.py` (REQ-004; `scripts/agent/tool_audit.py`).
   - [ ] Make `record_tool_intent`/`record_tool_exec` awaitable offloads in `scripts/agent/tool_result_audit.py` (REQ-004; `scripts/agent/tool_result_audit.py`).
   - [ ] Make `_record_round_exec` an awaited offload in `scripts/agent/tool_run_recorder.py` (REQ-004; `scripts/agent/tool_run_recorder.py`).
   - [ ] Await the offloaded helpers at the intent gate, state-pending/finalize writes, and round-exec call sites in `scripts/agent/tool_runner.py` (REQ-002; REQ-004; `scripts/agent/tool_runner.py`).
   - [ ] New: helper module exposing run_store_call, the single-worker store executor shared by rows 02/03/05/06/07 (REQ-005; `scripts/shared/store_offload.py`) — amendment 2026-12-22
3. **Phase 3: Regression tests**
   - [ ] Create `tests/agent/test_turn_path_write_offload.py` covering thread identity, serialization, append ordering, and preserved failure semantics (REQ-005; `tests/agent/test_turn_path_write_offload.py`).
   - [ ] Modify: replace the fixed-sleep race in the non-serial parametrization with a recorded-completion event so the cross-call visibility pin is deterministic under the row 07 offload (REQ-007; `tests/agent/test_tool_loop_guard_wiring.py`) — amendment 2026-12-22
4. **Phase 4: Documentation**
   - [ ] Record the shipped patterns and the posture decision in the "Threading boundary" section of `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` (REQ-006; `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`).
5. **Phase 5: Verification and deployment hand-off**
   - [ ] Run the canonical full-suite command `uv run python tools/run_validation_gates.py --full --only pytest,diff-cover` (`rules/toolchain.md` section 7; corrected in this cycle), `uv run lint-imports`, and the audit-correlation integration tests; diff coverage of changed `scripts/` lines ≥ 90% (REQ-007; REQ-008; `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_run_recorder.py`, `scripts/agent/tool_runner.py`).
   - [ ] Hand-off to `skills/deploy/SKILL.md` (deploy is the user's decision, approval gate; prerequisite: the change is committed and pushed first; the running agent must be restarted after deploy so the new threading posture takes effect) (REQ-008; `scripts/agent/workflow/state_store.py`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/agent/workflow/state_store.py` | Unit (existing suites unchanged) + new offload/serialization tests | `uv run pytest tests/agent/workflow tests/agent/test_turn_path_write_offload.py -q` | All pass; no `ProgrammingError` under concurrent awaits |
| `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_run_recorder.py`, `scripts/agent/tool_runner.py` | Unit + integration audit correlation | `uv run pytest tests/agent/test_tool_audit.py tests/agent/test_tool_preparation.py -q` then the audit-correlation integration tests | Append order and failure semantics unchanged |
| Whole Plan | Full filtered suite + diff-cover | `uv run python tools/run_validation_gates.py --full` | Suite passes; diff coverage ≥ 90% on changed `scripts/` lines |
| Whole Plan | Architecture | `uv run lint-imports` | Contracts pass (no new cross-layer imports) |
| `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | Docs gate | `uv run python tools/run_validation_gates.py` (fast, docs rows) + `uv run python tools/check_docs_consistency.py --domain db` | Gates pass; doc claims consistent with code |

## Risks
- **Risk**: gathered tool groups now submit store writes and appends concurrently, changing the timing of audit `seq` assignment relative to tool completion → **Mitigation**: dedicated single-worker audit executor (FIFO submission order) and store lock; audit-correlation integration tests are characterization gates (Phase 5).
- **Risk**: a deadlock if a store method that already holds the lock issues another store call or a heartbeat test misuses the barrier → **Mitigation**: the lock is held per single operation (no nested store calls inside one operation); verify `interrupt_when` arming/disarming path stays lock-free at store level; the serialization test asserts no deadlock under two concurrent writes.
- **Risk**: shutdown paths that interrupt a long write via `interrupt_when` now interrupt a write running on a worker thread → **Mitigation**: SQLite `interrupt()` and the progress-handler interrupt are thread-safe by design; existing shutdown tests (`tests/agent/test_shutdown_budget*.py`, `test_resource_shutdown_coordinator*` naming) run in Phase 5 full-suite pass.
- **Risk**: `tool_runner.py` is near the 32768 B module-size gate (28129 B) → **Mitigation**: only `await`/wrapper edits there (~tens of lines); monitor with `uv run python tools/check_module_size.py` in Phase 5.
- **Risk**: constraint from the 30 s `sqlite_busy_timeout_ms` means an offloaded write can occupy the store's worker for 30 s and queue later writes → **Mitigation**: queueing is the intended behavior (the loop stays responsive); record in the doc row that store writes queue, and keep busy_timeout unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: Store serialization foundation (`scripts/agent/workflow/state_store.py`) | Completed | — | 20261222-134934 |  |
| 2 | Phase 2: Turn-path call-site offloads (`scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_run_recorder.py`, `scripts/agent/tool_runner.py`) | Completed | — | 20261222-134934 |  |
| 3 | Phase 3: Regression tests (`tests/agent/test_turn_path_write_offload.py`) | Completed | — | — | Rows 08 and 10 archived: contract suite 6 pins green; loop-guard contention fix verified 24/24 (red baseline 4/8, HEAD 6/6). |
| 4 | Phase 4: Documentation (`docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`) | Completed | — | 20261222-134934 |  |
| 5 | Phase 5: Verification and deployment hand-off | Completed | — | — | Full suite + diff-cover Pass (exit 0, 2026-12-22, captured at /tmp/opencode/full_gate4.log); lint-imports 10 kept; audit-correlation integration tests green (568 passed). Deploy hand-off delivered to owner 2026-12-22 (approval gate); deploy not executed pending owner decision; prerequisite recorded: commit and push first, agent restart after deploy. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261222-102347_01_scripts_agent_workflow_state_store.py.md | 1,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_02_scripts_agent_workflow_workflow_engine.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_03_scripts_agent_workflow_engine_adapter.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_04_scripts_agent_tool_audit.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_05_scripts_agent_tool_result_audit.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_06_scripts_agent_tool_run_recorder.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_07_scripts_agent_tool_runner.py.md | 2,5 | Procedure | Completed | — | — |
| implementations/20261222-102347_08_tests_agent_test_turn_path_write_offload.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-102347_09_docs_41_db_db_04_api_and_operations-module-boundaries-and-helper.md.md | 4 | Procedure | Completed | — | — |
| implementations/20261222-125710_10_tests_agent_test_tool_loop_guard_wiring.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261222-131600_11_scripts_shared_store_offload.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261221-020057_flowrev001_workflow-loop-sqlite-writes.md` (archived at `dfa357733`; corrected in this cycle per Step 3a)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-221813
- **Evidence revision**: e0364488b8d63ccc706b2a30aa35f0f5034f724b
- **Related target files**: `scripts/agent/workflow/state_store.py`, `scripts/agent/workflow/workflow_engine.py`, `scripts/agent/workflow_engine_adapter.py`, `scripts/agent/tool_audit.py`, `scripts/agent/tool_result_audit.py`, `scripts/agent/tool_run_recorder.py`, `scripts/agent/tool_runner.py`, `tests/agent/test_turn_path_write_offload.py`, `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md`, `tests/agent/test_tool_loop_guard_wiring.py`, `scripts/shared/store_offload.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Summary and Background; db_04 "Threading boundary" | `scripts/agent/workflow/state_store.py` | 1 | AC-1 | `tests/agent/workflow/test_state_store.py`, `tests/agent/workflow/test_workflow_state_store.py` | Confirmed by repository evidence |
| REQ-002 | Issue Background (engine/adapter/tool-loop write sites) | `scripts/agent/workflow/workflow_engine.py` | 2 | AC-2 | `tests/agent/workflow/test_workflow_engine.py`, `tests/agent/workflow/test_workflow_stage_persistence.py` | Confirmed by repository evidence |
| REQ-002 | Issue Background (adapter turn-entry/exit writes) | `scripts/agent/workflow_engine_adapter.py` | 2 | AC-2 | `tests/agent/test_orchestrator.py` | Confirmed by repository evidence |
| REQ-002 | Issue Summary (tool-call-state writes) | `scripts/agent/tool_runner.py` | 2 | AC-2 | `tests/agent/test_tool_preparation.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints (recorded decision, no API churn) | `scripts/agent/workflow/state_store.py` | 1 | AC-3 | `tests/agent/workflow/test_state_store.py` | Derived from confirmed evidence |
| REQ-004 | Issue Background (audit appends, 5 s Writer timeout) | `scripts/agent/tool_audit.py` | 2 | AC-4 | `tests/agent/test_tool_audit.py` | Confirmed by repository evidence |
| REQ-004 | Issue Background (`record_tool_intent`/`record_tool_exec`) | `scripts/agent/tool_result_audit.py` | 2 | AC-4 | `tests/agent/test_tool_audit.py` | Explicit in issue |
| REQ-004 | Issue Background (round record) | `scripts/agent/tool_run_recorder.py` | 2 | AC-4 | `tests/integration/test_shell_audit_correlation.py` | Explicit in issue |
| REQ-004 | Issue Background (audit appends block the loop) | `scripts/agent/tool_runner.py` | 2 | AC-4 | `tests/agent/test_dedup_audit_correlation.py` | Confirmed by repository evidence |
| REQ-005 | Issue Testing Expectations | `tests/agent/test_turn_path_write_offload.py` | 3 | AC-5 | itself | Derived from confirmed evidence |
| REQ-006 | Issue Summary ("recorded decision") | `docs/41_db/db_04_api_and_operations-module-boundaries-and-helper.md` | 4 | AC-6 | `uv run python tools/check_docs_consistency.py --domain db` | Explicit in issue |
| REQ-007 | Issue Constraints (no behavior change) | `scripts/agent/workflow/state_store.py` | 5 | AC-7 | characterization suites in Validation plan | Derived from confirmed evidence |
| REQ-008 | Issue Acceptance Criteria (verification) | `scripts/agent/workflow/workflow_engine.py` | 5 | AC-7 | `uv run python tools/run_validation_gates.py --full` | Explicit in issue |
| REQ-007 | Amendment 2026-12-22: The row 07 offload moved the guard increment behind an executor await, so the pinned visibility now depends on scheduler timing (red under CPU contention 4/8, deterministic at HEAD 6/6); approved by the owner 2026-12-22 | tests/agent/test_tool_loop_guard_wiring.py | Phase 3 | AC-7 | itself | Confirmed by repository evidence |
| REQ-005 | Amendment 2026-12-22: The offload mechanism chosen by the owner (dedicated single-worker executor, prefix store-offload) requires a shared module not enumerated when the table was frozen; completion order must be observable for the FIFO pins (REQ-005) | scripts/shared/store_offload.py | Phase 2 | AC-5 | tests/agent/test_turn_path_write_offload.py | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261222-102347 -->
