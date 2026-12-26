## Goal
- Replace the 51 sibling `tests/agent/...` paths added by the `tmagent001` to `tmagent004` Plans in the mypy gate definition of `tools/_validation_gate_toolchain.py` with the parent `tests/agent` (`REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The source Plan's frozen Requirement text and acceptance criteria define done; this document only operationalizes the Plan's Phase 2 item.
- Sequencing: all earlier backlog slices freeze before this Plan in the batch; this Plan is the last `tests/agent` slice and collapses the sub-package and named-file gate entries its siblings added.

## Design decisions
- Collapse-only edit: 51 path entries become the parent entry; the gate name and command shape stay.

## Alternatives considered
N/A: the parity edit (append the directory to every naming place in one step) is fixed by the source Plan's frozen Requirement text.

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
- Replace the 51 sibling `tests/agent/...` paths of the `mypy` gate definition with `tests/agent`.
### Method
- Single-entry edit; sibling documents cover `pyproject.toml`, `.github/workflows/ci.yml`, and `tox.ini`.
### Details
- The `mypy` gate definition carries the 51 sibling paths after the sibling Plans' edits (state assumed at cycle time, re-checked before the collapse).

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
- The gate definition names `tests/agent` with no `tests/agent/`-prefixed paths left and all gate runs pass.

## Out of Scope
- Gate logic changes; other gate definitions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-182154 | 20261226-182154 |  |
| 2 | Verify the quoted scope stays in step across the gate places (Validation plan) | Completed | 20261226-182154 | 20261226-182154 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1236.08s (0:20:36) (unfiltered serial run, equal to the standing 21164 passed 12 skipped baseline, no new tests in this batch); the 19 named tests/agent files pytest 1003 passed, equal to the HEAD baseline 1003 passed (type-only edits); the 19 named files mypy 198 -> 0 errors; primary mypy Success (1480 files, tests/agent now a single directory gate entry); drift, skill-size, suppression and docs gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-182154 | 20261226-182154 | end-of-batch full suite 2026-12-26: 21164 passed, 12 skipped, 82 warnings in 1236.08s (0:20:36) (unfiltered serial run, equal to the standing 21164 passed 12 skipped baseline, no new tests in this batch); the 19 named tests/agent files pytest 1003 passed, equal to the HEAD baseline 1003 passed (type-only edits); the 19 named files mypy 198 -> 0 errors; primary mypy Success (1480 files, tests/agent now a single directory gate entry); drift, skill-size, suppression and docs gates Pass; gate-entry proof: the six tests/agent sub-package entries and the 45 named tests/agent top-level file entries are replaced by the single tests/agent directory entry in the pyproject.toml files list, the CI command, the tox typecheck env and the gate toolchain tuple, and an injected int assignment in tests/agent/test_tool_audit.py is reported by the bare CI mypy command (Found 1 error, 1480 source files); removed, Success |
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
- **Source issue**: issues/20261225-203647_tmagent005_clear-mypy-errors-in.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-224804_tmagent005_clear-mypy-errors-in.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-003317
- **Related target files**: `tools/_validation_gate_toolchain.py`
