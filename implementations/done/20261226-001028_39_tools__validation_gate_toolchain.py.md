## Goal
- Replace the six `tests/mcp_servers/<sub>` paths of the mypy gate definition in `tools/_validation_gate_toolchain.py` with the parent `tests/mcp_servers` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: all earlier backlog slices freeze before this Plan in the batch; this Plan is the last `tests/mcp_servers` slice and collapses the sub-directory gate entries its siblings added.

## Design decisions
- Collapse-only edit: six path entries become the parent entry; the gate name and command shape stay.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
- Replace the six `tests/mcp_servers/` sub-directory paths of the `mypy` gate definition with `tests/mcp_servers`.
### Method
- Single-entry edit; sibling documents cover `pyproject.toml`, `.github/workflows/ci.yml`, and `tox.ini`.
### Details
- The `mypy` gate definition carries the six sub-directory paths after the sibling Plans' edits (state assumed at cycle time, re-checked before the collapse).

## Compatibility considerations
The `gates-hook-parity` drift check compares this definition with the CI and tox commands and the `pyproject.toml` files list.

## Security considerations
N/A: gate-scope configuration change; no credential handling or production behavior change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py drift` and `uv run python tools/run_validation_gates.py` pass.
- `uv run pytest tests/tools/test_run_validation_gates.py -q` stays green.

## Completion criteria
- The gate definition names `tests/mcp_servers` with no sub-directory paths left and all gate runs pass.

## Out of Scope
- Gate logic changes; other gate definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-110928 | 20261226-110928 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-110928 | 20261226-110928 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1198.53s (0:19:58) (no new tests in this batch); tests/mcp_servers pytest 5126 collected with 5120 passed and 6 skipped, equal to the HEAD baseline 5120 passed 6 skipped (type-only edits plus the package marker); tests/mcp_servers mypy 205 -> 0 errors across the 33 error-reporting test files; primary mypy Success (1144 files, tests/mcp_servers now a single gate entry); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-110928 | 20261226-110928 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1198.53s (0:19:58) (no new tests in this batch); tests/mcp_servers pytest 5126 collected with 5120 passed and 6 skipped, equal to the HEAD baseline 5120 passed 6 skipped (type-only edits plus the package marker); tests/mcp_servers mypy 205 -> 0 errors across the 33 error-reporting test files; primary mypy Success (1144 files, tests/mcp_servers now a single gate entry); drift, skill-size, suppression and docs gates Pass; gate-entry proof: the six tests/mcp_servers sub-directory entries are replaced by the single tests/mcp_servers entry, and an injected int return mismatch in tests/mcp_servers/git/test_git_models.py is reported by the CI mypy command (Found 1 error, 1144 source files); removed, Success |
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
- **Related target files**: `tools/_validation_gate_toolchain.py`
