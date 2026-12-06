## Goal

Make the two crash windows identifiable from persisted state across processes.

## Scope
**Release unit**: E tests

Phase 6 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 20): Modify: add the two crash points — after the intent commit and before dispatch, and after dispatch and before completion — as cross-process cases.

## Assumptions

- Baseline (2026-12-04): the file exists and covers the call-state crash matrix across processes; the integration marker excludes it from the default run. Confirmed on 2026-12-06: cases `c01`-`c08`, `pytestmark = pytest.mark.integration`.
- Correction (2026-12-06): the existing matrix asserts the dedup ledger through the three sources (control API, recovery service, mapping from the ledger row). Its child model performs only store operations and no Agent-side state-row step, so the two windows this row names had no cross-process case here. The implementation adds a second child that writes the tool-call row through the production writers (`record_tool_call`, `finalize_tool_call`) and dies at each window; the persisted stage is read from the same file by the parent process.
- Correction (2026-12-06): the intent-event append itself is not observable in this file, because the Writer process is still open (Plan Blocker 3, SHARED-009). The window is identified through the persisted state row the intent gate writes before dispatch, which is the artifact AC-6 names; the intent-commit boundary is the point between that row and `dispatch_starting`. The decision itself is Plan row 5 and is asserted at unit level in `tests/agent/workflow/test_workflow_state_store.py`; this row asserts the same distinction across a process boundary, where the classification is performed by the second process from disk.
- Observed during implementation (2026-12-06): `CrashedChildRunner.wait_for_point` reads the reported points in order, so window B's point list must include the pre-dispatch point the child reports. The first run failed on that ordering (a harness ordering failure, not a red assertion); the test now lists the full path the child reaches.

## Design decisions

- Crash windows must be identified from persisted state, not from in-process memory.

## Alternatives considered

N/A: an in-process assertion cannot show what a second process sees.

## Implementation
### Target file
`tests/integration/test_call_state_crash_injection_across_processes.py`

### Procedure
Add the two cross-process crash cases: after the intent commit and before dispatch, and after dispatch and before completion.

### Method
Inject the crash at each point and assert the persisted state distinguishes never-dispatched from dispatched-with-uncommitted-completion.

### Details
The state-store side is Plan row 5.

The two cases are `test_c09_crash_between_the_intent_commit_and_dispatch_stays_replayable` and
`test_c10_crash_between_dispatch_and_the_completion_commit_is_not_replayable`. Window A leaves the
persisted row at `pending` (never dispatched) and the second process classifies it as
`interrupted`, with a replay directive carrying the child's own logical call id (REQ-007); window B
leaves it at `dispatched` with no completion commit and the second process classifies it as
`outcome_unknown`, which is in the no-auto-retry set and produces no directive. The rows are written
by the child through the production writers, and the assertions read the persisted row with a fresh
connection, so nothing is carried from the writing process. The stale decision is made by the test,
not by wall-clock, through the backdated `created_at` convention the replay-directive integration
test uses.



## Compatibility considerations

Excluded from the default run by the `integration` marker.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/integration/test_call_state_crash_injection_across_processes.py -q -m integration`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Both crash windows are asserted across processes and the integration run passes.

## Out of Scope

The crash-window implementation (Plan row 5).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-175800 | 20261206-175800 | Added `_WINDOW_CHILD_SCRIPT`, `_db_config`, `_window_payload`, `_read_tool_call_row`, and the `script` argument on `_crash_at`; the window child writes through `StateStore.record_tool_call`/`finalize_tool_call` and the parent reads the persisted row with a fresh connection. Files: tests/integration/test_call_state_crash_injection_across_processes.py |
| 2 | Add the two crash cases per Validation plan | Completed | 20261206-175800 | 20261206-175800 | `test_c09_...stays_replayable` (window A: `pending` -> `interrupted`, directive carries the child's call id) and `test_c10_...is_not_replayable` (window B: `dispatched` -> `outcome_unknown`, no directive). 10/10 pass; 5 consecutive integration runs stable. |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the integration run | Completed | 20261206-175953 | 20261206-191148 | End-of-batch run for release unit D. Full suite (section 7 filter, --cov): 17618 passed, 4 skipped, 1 failed. diff-cover on changed lines 100 percent. The single failure tests/docs/test_command_docs_sync.py::test_memory_commands_in_registry is pre-existing, reproduced at HEAD 7df285b9c3aa with this cycle's doc edit stashed, so it is not attributed to this row. |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-007, REQ-011; AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/integration/test_call_state_crash_injection_across_processes.py`
