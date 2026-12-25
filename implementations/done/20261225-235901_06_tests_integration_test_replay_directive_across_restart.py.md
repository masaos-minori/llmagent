## Goal
- Make `tests/integration/test_replay_directive_across_restart.py` mypy-clean with type-only edits so `tests/integration` can move from the measured backlog into the mypy gate.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria (`REQ-001`, `REQ-002`, `REQ-005`) define done; this document only operationalizes the Plan's Phase 1 item for this file.
- Type-only constraint: no behavior change; fixes use annotations, narrowing, or `cast`.

## Design decisions
- Fix each error at its use site; delete the file's malformed `type: ignore` comments after fixing the underlying type, keeping a justified `# type: ignore[code]  # — reason` only where the type itself cannot be fixed (`rules/coding.md` Suppression governance).

## Implementation
### Target file
`tests/integration/test_replay_directive_across_restart.py`
### Procedure
- Run `uv run mypy --no-namespace-packages tests/integration/test_replay_directive_across_restart.py`, fix each reported error in place, delete the malformed `type: ignore` comments, and re-run the file until mypy reports no error.
### Method
- Type-only edits: annotations, narrowing, casts; no assertion or runtime-behavior change.
### Details
- `tests/integration` reported 27 errors across the five Plan test files at cycle time, including 6 `Invalid "type: ignore" comment` syntax errors (mypy run, 2026-12-25).

## Alternatives considered
N/A: the type-only fix shape is fixed by the source Plan's frozen Requirement text.

## Compatibility considerations
N/A: test-only type edits; pytest behavior unchanged.

## Security considerations
N/A: test-only change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy --no-namespace-packages tests/integration/test_replay_directive_across_restart.py`: no error.
- `uv run pytest tests/integration/test_replay_directive_across_restart.py -q`: same pass count as before the change.

## Completion criteria
- The file is mypy-clean with no malformed suppression comments and its pytest results are unchanged.

## Out of Scope
- The gate-place and scope-quoting edits (the Plan's gate-extension rows); changes to other test directories; production typing changes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-082231 | 20261226-082231 |  |
| 2 | Verify pinned test behavior unchanged (Validation plan) | Completed | 20261226-082231 | 20261226-082231 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-082231 | 20261226-082231 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.77s (0:06:16) (no new tests in this batch); tests/integration pytest 200 passed 6 skipped, equal to the HEAD worktree baseline 200 passed 6 skipped (type-only edits); tests/integration mypy 48 -> 0 errors across the 12 files; primary mypy Success (923 files, tests/integration now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; mutation proof: reverting _context return annotation to _PrepContext raises 3 arg-type errors at prepare_tool_calls; reverted, mypy-clean |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-005` / `AC-1`, `AC-3`
- **Source issue**: issues/20261225-203646_tmintg001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-213216_tmintg001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-235901
- **Related target files**: `tests/integration/test_replay_directive_across_restart.py`
