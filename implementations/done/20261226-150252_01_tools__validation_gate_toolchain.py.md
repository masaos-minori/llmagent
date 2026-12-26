## Goal
Declare the `bandit` gate as a fast-mode gate for Python files under `scripts/`.

## Scope
**Release unit**: N/A: not part of a release unit
- `tools/_validation_gate_toolchain.py` only, for `REQ-001` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Keep `source=SOURCE_TOOLCHAIN` and the command unchanged.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tools/_validation_gate_toolchain.py`
### Procedure
Edit the `bandit` gate entry and the import from `tools._validation_gate_defs`.
### Method
Set `mode` to the fast value and add `patterns`.
### Details
- Import `MODE_FAST` next to `MODE_FULL`.
- In the gate named `bandit`: `mode=MODE_FAST`, `patterns=("scripts/*.py", "scripts/**/*.py")`.
- Until the `select_gates` change (next procedure) lands, this edit has no effect.

## Compatibility considerations
N/A: no public contract; a validation tool and its documents

## Security considerations
N/A: no runtime code, input, or secret is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/tools/test_run_validation_gates.py`; `uv run ruff check tools/_validation_gate_toolchain.py`.

## Completion criteria
- The gate declares fast mode and both patterns; its command is unchanged.

## Out of Scope
- Every other file; the files under `scripts/`; the CI workflow.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-152107 | 20261226-152107 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261226-152107 | 20261226-152107 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-152107 | 20261226-152107 |  |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261226-113128_flowfix002_bandit-fast-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-145200_flowfix002_bandit-fast-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150252
- **Related target files**: `tools/_validation_gate_toolchain.py`
