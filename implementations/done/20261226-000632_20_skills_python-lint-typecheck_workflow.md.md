## Goal
- Update the quoted mypy scope mentions and command lines in `skills/python-lint-typecheck/workflow.md` so they include `tests/mcp_servers/github` and `tests/mcp_servers/cicd` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: the earlier backlog slices and the `tmmcp001` Plan freeze before this Plan in the batch and their gate edits land first; the sibling `tests/mcp_servers` slice re-measures its own count when it runs.

## Design decisions
- Edit the four quoted scope/command spots together; no new sections and no headroom-adding prose.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`skills/python-lint-typecheck/workflow.md`
### Procedure
- Append `tests/mcp_servers/github` and `tests/mcp_servers/cicd` to each quoted mypy command line and scope mention so all four match the gate places.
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
- Every quoted scope in the file names `tests/mcp_servers/github` and `tests/mcp_servers/cicd` and headroom is positive.

## Out of Scope
- Workflow prose beyond the quoted scopes; other skills' files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-094943 | 20261226-094943 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-094943 | 20261226-094943 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.44s (0:06:16) (no new tests in this batch); tests/mcp_servers github and cicd pytest 1085 passed, equal to the HEAD worktree baseline 1085 passed (type-only edits); the two sub-directories mypy 146 -> 0 errors across the 14 test files; primary mypy Success (1060 files, the two sub-directories now in the gate scope); drift, skill-size, taxonomy and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-094943 | 20261226-094943 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.44s (0:06:16) (no new tests in this batch); tests/mcp_servers github and cicd pytest 1085 passed, equal to the HEAD worktree baseline 1085 passed (type-only edits); the two sub-directories mypy 146 -> 0 errors across the 14 test files; primary mypy Success (1060 files, the two sub-directories now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; scope-quote edits at two quoted scope lists and two quoted commands; check_skill_size headroom 1549 B; docs-consistency gate Pass |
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
- **Source issue**: issues/20261225-203646_tmmcp002_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-215657_tmmcp002_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-000632
- **Related target files**: `skills/python-lint-typecheck/workflow.md`
