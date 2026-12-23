## Goal
- The retention guard and the delete-by-age and delete-beyond-limit rules exist once, in a new leaf module `scripts/db/retention.py`, used by both retention modules.

## Priority
Low

## Scope
- **In-Scope**: Creating `db/retention.py` with `retention_guard`, `delete_by_age` and `delete_beyond_limit`; using them in `db/maintenance.py` and `db/artifact_retention.py`; a characterization test of the corrupt-archive sweep.
- **Out-of-Scope**: Retention limits, the artifact sweeps' file selection, session retention SQL, `episodic_retention.py`, and the other private cross-imports (dbref004).
- **Dependencies**: Runs after the dbref001 and dbref002 Plans; dbref004 follows this one.
  - **Depends on**: plans/20261223-022432_dbref001_purge-archives-dead-except.md | phase all | both edit `scripts/db/maintenance.py`
  - **Depends on**: plans/20261223-022517_dbref002_split-capacity-from-maintenance.md | phase all | both edit `scripts/db/maintenance.py` and `tests/db/test_db_maintenance.py`

## Background
Corrupt-archive retention (`maintenance.py`) and artifact retention (`artifact_retention.py`) implement the same guard, mtime ordering and deletion loop. They differ only in `min_keep`, the delete callable and where logging happens.

## Problem
`_delete_corrupt_archives_by_age` / `_beyond_limit` and `_delete_candidates_by_age` / `_beyond_limit` are two copies of one algorithm.

## Reason for Change
A fix to retention ordering or guarding has to be made twice.

## Implementation Intent
Move the guard and the general helpers to a leaf module under public names; the corrupt-archive sweep calls them with `min_keep=0` and `Path.unlink` and keeps its two log lines at the call site.

## Requirements
- `REQ-001`: Before the replacement, a characterization test pins the corrupt-archive sweep: age then count, per database, surviving files, counts and both log lines.
- `REQ-002`: `db/retention.py` is the only definition of the retention guard, the age rule and the count rule, and imports no other `db` module.
- `REQ-003`: Disabled (`0`) behavior, negative-value `ValueError` with the same key name, deletion results, result counts and log lines are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tests/db/test_db_maintenance.py` | Modify: add a characterization test for `purge_corrupt_archives` with both rules active across the rag and session databases. | No existing case combines both rules or asserts the log lines. | REQ-001 / AC-1 | `class TestPurgeCorruptArchives` covers each rule separately and asserts no log record (checked in Step 3) | itself | Verified |
| `scripts/db/retention.py` | Create: new leaf module with `retention_guard`, `delete_by_age` and `delete_beyond_limit`, bodies taken from the `artifact_retention` helpers and `maintenance._retention_guard`. | One owner for the shared rules. | REQ-002, REQ-003 / AC-2, AC-3 | `_retention_guard` in `scripts/db/maintenance.py`; `_delete_candidates_by_age`, `_delete_candidates_beyond_limit` in `scripts/db/artifact_retention.py` use only `time`, `Path`, `Sequence`, `Callable` (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/maintenance.py` | Modify: remove `_retention_guard` and the two corrupt-archive helpers, import from `db.retention`, and call the general helpers with `min_keep=0` and `Path.unlink` in `purge_corrupt_archives`, logging there. | Removes the copy and the guard definition. | REQ-002, REQ-003 / AC-2, AC-3 | `_retention_guard` is also used by `_non_negative_int`, `_delete_sessions_by_age` and `_delete_sessions_beyond_limit`; the helpers have one caller, `purge_corrupt_archives` (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/artifact_retention.py` | Modify: remove the two general helpers and the `_retention_guard` import, and call `db.retention`. | Uses the shared rules. | REQ-002, REQ-003 / AC-2, AC-3 | Imports `_retention_guard` from `db.maintenance`; helpers called by `_sweep_rotation_archives`, `_sweep_drill_artifacts`, `_sweep_quarantine_dirs` (checked in Step 3) | `tests/db/test_db_maintenance.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/episodic_retention.py` | Confirmed to hold no third copy of the file rules. | REQ-002 |
| `deploy/deploy.sh` | Syncs `scripts/` as a tree, so the new module needs no edit. | REQ-002 |

## Acceptance Criteria
- `AC-1` (REQ-001): The new characterization test passes before and after the replacement.
- `AC-2` (REQ-002): `rg -n '_retention_guard|_delete_corrupt_archives|_delete_candidates' scripts` returns nothing, and `rg -n '^(from|import) db' scripts/db/retention.py` returns nothing.
- `AC-3` (REQ-003): `uv run pytest tests/db` passes with no existing assertion changed.

## Tests
- `REQ-001`: one new case in `TestPurgeCorruptArchives` using `caplog` for both `Retention: removed` lines.
- `REQ-002`, `REQ-003`: existing corrupt-archive, guard and artifact-sweep cases.

## Documentation Impact
N/A: no documentation change is expected

## Assumptions
- `Path.unlink` is passed as the delete callable for corrupt archives; the artifact sweeps keep `_unlink_candidate` and `_rmtree_candidate`.
- The general age rule sorts by mtime before filtering; with `min_keep=0` it deletes the same set as the corrupt-archive loop.
- A disabled rule now evaluates the glob before the guard returns; globbing has no side effect.
- Overlap judgment: the dbref001 and dbref002 Plans also target `scripts/db/maintenance.py`; sequencing dependency (recorded as `Depends on`), the designs do not contradict.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| N/A | No open unknown | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tests/db/test_db_maintenance.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/retention.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `scripts/db/maintenance.py` | Modify | Medium | 4 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/artifact_retention.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (new module). Consumers of the changed names (`rg`, checked in Step 3): `maintenance.py` and `artifact_retention.py` only, both target rows; no test imports them.

- Architecture: `db.retention` is stdlib-only, so `maintenance -> retention` and `artifact_retention -> maintenance, retention` add no cycle.
- Signatures: `retention_guard(value: int, key: str) -> bool`; `delete_by_age(candidates, max_age_days, key, min_keep, delete) -> int`; `delete_beyond_limit(candidates, max_files, key, delete) -> int`.
- Key names passed by the corrupt sweep stay `sqlite_corrupt_archive_max_age_days` and `sqlite_corrupt_archive_max_files`.
- Call order per database stays age then count, each with a fresh glob. The two log calls move next to the calls, on the `db.maintenance` logger as before, emitted only when the count is positive.
- Fallout: both modules shrink; no generated block, tool inventory or schema change. History: see `Affected areas`.

## Implementation steps
1. **Phase 1: Pin the current behavior**
   - [ ] Add the characterization test to `tests/db/test_db_maintenance.py` and run it on the unchanged code (REQ-001).
2. **Phase 2: Move the shared rules**
   - [ ] Create `scripts/db/retention.py` (REQ-002, REQ-003).
   - [ ] Replace the corrupt-archive copies and the guard in `scripts/db/maintenance.py` (REQ-002, REQ-003).
   - [ ] Replace the helpers in `scripts/db/artifact_retention.py` (REQ-002, REQ-003).
3. **Phase 3: Verification**
   - [ ] Run the Validation plan for `scripts/db/retention.py` (REQ-002, REQ-003).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/db/retention.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/db/` | Static | AC-2 `rg` | No match | Matches (the copies to remove) |
| `tests/db` | Unit | `uv run pytest tests/db -q` | Pass | 769 passed (`tests/db` with the two capacity test modules) |
| `scripts/`, `tests/` | Lint and types | `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` | No findings | Pass (ruff clean; mypy no issues) |
| `scripts/` | Layers | `PYTHONPATH=scripts uv run lint-imports` | 0 broken | 10 kept, 0 broken |
| `scripts/` | Coverage | `rules/toolchain.md` section 7 | Changed lines at or above 90% | No changed `scripts/` lines against master |
| `docs/`, `tools/` gates | Checkers | `uv run python tools/run_validation_gates.py` | Pass | Pass |

## Risks
- **Risk**: A retention rule deletes a different set of files after the move. → **Mitigation**: Characterization test first; existing artifact-sweep tests unchanged.
- **Risk**: A negative value raises with another key name. → **Mitigation**: Existing `match=` assertions on both corrupt keys.
- **Risk**: A new import cycle. → **Mitigation**: `db.retention` imports no `db` module (AC-2) and `lint-imports` runs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add characterization test | Completed | — | 20261223-164917 |  |
| 2 | Create db/retention.py and use it | Completed | — | 20261223-164917 |  |
| 3 | Run the checks | Completed | — | 20261223-164917 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-163206_01_tests_db_test_db_maintenance.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261223-163206_02_scripts_db_retention.py.md | 2,3 | Procedure | Completed | — | — |
| implementations/20261223-163206_03_scripts_db_maintenance.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261223-163206_04_scripts_db_artifact_retention.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-004402_dbref003_retention-delete-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-022556
- **Evidence revision**: eb8bf21afd2ce38659a3bef2ac08dc2ad76300f9
- **Related target files**: `tests/db/test_db_maintenance.py`, `scripts/db/retention.py`, `scripts/db/maintenance.py`, `scripts/db/artifact_retention.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue AI Implementation Instruction | `tests/db/test_db_maintenance.py` | 1 | AC-1 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/db/retention.py` | 2, 3 | AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints, Acceptance Criteria | `scripts/db/retention.py` | 2, 3 | AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/db/maintenance.py` | 2 | AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints, Acceptance Criteria | `scripts/db/maintenance.py` | 2 | AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-002 | Issue Required Changes | `scripts/db/artifact_retention.py` | 2 | AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-003 | Issue Constraints, Acceptance Criteria | `scripts/db/artifact_retention.py` | 2 | AC-2, AC-3 | `tests/db/test_db_maintenance.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-163206 -->
