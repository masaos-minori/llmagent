## Goal
- Make a failed SQLite connection close log and continue on the real exception type the connection raises, keep the shutdown sequence resilient to that failure, and audit the other exception handlers in `scripts/db/helper.py` so they either match the policy or carry a recorded reason.

## Priority
Medium

## Scope
- **In-Scope**: `close`'s exception handler in `scripts/db/helper.py`; shutdown-resilience tests in `tests/db/test_sqlite_helper.py`; an exception-type audit of the handlers in `scripts/db/helper.py` with per-handler outcomes recorded in this Plan; one sentence in `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4e.
- **Out-of-Scope**: the `close_now` gate-ordering fix of `issues/done/20261218-191138_dbclose001_close-now-gate-first-reopen-safety.md` (already landed with its `TestCloseOrdering` tests); handlers outside `scripts/db/helper.py` except as recorded exempt entries (see Assumptions and UNK-01); the gate state machine itself.
- **Dependencies**: N/A: none (no ordering dependency on another Plan or Issue; this Plan's files are shared with sibling Plans of the same batch and grouped later by `tools/check_plan_target_overlaps.py`).

## Background
`SQLiteHelper.close` (`scripts/db/helper.py:481-496`) wraps `self.conn.close()` in `try` / `except OSError` / `finally` (log-and-continue, `conn = None`, read-only residue cleanup). Python 3.13 verifies that `sqlite3.Error` is not a subclass of `OSError`, so a SQLite-raised error during close — a `sqlite3.OperationalError` from `finalize` or a busy/locked condition — escapes the handler and propagates into the caller. The cliplc004 landed machine moved `close_now` before the snapshot step (`plans/done/20261124-095950_cliplc004_bounded-shutdown-machine.md` row 2, `Completed`) and added `TestCloseOrdering` to `tests/db/test_write_gate.py`; no test exercises an exception raised *by* `close` itself. Corrected at Step 3a 2026-12-21: `TestCloseOrdering` is not present in `tests/db/test_write_gate.py` at HEAD; the close-order coverage there is `test_close_steps_open_to_closing_to_closed` (`:61`) in `TestGateStateMachine` (`:57`), and the snapshot-step pattern lives in `scripts/agent/session_persister.py` (no `scripts/agent/session_snapshot.py` exists).

## Problem
Two verified defects. First, the exception type is wrong for the call it guards: an `sqlite3.Error` from `close` is never logged and never contained, so a step that calls `close` on a worker thread surfaces a raw exception instead of the log-and-continue the Issue requires. Second, the shutdown resilience the docs assert has no test for this failure mode: `close`'s own exception can break the step that calls it and, through the shared helper, the later snapshot and checkpoint steps, against `docs/23_agent/agent_02_runtime-architecture.md:162` ("Every step is independent and protected — one failing does not block the others"). The consistency audit's exempt column is empty because `rules/coding.md` names no exemption vocabulary at all; the recommended exempt scope this Plan records is framework-boundary handlers (per-step `except Exception` in `scripts/agent/resource_shutdown_coordinator.py`, which are step isolation, not db exception policy) and db-adjacent `OperationalError`-narrow handlers outside `scripts/db/` — see UNK-01.

## Reason for Change
`docs/23_agent/agent_02_runtime-architecture.md:162` states the independence property the shutdown steps rely on; the Issue asks that property to hold for a failing close. Corrected at Step 3a 2026-12-21: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` has no section 4e — its section-4 headings end at `### 4d. Write gate` (`:70`) and the recorded `:59` citation is a blank line inside section 4b at the evidence revision; this Plan's documentation change therefore creates `### 4e` recording close-failure containment rather than editing an existing sentence. The landed cliplc004 machine runs `close_now` first, which makes the close path the shutdown sequence's first connection touch — the most exposed place for an uncaught close error.

## Implementation Intent
Widen `close`'s `except OSError` to `except sqlite3.Error` (the raise site is `conn.close()`; `OSError` is not needed by it and is verified not to cover `sqlite3.Error`), keeping the `finally` reset and residue cleanup unchanged. Add tests that inject a `sqlite3.OperationalError` into `conn.close` and assert: the helper close completes, logs a warning, sets `conn = None`, and a subsequent snapshot-style and checkpoint-style step still run, following the existing resilience tests of `scripts/agent/wal_checkpoint_manager.py` and `scripts/agent/session_persister.py` (the plan originally named `session_snapshot.py`, corrected at Step 3a 2026-12-21). Then audit every `except` in `scripts/db/helper.py` (`_begin_transaction` catches bare `Exception` with rollback; `_cleanup_read_only_residue` and `open` paths catch narrower types) and record each outcome — match, widen, or exempt-with-reason — in this Plan's Design section; no handler outside `close` changes unless the audit says so.

## Requirements
- `REQ-001`: A `sqlite3.Error` raised by `conn.close()` is caught, logged as a warning, and does not propagate to the caller; the `finally` path still resets `conn` to `None` and cleans read-only residue.
- `REQ-002`: A close failure does not block the later shutdown steps: tests model a snapshot-style step and a checkpoint-style step after a failing close and show both still complete, in the resilience pattern of `scripts/agent/wal_checkpoint_manager.py` and `scripts/agent/session_persister.py` (corrected from `session_snapshot.py`, which does not exist);
- `REQ-003`: The exception type in `close`'s handler is `sqlite3.Error`; a genuine `OSError` posture is not claimed to be required by the call site (verified fact: `sqlite3.Error` is not an `OSError` subclass on the project's Python 3.13).
- `REQ-004`: Every other exception handler in `scripts/db/helper.py` is audited against this policy and its outcome (match, widen, or exempt with reason) is recorded in this Plan; handlers outside `scripts/db/helper.py` appear only as recorded exempt entries.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify: `close`'s `except OSError` becomes `except sqlite3.Error`; audit-record the other handlers | The handler guards `conn.close()`, which raises `sqlite3.Error`, not `OSError` | REQ-001, REQ-003, REQ-004 | `scripts/db/helper.py` `close` `:481-496` (`except OSError as e` at `:492`); `uv run python -c "import sqlite3; print(issubclass(sqlite3.Error, OSError))"` prints `False` (checked in Step 2) | `tests/db/test_sqlite_helper.py` | Verified |
| `tests/db/test_sqlite_helper.py` | Modify: add close-failure containment tests and a shutdown-resilience test after a failing close | The existing close and leak-safety tests live here; none injects a close exception | REQ-001, REQ-002 | `tests/db/test_sqlite_helper.py` `TestOpenLeakSafety` `:560-703` and `TestReuseConnection` `:288-306` show the monkeypatch/close-test pattern the new cases reuse (checked in Step 2) | itself | Verified |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify: create section 4e and record the close-failure containment in one sentence | The Issue's requirement "the documented step-independence property stays true" | REQ-002 | `docs/23_agent/agent_02_runtime-architecture.md` `:162`; `db_01` has no section 4e at HEAD (`### 4d. Write gate` `:70` is the last section, verified 2026-12-21; the original `:59` citation was stale) | N/A: prose claim verified by `tools/check_docs_consistency.py --domain db` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/wal_checkpoint_manager.py` | Existing resilience pattern: a passive-checkpoint fallback inside `except sqlite3.Error` (`:212`) that the new tests mirror | REQ-002 |
| `scripts/agent/session_persister.py` | Existing step-failure tolerance pattern named by the Issue (path corrected at Step 3a 2026-12-21; `session_snapshot.py` does not exist) | REQ-002 |
| `scripts/agent/resource_shutdown_coordinator.py` | Framework-boundary per-step `except Exception` — the exempt class this Plan records under UNK-01 | REQ-004 |
| `scripts/db/write_gate.py` | `close_now` already runs gate-first and stays unchanged; the audit must not disturb gate state on a close failure | REQ-001 |

## Acceptance Criteria
- `AC-001` (REQ-001, REQ-003): with an injected `sqlite3.OperationalError` on `conn.close`, the helper close completes without propagating, logs a warning, and leaves `conn is None`.
- `AC-002` (REQ-002): a snapshot-style step and a checkpoint-style step executed after the failing close both complete and record their outcomes; `tests/db/test_sqlite_helper.py` and `tests/db/test_write_gate.py` stay green.
- `AC-003` (REQ-004): this Plan's Design section lists every `except` in `scripts/db/helper.py` with its audit outcome; handlers outside `scripts/db/helper.py` are listed only as exempt entries with reasons.

## Tests
- `T-001` (REQ-001, REQ-002): targeted pytest on `tests/db/test_sqlite_helper.py`; new cases inject `sqlite3.OperationalError` into `close` (containment), assert warning logging and `conn is None`, and run snapshot-style and checkpoint-style steps after the failure.
- `T-002` (all REQs): `uv run python tools/check_docs_consistency.py --domain db` and the release gates of `rules/toolchain.md` at the implementation gate.

## Documentation Impact
`docs/41_db/db_01_architecture_and_schema-overview-and-config.md` (the `docs/00_index.md` task row for the db helper and write gate): section 4e is created by this change (the section did not exist at planning or at HEAD, corrected 2026-12-21) and gains one sentence recording that a failing close is contained and later steps still run. Driven by REQ-002.

## Assumptions
- `sqlite3.Error` is not an `OSError` subclass on the project's Python 3.13 (verified by running `issubclass`, Step 2); `conn.close()` raises `sqlite3.Error`, so the current handler cannot fire for its raise site.
- Only `scripts/db/helper.py` is inside the audit's change scope; handlers elsewhere are exempt entries (framework boundary or narrow `OperationalError` handling outside the db layer) under the recommended proposal of UNK-01.
- The Issue's Needs-confirmation item ("is the current inconsistency intentional?") is resolved by the 2026-12-21 memo1 batch instruction to proceed with the recommended proposal: not intentional as written; `close` is fixed, others are audited.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exempt vocabulary for the consistency audit is undefined: `rules/coding.md` names neither the policy nor an exemption category, and `grep -rn exempt rules/ plans/done/` returns nothing relevant. Which handlers may be exempt? | No repository definition of an exemption for exception-type consistency | Resolved this cycle with the recommended proposal, per the owner's live instruction: exempt = framework-boundary per-step isolation handlers (outside the db layer) and db-adjacent narrow `OperationalError` handlers outside `scripts/db/`; the audit itself records each entry. The implementation procedure restates this table before editing | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/helper.py` | Modify | Medium: shared by all db users, but only the close-failure path changes behavior | N/A | N/A | not applicable (rsynced) |
| `tests/db/test_sqlite_helper.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A classification: 3 target files; behavior change is confined to the close-failure path, which no current test or caller exercises (verified); no signature or schema change. Recorded in Step 3.
- Validation quality baseline (Step 5): suite baseline recorded 2026-12-21: 20210 passed, 1 skipped (filtered run per `rules/toolchain.md` section 7); the clean tree has no diff against master, so `diff-cover` measures no changed lines before implementation, and the 90 percent threshold applies to this Plan's own diff.
- Consumer scan (`tools/scan_change_consumers.py --seed close`): candidates are test files that execute `scripts/db/helper.py` through testmon; no other production module depends on `close` raising.
- Predictable fallout check: module size — `scripts/db/helper.py` is 25660 B, under the 32768 B gate, not baselined. Skill size — N/A: no covered instruction file changes. Pinned counts — N/A: no pinned count involves handler text. Tool inventory — N/A. Generated blocks — db_01 is hand-written.
- Audit table (REQ-004 outcomes, recorded at planning; confirmed line by line during implementation): `close` `except OSError` → widen to `sqlite3.Error` (this Plan); `_begin_transaction` `except Exception` → match, it deliberately rolls back on any normal exception and re-raises (documented docstring, `:499-519`); `_cleanup_read_only_residue` unlink errors → match, unlink genuinely raises `OSError`; `_wal_is_hot` `except OSError` (`:293`) → match, `os.stat` genuinely raises `OSError` and the handler reports hot and returns; `open` failure paths → match, `open` carries no `except` handler, its post-connect failures propagate as documented in section 4b's Failure handling bullet (`:64`), and its reconnect path calls the fixed `close`; `interrupt_when` callback → match, it raises only `TimeoutError`/`InterruptedError`; exempt (outside file): `scripts/agent/resource_shutdown_coordinator.py` per-step `except Exception` (framework-boundary isolation), `scripts/agent/memory/retriever.py`, `scripts/agent/services/rag_maintenance_service.py`, `scripts/agent/session_store_repo.py` narrow `sqlite3.OperationalError` handling (db-adjacent, outside the db layer, intentional narrowness).

## Implementation steps
1. **Phase 1: Fix the close handler**
   - [ ] Change `close`'s `except OSError as e` to `except sqlite3.Error as e`, keeping the `finally` reset and residue cleanup unchanged (REQ-001, REQ-003; `scripts/db/helper.py`)
2. **Phase 2: Containment and resilience tests**
   - [ ] Add cases to `tests/db/test_sqlite_helper.py`: injected `sqlite3.OperationalError` on `conn.close` is contained with a warning and `conn is None`; a snapshot-style step and a checkpoint-style step after the failing close still complete (REQ-001, REQ-002; `tests/db/test_sqlite_helper.py`)
3. **Phase 3: Audit confirmation, documentation, verification, deploy hand-off**
   - [ ] Confirm the Design audit table against the current file and record any deviation in this Plan before finishing (REQ-004; `scripts/db/helper.py`)
   - [ ] Add one sentence to `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` section 4e recording close-failure containment (REQ-002; `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`)
   - [ ] Run the targeted pytest files and `tools/check_docs_consistency.py --domain db` (REQ-001, REQ-002; `tests/db/test_sqlite_helper.py`, `tests/db/test_write_gate.py`)
   - [ ] Deploy hand-off per `skills/deploy/SKILL.md`: `scripts/` changed, so deploy after the change is committed and pushed; deploying is the user's decision (approval gate) (REQ-001; `scripts/db/helper.py`)

### Release units
N/A: no release unit — each phase passes validation alone (Phase 1 changes a path no existing test exercises).

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/helper.py` | Unit | `uv run pytest tests/db/test_sqlite_helper.py tests/db/test_write_gate.py` | Green, including the new containment and resilience cases |
| `tests/db/test_sqlite_helper.py` | Unit | `uv run pytest tests/db/test_sqlite_helper.py -q` | New close-failure cases pass |
| `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | Consistency check | `uv run python tools/check_docs_consistency.py --domain db`; `uv run python tools/check_docs_structure.py` | No issues |
| Whole change | Release gates | `uv run python tools/run_validation_gates.py` | Pass |

## Risks
- **Risk**: widening to `sqlite3.Error` silently drops coverage of a genuine `OSError` from an atypical close path → **Mitigation**: verified fact — `conn.close()` raises `sqlite3.Error` and `sqlite3.Error` is not an `OSError` subclass; the `finally` cleanup runs either way; the residue unlink keeps its `OSError` handling where OSError actually arises.
- **Risk**: the audit's exempt boundary is a judgment recorded in this Plan rather than a repository rule → **Mitigation**: UNK-01 records the recommended proposal; the implementation procedure lists each exempt entry so review can reject any single entry without reopening the whole audit.
- **Risk**: shared `scripts/db/helper.py` with dbrev001's Plan in the same batch → **Mitigation**: `tools/check_plan_target_overlaps.py --plan` ran at freeze; rows are grouped by `plan-to-implementation-procedure` frozen-row grouping.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Phase 1: fix `close`'s exception type | Completed | — | 20261222-070947 |  |
| 2 | Phase 2: containment and resilience tests | Completed | — | 20261222-070947 |  |
| 3 | Phase 3: audit confirmation, docs sentence, verification, deploy hand-off | Completed | — | 20261222-070947 | Step 3a corrections this cycle: section 4e did not exist (citation :59 stale, change creates it), TestCloseOrdering absent in tests/db/test_write_gate.py, session_snapshot.py absent (actual module session_persister.py), audit table gained omitted _wal_is_hot handler row and open row reworded. Step 3 decided mapped via its docs bullet that modifies the target file. |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | N/A: no blocker recorded during planning | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261221-201133_01_scripts_db_helper.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261221-201133_03_docs_41_db_db_01_architecture_and_schema-overview-and-config.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261221-055130_dbrev002_close-oserror-handler-type.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261221-134627
- **Evidence revision**: c6320f48aa55e82ce527e69ca1f2461ca1ac8fdf
- **Related target files**: `scripts/db/helper.py`, `tests/db/test_sqlite_helper.py`, `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Problem; `scripts/db/helper.py` `close` `:481-496` | `scripts/db/helper.py` | 1, 3 | AC-001 | `tests/db/test_sqlite_helper.py` | Explicit in issue |
| REQ-003 | Required Changes; `issubclass(sqlite3.Error, OSError)` prints `False` (Step 2) | `scripts/db/helper.py` | 1, 3 | AC-001 | `tests/db/test_sqlite_helper.py` | Explicit in issue |
| REQ-004 | Required Changes; audit of `except` sites in `scripts/db/helper.py` | `scripts/db/helper.py` | 3 | AC-003 | `tests/db/test_sqlite_helper.py` | Explicit in issue |
| REQ-001 | Testing Expectations | `tests/db/test_sqlite_helper.py` | 2, 3 | AC-001 | `tests/db/test_sqlite_helper.py` | Explicit in issue |
| REQ-002 | Problem / Testing Expectations; `scripts/agent/wal_checkpoint_manager.py:212` pattern | `tests/db/test_sqlite_helper.py` | 2, 3 | AC-002 | `tests/db/test_sqlite_helper.py` | Explicit in issue |
| REQ-002 | Documentation Expectations; `docs/23_agent/agent_02_runtime-architecture.md` `:162` (`db_01` section 4e citation corrected at Step 3a 2026-12-21; the section is created by this change) | `docs/41_db/db_01_architecture_and_schema-overview-and-config.md` | 3 | AC-002 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261221-201133 -->
