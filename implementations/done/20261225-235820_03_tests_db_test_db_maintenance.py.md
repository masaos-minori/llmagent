## Goal
- Make `tests/db/test_db_maintenance.py` mypy-clean with type-only edits so tests/db can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site. Delete the 8 `type: ignore` suppressions mypy reports as unused before the `arg-type` fixes of the same file, so newly exposed errors surface in the same re-measurement pass (Plan order note).

## Implementation
### Target file
`tests/db/test_db_maintenance.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/db/test_db_maintenance.py`, delete the 8 suppressions mypy reports as unused first, then fix each remaining error, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- - `tests/db` reported 104 errors across the eight Plan test files at cycle time (the densest backlog slice, about 13 errors per file; mypy run 2026-12-25).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/db/test_db_maintenance.py`: no error.
- `uv run pytest tests/db/test_db_maintenance.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no unused or malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-080410 | 20261226-080410 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-080410 | 20261226-080410 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-080410 | 20261226-080410 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 345.54s (0:05:45) (no new tests in this batch); tests/db pytest 772 passed, equal to the HEAD worktree baseline 772 (type-only edits); tests/db mypy 104 -> 0 errors across the 8 files; primary mypy Success (897 files, tests/db now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; mutation proof: removing the cast(SQLiteHelper, ...) in _make_session_db raises a return-type error; reverted, mypy-clean |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | no documentation row matched this procedure's scope |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` (source Plan)
- **Source issue**: issues/20261225-203646_tmdb001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-212710_tmdb001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-235820
- **Related target files**: `tests/db/test_db_maintenance.py`
