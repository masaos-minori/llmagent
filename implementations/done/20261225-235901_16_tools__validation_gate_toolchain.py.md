## Goal
- Append `tests/integration` to the mypy gate definition paths in `tools/_validation_gate_toolchain.py`, the fourth gate place (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: the `tests/audit_store`, `tests/tools`, and `tests/db` Plans freeze earlier in this batch and their gate edits land before this slice; later slices append their own directories to the same places and re-measure their own counts.

## Design decisions
- Extend the mypy gate definition's path tuple with one entry; the gate name and command shape stay.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
- Append `tests/integration` to the path list of the `mypy` gate definition.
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
- The gate definition names `tests/integration` and all gate runs pass.

## Out of Scope
- Gate logic changes; other gate definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-082231 | 20261226-082231 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-082231 | 20261226-082231 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.77s (0:06:16) (no new tests in this batch); tests/integration pytest 200 passed 6 skipped, equal to the HEAD worktree baseline 200 passed 6 skipped (type-only edits); tests/integration mypy 48 -> 0 errors across the 12 files; primary mypy Success (923 files, tests/integration now in the gate scope); drift, skill-size, taxonomy and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-082231 | 20261226-082231 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 85 warnings in 376.77s (0:06:16) (no new tests in this batch); tests/integration pytest 200 passed 6 skipped, equal to the HEAD worktree baseline 200 passed 6 skipped (type-only edits); tests/integration mypy 48 -> 0 errors across the 12 files; primary mypy Success (923 files, tests/integration now in the gate scope); drift, skill-size, taxonomy and docs gates Pass; gate-extension proof: an injected int/str assignment in tests/integration/test_session_recovery.py is reported by the bare CI mypy command (Found 1 error, 923 files); removed, Success |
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
- **Source issue**: issues/20261225-203646_tmintg001_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-213216_tmintg001_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-235901
- **Related target files**: `tools/_validation_gate_toolchain.py`
