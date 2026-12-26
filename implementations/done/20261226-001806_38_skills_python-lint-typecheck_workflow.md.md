## Goal
- Update the quoted mypy scope mentions and command lines in `skills/python-lint-typecheck/workflow.md` so they include `tests/shared` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: all earlier backlog slices freeze before this Plan in the batch and their gate edits land first; the remaining `tests/agent` slices re-measure their own counts when they run.

## Design decisions
- Edit the four quoted scope/command spots together; no new sections and no headroom-adding prose.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`skills/python-lint-typecheck/workflow.md`
### Procedure
- Append `tests/shared` to each quoted mypy command line and scope mention so all four match the gate places.
### Method
- Same-line token additions only; keep existing line structure.
### Details
- Four quoted spots (lines 38, 43, 55, 173 at cycle time, citation verified 2026-12-25); the file's ceiling headroom is tight, so re-measure after the edit.

## Compatibility considerations
The workflow file is size-gated; adding directory names to existing lines is allowed only while headroom stays positive.

## Security considerations
N/A: gate-scope configuration change; no credential handling or production behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_skill_size.py --headroom skills/python-lint-typecheck/workflow.md` passes with positive headroom.
- The docs-consistency gate passes in `uv run python tools/run_validation_gates.py`.

## Completion criteria
- Every quoted scope in the file names `tests/shared` and headroom is positive.

## Out of Scope
- Workflow prose beyond the quoted scopes; other skills' files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-125331 | 20261226-125331 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-125331 | 20261226-125331 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1152.12s (0:19:12) (no new tests in this batch); tests/shared pytest 2084 passed, equal to the HEAD baseline 2084 passed (type-only edits); tests/shared mypy 175 -> 0 errors across the 32 error-reporting test files; primary mypy Success (1272 files, tests/shared now a single gate entry); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-125331 | 20261226-125331 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1152.12s (0:19:12) (no new tests in this batch); tests/shared pytest 2084 passed, equal to the HEAD baseline 2084 passed (type-only edits); tests/shared mypy 175 -> 0 errors across the 32 error-reporting test files; primary mypy Success (1272 files, tests/shared now a single gate entry); drift, skill-size, suppression and docs gates Pass; scope-quote edits at two quoted scope lists and two quoted commands; check_skill_size headroom 2167 B; docs-consistency gate Pass |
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
- **Requirement ID**: `REQ-003` (source Plan)
- **Source issue**: issues/20261225-203646_tmshared001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-222459_tmshared001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001806
- **Related target files**: `skills/python-lint-typecheck/workflow.md`
