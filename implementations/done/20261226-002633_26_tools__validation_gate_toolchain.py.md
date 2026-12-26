## Goal
- Append the 22 named `tests/agent` top-level files to the mypy gate definition paths in `tools/_validation_gate_toolchain.py`, the fourth gate place (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
Sequencing: all earlier backlog slices and the `tmagent001` Plan freeze before this Plan in the batch and their gate edits land first; the sibling tmagent groups re-measure their own counts when they run, and the `tmagent005` Plan later collapses the individual file entries into the parent directory.

## Design decisions
- Extend the mypy gate definition's path tuple with 22 entries; the gate name and command shape stay.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
- Append the 22 named `tests/agent` top-level files to the path list of the `mypy` gate definition.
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
- `uv run pytest tests/agent/test_run_validation_gates.py -q` stays green.

## Completion criteria
- The gate definition names all 22 files and all gate runs pass.

## Out of Scope
- Gate logic changes; other gate definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-150024 | 20261226-150024 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-150024 | 20261226-150024 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 83 warnings in 1166.14s (0:19:26) (no new tests in this batch); tests/agent 22-file pytest 772 passed, equal to the HEAD baseline 772 passed (type-only edits); the 22 named tests/agent top-level files mypy 211 -> 0 errors; primary mypy Success (1375 files, the 22 files now individual gate entries); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-150024 | 20261226-150024 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 83 warnings in 1166.14s (0:19:26) (no new tests in this batch); tests/agent 22-file pytest 772 passed, equal to the HEAD baseline 772 passed (type-only edits); the 22 named tests/agent top-level files mypy 211 -> 0 errors; primary mypy Success (1375 files, the 22 files now individual gate entries); drift, skill-size, suppression and docs gates Pass; gate-entry proof: the 22 named tests/agent top-level files join the mypy gate as individual entries in the pyproject.toml files list, the CI command, the tox typecheck env and the gate toolchain tuple, and an injected int return mismatch in tests/agent/test_lifecycle.py is reported by the bare CI mypy command (Found 1 error, 1375 source files); removed, Success |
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
- **Source issue**: issues/20261225-203647_tmagent002_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-223529_tmagent002_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-002633
- **Related target files**: `tools/_validation_gate_toolchain.py`
