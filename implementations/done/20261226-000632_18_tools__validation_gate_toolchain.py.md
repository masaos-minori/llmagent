## Goal
- Append `tests/mcp_servers/github` and `tests/mcp_servers/cicd` to the mypy gate definition paths in `tools/_validation_gate_toolchain.py`, the fourth gate place (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: the earlier backlog slices and the `tmmcp001` Plan freeze before this Plan in the batch and their gate edits land first; the sibling `tests/mcp_servers` slice re-measures its own count when it runs.

## Design decisions
- Extend the mypy gate definition's path tuple with one entry; the gate name and command shape stay.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
- Append `tests/mcp_servers/github` and `tests/mcp_servers/cicd` to the path list of the `mypy` gate definition.
### Method
- Single-entry edit; sibling documents cover `pyproject.toml`, `.github/workflows/ci.yml`, and `tox.ini`.
### Details
- The `mypy` gate definition holds the explicit-path command at cycle time (measured 2026-12-25).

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
- The gate definition names `tests/mcp_servers/github` and `tests/mcp_servers/cicd` and all gate runs pass.

## Out of Scope
- Gate logic changes; other gate definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-094943 | 20261226-094943 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-094943 | 20261226-094943 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.44s (0:06:16) (no new tests in this batch); tests/mcp_servers github and cicd pytest 1085 passed, equal to the HEAD worktree baseline 1085 passed (type-only edits); the two sub-directories mypy 146 -> 0 errors across the 14 test files; primary mypy Success (1060 files, the two sub-directories now in the gate scope); drift, skill-size, taxonomy and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-094943 | 20261226-094943 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.44s (0:06:16) (no new tests in this batch); tests/mcp_servers github and cicd pytest 1085 passed, equal to the HEAD worktree baseline 1085 passed (type-only edits); the two sub-directories mypy 146 -> 0 errors across the 14 test files; primary mypy Success (1060 files, the two sub-directories now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; gate-extension proof: an injected int return mismatch in tests/mcp_servers/cicd/test_cicd_models.py is reported by the CI mypy command (Found 1 error, 1060 source files); removed, Success |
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
- **Related target files**: `tools/_validation_gate_toolchain.py`
