## Goal
- Make `_stage_restore` in `scripts/db/recovery_restore.py` move the quarantined `-wal` and `-shm` sidecars back to their live names whenever archiving the corrupt database or staging the backup raises, so a failed staging step never leaves the original database unit without its sidecars, and pin each failure point with a test.

## Priority
High

## Scope
- **In-Scope**: restoring the quarantine inside `_stage_restore` on a step 3 or step 4 failure; naming the quarantine directory in the raised error when that restoration itself fails; failure-injection tests for each staging step and for the restoration failure; one caller-level test.
- **Out-of-Scope**: the integrity and logical verification, the verified-backup rule, `DbCondition` handling, post-activation rollback, the `active_db_state` value of the generic `OSError` result, EventBus and Audit Writer recovery, any live-database fault injection, and any `docs/*.md` change.
- **Dependencies**: N/A: none. No open issue or plan targets `scripts/db/recovery*.py`; the sibling deployment issues touch other files.

## Background
- `_stage_restore` runs three steps in order: quarantine the live sidecars (`_quarantine_sidecar_files`), archive the current database with `shutil.copy2`, then copy the backup and move its sidecars into place (`scripts/db/recovery_restore.py:168-206`). Only the quarantine helper restores its own records when it fails mid-way (`:47-88`).
- The caller `_restore_from_backup` binds `quarantine_records` to `[]` before its `try` and assigns it from `_stage_restore`'s return value; when `_stage_restore` raises, the assignment never runs, and the `except OSError` handler calls `_restore_quarantine_sidecars([], quarantine_dir)`, which returns without moving anything (`scripts/db/recovery.py:382-390`, `:451-471`, `scripts/db/recovery_restore.py:105-106`).
- Reproduced again in this cycle at HEAD `f37b2e375` in a scratch directory: with `shutil.copy2` made to fail for the archive copy only, `_stage_restore` raised `OSError`, the live `rag.sqlite-wal` and `rag.sqlite-shm` were gone, and both sat in the quarantine directory.
- Existing tests cover the mid-quarantine failure (`test_quarantine_sidecar_files_self_rolls_back_mid_failure`, `tests/db/test_db_recovery.py:835`), pre-activation integrity and logical failures (`:1373`, `:1411`), and post-activation rollback (`:1046`, `:1080`, `:1197`, `:1253`); no test injects a failure between a successful quarantine and the end of `_stage_restore`.

## Problem
- A recoverable filesystem error during staging turns a safe outcome into a database whose WAL and SHM files are not at their live names, and the files that would reassemble the unit are in a directory the failure report does not name.

## Reason for Change
- The restore path is the last resort for a corrupt database and is documented as leaving the original intact when a restore fails (ADR-008 Recovery Policy Matrix). A failure inside that path must not make the original less recoverable than before the attempt.

## Implementation Intent
- Make the staging step restore its own quarantine on failure, in the same way its quarantine helper already does, so the caller's handler and every other caller path stay unchanged. When the restoration itself fails, raise an `OSError` that names the quarantine directory, so the existing `_failure("error", str(e))` result tells the operator where the files are.

## Requirements
- `REQ-001`: When step 3 (archive the corrupt database) or step 4 (copy the backup, stage its sidecars) of `_stage_restore` raises `OSError`, the quarantined sidecars are moved back to their live names with their original content before the exception leaves the function, and the quarantine directory is removed when it is empty.
- `REQ-002`: When that restoration itself raises `OSError`, the error is logged and the raised `OSError` names the quarantine directory and the cause, the quarantined files are kept, and the original exception is chained.
- `REQ-003`: No other behavior changes: the return value on success, the records the caller receives, `recovery.py`, the verification steps, `non_serviceable` reporting, and every existing test assertion stay as they are.
- `REQ-004`: Failure-injection tests (scratch directories only) pin the three injected steps, the restoration failure, and the caller-level result.

## Implementation Target Files
**Freeze status**: Frozen

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/recovery_restore.py` | Wrap steps 3 and 4 of `_stage_restore` so a failure restores the quarantine records and re-raises; name the quarantine directory in the raised error when the restoration fails | Steps 3 and 4 have no restoration; the caller's records stay `[]` when `_stage_restore` raises (checked in Step 2 and Step 3) | REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-3 | `_stage_restore` at `:168-206`; `_restore_quarantine_sidecars` at `:91-117` returns on empty records; reproduction in this cycle (checked in Step 2) | `tests/db/test_db_recovery.py` | Verified |
| `tests/db/test_db_recovery.py` | Add failure-injection tests for archive copy, backup copy, backup sidecar staging, a failing restoration, and one caller-level case | No test covers a failure after a successful quarantine; the existing quarantine and activation tests are the pattern (`:835`, `:1373`) (checked in Step 3) | REQ-004; AC-4 | `tests/db/test_db_recovery.py:741-900` (quarantine tests using `patch("db.recovery_restore.shutil.copy2")`) (checked in Step 3) | `tests/db/test_db_recovery.py` | Verified |

Rules: one row per file; paths in backticks; row order is implementation order.

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/recovery.py` | Caller `_restore_from_backup` (`:354-471`): binds `quarantine_records` before the `try`, handles `OSError` at `:451-471`, and builds `_failure` results; MUST NOT change | REQ-003 |
| `scripts/db/models.py` | `RecoveryResult` and the `active_db_state` vocabulary (`:196-210`) | REQ-003 |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | Documents the operator-side manual restore (Step 4b), not the automated staging; no statement to correct | REQ-003 |

## Acceptance Criteria
- AC-1 (REQ-001): for each of the three injected failures after a successful quarantine, `_stage_restore` raises `OSError`, the live `-wal` and `-shm` exist with their original content, and the emptied quarantine directory is gone.
- AC-2 (REQ-002): when the restoration is also made to fail, the raised `OSError` message names the quarantine directory, the quarantined files remain, and `__cause__` is the original failure.
- AC-3 (REQ-003): the caller-level result for an injected staging failure stays `success=False`, `action="error"`, with the live sidecars back in place; `uv run pytest tests/db/test_db_recovery.py -q` passes with no existing assertion changed.
- AC-4 (REQ-004): the new tests fail before the change and pass after it, shown by removing the new handling (mutation check).

## Tests
- REQ-001: three injection tests in `tests/db/test_db_recovery.py` (archive copy, backup copy, backup sidecar staging).
- REQ-002: one test where the move back also fails.
- REQ-003: one caller-level test through `_restore_from_backup`, following `test_preactivation_integrity_failure_restores_whole_unit` (`:1373`).
- REQ-004: mutation check recorded in the report.

## Documentation Impact
N/A: no `docs/*.md` change. No document describes the automated staging failure handling (`docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` covers the manual procedure), and the error text carries the new information.

## Assumptions
- A fix inside `_stage_restore` covers every caller, and no other module calls it (callers found by `rg`: `scripts/db/recovery.py` only; `scripts/db/artifact_retention.py:279` mentions it in a comment).
- The partial corrupt archive left by a failed step 3 stays in place as forensic evidence; the Issue's open question about removing it is answered by keeping it (the staging comment gives the caller ownership only of the temp restore file).
- The generic `OSError` branch keeps returning `active_db_state=None` (`scripts/db/recovery.py:471` and `_failure`'s default). The Issue's acceptance criterion asks for `preserved_original` there; that value is returned by the verification branches, not by this branch, and changing it is a result-contract change outside this Plan (UNK-01).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the generic `OSError` branch of `_restore_from_backup` should report `active_db_state="preserved_original"` once the unit is reassembled | No recorded decision; callers and tests that read the value for this branch were not enumerated | Decide separately with the maintainer; if yes, a follow-up Plan adds `scripts/db/recovery.py` as a target and a test | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/recovery_restore.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_recovery.py` | Modify | Low | 13 | High (100% single author) | not applicable (rsynced) |

## Design
- Evidence (checked in Step 2 and Step 3): the defect reproduces; the caller's handler cannot restore because its records list is empty; the single caller of `_stage_restore` is `_restore_from_backup`.
- Shape of the change: keep step 2 as is (it already self-restores). Put steps 3 and 4 in a `try`; on `OSError` call `_restore_quarantine_sidecars(quarantine_records, quarantine_dir)` inside its own `try`; if that raises, log it and raise `OSError(f"{exc}; original sidecars retained in {quarantine_dir}: {restore_exc}") from exc`; otherwise re-raise the original. The success return value is unchanged.
- Consumer scan and fallout: a private function with one caller; no signature, schema, or tool change; no inventory, count, or generated block is affected (not affected: `registry/manifests/*.yaml`, docs reference tables).
- Quality baseline (Step 5): `radon cc` for `scripts/db/recovery_restore.py`: every function A (highest `_quarantine_sidecar_files` 5, `_restore_quarantine_sidecars` 5, `_stage_restore` 3); `vulture --min-confidence 80`: none; `bandit` on the file: 0 findings. The diff-cover baseline is N/A before the change (no diff against master); the change MUST reach the threshold in `rules/toolchain.md` section 7 on its changed lines.

## Implementation steps
1. **Phase 1: Restore the quarantine on a staging failure**
   - [ ] Add the guarded restoration around steps 3 and 4 of `_stage_restore` (REQ-001, REQ-002, REQ-003; `scripts/db/recovery_restore.py`)
2. **Phase 2: Pin each failure point**
   - [ ] Add the three injection tests, the failing-restoration test, and the caller-level test (REQ-001 to REQ-004; `tests/db/test_db_recovery.py`)
3. **Phase 3: Deployment & Verification**
   - [ ] Run the targeted tests, the mutation check, and `uv run python tools/run_validation_gates.py --full`; commit and push first, then hand off to `skills/deploy/SKILL.md` only if the user decides to deploy (REQ-001 to REQ-004; `scripts/db/recovery_restore.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/recovery_restore.py` | Unit (failure injection) | `uv run pytest tests/db/test_db_recovery.py -q` | all pass; new tests included |
| `scripts/db/recovery_restore.py` | Mutation | remove the new handling, run the new tests | they fail; restore the handling |
| `scripts/db/recovery_restore.py` | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts/db/recovery_restore.py -c pyproject.toml` | clean |
| `scripts/db/recovery_restore.py` | Size and docstring gates | `uv run python tools/check_module_size.py` | no regression |
| all targets | Full | `uv run python tools/run_validation_gates.py --full` | pass |

## Risks
- **Risk**: the restoration masks the original exception or hides the quarantine location → **Mitigation**: the original is chained with `from exc` and the quarantine directory is named in the message (REQ-002).
- **Risk**: the new handling changes a caller path that relies on the records being returned → **Mitigation**: the success return and the verification branches are untouched, and the caller-level test plus the existing assertions guard them (REQ-003).
- **Risk**: the restoration fails after moving one of two files → **Mitigation**: the quarantine directory is kept and named, and the quarantine helper's existing logging pattern is reused.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Restore the quarantine on a staging failure in `scripts/db/recovery_restore.py` | Completed | — | 20261210-105255 |  |
| 2 | Add the failure-injection tests in `tests/db/test_db_recovery.py` | Completed | — | 20261210-105255 |  |
| 3 | Deployment and verification (tests, mutation check, gates, commit, push, deploy hand-off) | Completed | — | — | deployed 20261220 at revision f7ba8a227 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261210-103701_01_scripts_db_recovery_restore.py.md | 1,3 | Procedure | Completed | — | — |
| implementations/20261210-103701_02_tests_db_test_db_recovery.py.md | 2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261210-095413_recov001_restore-sidecar-stranding.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261210-100457
- **Evidence revision**: f37b2e375a2fc5c56e93a71179a28e43055ec9c5
- **Related target files**: `scripts/db/recovery_restore.py`, `tests/db/test_db_recovery.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; reproduction at `recovery_restore.py:185-205` | `scripts/db/recovery_restore.py` | 1 | AC-1 | injection tests | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes (failure-injection tests) | `tests/db/test_db_recovery.py` | 2 | AC-1 | injection tests | Explicit in issue |
| REQ-002 | Issue Required Changes (report a restoration failure) | `scripts/db/recovery_restore.py` | 1 | AC-2 | failing-restoration test | Explicit in issue |
| REQ-002 | Issue Required Changes | `tests/db/test_db_recovery.py` | 2 | AC-2 | failing-restoration test | Explicit in issue |
| REQ-003 | Issue Constraints; `recovery.py:451-471` | `scripts/db/recovery_restore.py` | 1 | AC-3 | existing tests, caller-level test | Derived from confirmed evidence |
| REQ-004 | Issue Acceptance Criteria and Testing Expectations | `tests/db/test_db_recovery.py` | 2, 3 | AC-3, AC-4 | mutation check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261210-103701 -->
