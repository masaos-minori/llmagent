## Goal
- Remove the race between the real periodic DLQ loop and the explicit worker cycle in `test_restart_with_pending_rows`, so the test passes deterministically under parallel load, without changing production code.

## Priority
Medium

## Scope
- **In-Scope**: suspending the periodic `_dlq_loop` before the first lifespan of the test, the matching comment, and the repeated-run evidence under load.
- **Out-of-Scope**: `scripts/eventbus/dlq.py` and any production file (the worker behaves as designed, see Background); retries, skips, or `pytest-rerunfailures`; other flaky tests.
- **Dependencies**: N/A: none.

## Background
- Reproduced (checked in Step 2): `tests/eventbus/test_eventbus_dlq_outbox.py::test_restart_with_pending_rows` fails at `assert report["generated"] == 1` (`:397`, `0 == 1`) in 5 of 100 runs of the single test with `-p no:randomly` under 10 CPU-bound neighbors on this 8-core host (1 of 40, then 4 of 60); it never failed unloaded.
- Cause (checked in Step 2): the test patches `_dlq_loop` to a no-op only after the first lifespan (`:392`), so `c1` runs the real loop. `lifespan` starts it as a task at startup (`scripts/eventbus/app.py:100`), and its first cycle (`sweep_orphans`, `process_outbox`, `reconcile_missing_dlq_files`, `:175-228`) runs immediately, then sleeps 60 s (`_DLQ_INTERVAL`, `:63`). Under load that first cycle can start after the test's `_promote(db1, ...)`; it then writes the dead-letter artifact, and the lifespan shutdown cancels the task before the row is completed. In `c2` the row is still `pending` (the assertion at `:395` passes), but `process_outbox` finds a byte-identical artifact and takes the idempotence branch (`scripts/eventbus/dlq.py:508-513`), which completes the row without counting it in `generated`, so `generated == 0`.
- The race is in the test, not in production: the idempotence branch is the designed crash-window behavior (`process_outbox` docstring, `:457-476`). The module's own `client` fixture already suppresses the loop for the same reason ("a live loop cycle would race with the fault injection", `:38-47`).
- Fix probe (checked in Step 2, not kept): a scratch copy of the test with `_dlq_loop` suppressed before `c1` passed 80 of 80 runs under the same load.

## Problem
A scheduling-dependent result fails a correct change and costs an investigation.

## Reason for Change
The full suite has flaked once per few runs for this test.

## Implementation Intent
Patch `eb_app._dlq_loop` to the existing no-op before `c1` starts, keep the test's intent (a pending row survives a restart and the first explicit cycle on a fresh connection processes it), and update the comment.

## Requirements
- `REQ-001`: `test_restart_with_pending_rows` suspends the periodic loop before the first lifespan, so only the explicit `_worker` cycle processes the row.
- `REQ-002`: the cause is stated in the test comment and the commit message.
- `REQ-003`: the test passes 100 of 100 runs under the load of the Background, and the other eventbus tests are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/eventbus/test_eventbus_dlq_outbox.py` | Modify: move the `_dlq_loop` suppression of `test_restart_with_pending_rows` before the first lifespan and state the cause | The first lifespan runs the real loop, which races with the explicit cycle | `REQ-001`, `REQ-002`, `REQ-003`; AC-1 to AC-3 | `:352-399`: `_no_loop` patched at `:392` after `c1`; `scripts/eventbus/app.py:100,175-230`; `scripts/eventbus/dlq.py:508-513` (checked in Step 2); reproduction 5 of 100, probe 0 of 80 (checked in Step 2) | `tests/eventbus/test_eventbus_dlq_outbox.py` | Verified |

Rules: one row per file, paths in backticks, rows in implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/eventbus/app.py` | The loop start, interval, and shutdown | `REQ-001` |
| `scripts/eventbus/dlq.py` | The idempotence branch of `process_outbox` | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`): `_dlq_loop` is patched to a no-op before `TestClient(eb_app.app) as c1` and the later duplicate patch is removed; every assertion of the test is unchanged.
- AC-2 (`REQ-002`): the comment names the first-cycle race and the idempotence branch.
- AC-3 (`REQ-003`): 100 of 100 runs pass under 10 CPU-bound neighbors; `uv run pytest tests/eventbus/` passes; no `scripts/` file changes.

## Tests
- `REQ-001`, `REQ-003`: the repeated-run loop under load recorded in Step 2 (same command), the test file, and `tests/eventbus/`.

## Documentation Impact
N/A: a test change; production code is unchanged.

## Assumptions
- Suppressing the loop in `c1` drops no coverage the test relies on: the test's subject is the restart, and the loop task still starts and is joined (as a no-op) at shutdown.
- The load used for the evidence is 10 busy-loop processes plus the single-test run, with `-p no:randomly`; the Issue's "50 consecutive runs" is met by 100.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether other tests that open a real lifespan (not the `client` fixture) have the same first-cycle race | They were not run under load | A follow-up Issue if the implementation phase's `tests/eventbus/` run under load shows one; out of this Plan | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/eventbus/test_eventbus_dlq_outbox.py` | Modify | Low: one test of a 40-test module | 4 | High (100% single author) | not applicable (rsynced) |

## Design
- Path A (1 target row, no interface or schema change). Direct verification: the edit moves one `monkeypatch.setattr(eb_app, "_dlq_loop", _no_loop)` line above `with TestClient(eb_app.app) as c1:` and keeps the `_no_loop` stub definition; the existing second `monkeypatch.setattr` becomes redundant and is removed.
- Predictable fallout check: module size not affected (test file); skill size, pinned counts, tool inventory, and generated blocks not affected.
- Validation baseline: `N/A: no Python target under scripts/ or tools/`.

## Implementation steps
1. **Phase 1: Suppress the first-lifespan loop (`REQ-001`, `REQ-002`)**
   - [ ] Move the `_dlq_loop` suppression before `c1` and update the comment in `tests/eventbus/test_eventbus_dlq_outbox.py` (`REQ-001`, `REQ-002`).
2. **Phase 2: Validation (`REQ-003`)**
   - [ ] Run the test 100 times under 10 CPU-bound neighbors, `uv run pytest tests/eventbus/`, ruff, and mypy on the file; no deploy step, since no `scripts/` or `config/` file changes (`REQ-003`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/eventbus/test_eventbus_dlq_outbox.py` | Repeated run under load | 10 busy-loop processes and 100 runs of `uv run pytest tests/eventbus/test_eventbus_dlq_outbox.py::test_restart_with_pending_rows -q -p no:randomly` | 100 of 100 pass |
| `tests/eventbus/` | Unit | `uv run pytest tests/eventbus/ -q`; `ruff`, `mypy` on the file | all pass |

## Risks
- **Risk**: the load evidence is host dependent → **Mitigation**: the cause is derived from the code path (first cycle plus idempotence branch), not only from the counts; the probe went from 5 of 100 to 0 of 80.
- **Risk**: another test shares the race → **Mitigation**: UNK-01; the module's other tests already use the suppressed `client` fixture.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Suppress the first-lifespan loop | Completed | — | 20261129-122158 |  |
| 2 | Validation | Completed | — | 20261129-121600 | 100 of 100 runs pass under load; tests/eventbus and the full suite pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261129-114937_01_tests_eventbus_test_eventbus_dlq_outbox.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261127-120104_flowopt006_eventbus-outbox-flake.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261129-113904
- **Evidence revision**: 01358fed4f640fc016e0dc82dbf941299e75f995
- **Related target files**: `tests/eventbus/test_eventbus_dlq_outbox.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes 3 (explicit synchronization instead of a fixed wait); Background | `tests/eventbus/test_eventbus_dlq_outbox.py` | 1 | AC-1 | repeated run under load | Confirmed by repository evidence |
| REQ-002 | Acceptance Criteria 1 (the cause is stated) | `tests/eventbus/test_eventbus_dlq_outbox.py` | 1 | AC-2 | review of the comment | Confirmed by repository evidence |
| REQ-003 | Acceptance Criteria 2 and 3 | `tests/eventbus/test_eventbus_dlq_outbox.py` | 2 | AC-3 | repeated run; `tests/eventbus/` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261129-114937 -->