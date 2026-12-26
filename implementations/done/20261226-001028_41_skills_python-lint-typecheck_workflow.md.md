## Goal
- Update the quoted mypy scope mentions and command lines in `skills/python-lint-typecheck/workflow.md` so they name `tests/mcp_servers` instead of the six sub-directories (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: all earlier backlog slices freeze before this Plan in the batch; this Plan is the last `tests/mcp_servers` slice and collapses the sub-directory gate entries its siblings added.

## Design decisions
- Edit the four quoted scope/command spots together (lines 38, 43, 55, 173 at cycle time); no new sections and no headroom-adding prose.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`skills/python-lint-typecheck/workflow.md`
### Procedure
- Replace the six `tests/mcp_servers/` sub-directory mentions in each quoted mypy command line and scope mention with `tests/mcp_servers` so all four match the gate places.
### Method
- Same-line token additions only; keep existing line structure.
### Details
- Four quoted spots (lines 38, 43, 55, 173 at cycle time, citation verified 2026-12-25); the file's ceiling headroom is tight, and the collapse shortens the quoted lines.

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
- Every quoted scope in the file names `tests/mcp_servers` and headroom is positive.

## Out of Scope
- Workflow prose beyond the quoted scopes; other skills' files.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-110928 | 20261226-110928 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-110928 | 20261226-110928 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1198.53s (0:19:58) (no new tests in this batch); tests/mcp_servers pytest 5126 collected with 5120 passed and 6 skipped, equal to the HEAD baseline 5120 passed 6 skipped (type-only edits plus the package marker); tests/mcp_servers mypy 205 -> 0 errors across the 33 error-reporting test files; primary mypy Success (1144 files, tests/mcp_servers now a single gate entry); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-110928 | 20261226-110928 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1198.53s (0:19:58) (no new tests in this batch); tests/mcp_servers pytest 5126 collected with 5120 passed and 6 skipped, equal to the HEAD baseline 5120 passed 6 skipped (type-only edits plus the package marker); tests/mcp_servers mypy 205 -> 0 errors across the 33 error-reporting test files; primary mypy Success (1144 files, tests/mcp_servers now a single gate entry); drift, skill-size, suppression and docs gates Pass; scope-quote edits at two quoted scope lists and two quoted commands; check_skill_size headroom 2121 B; docs-consistency gate Pass |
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
- **Source issue**: issues/20261225-203646_tmmcp003_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-220946_tmmcp003_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-001028
- **Related target files**: `skills/python-lint-typecheck/workflow.md`
