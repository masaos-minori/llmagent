## Goal
Make the tests state the new fast-mode selection.

## Scope
**Release unit**: N/A: not part of a release unit
- `tests/tools/test_run_validation_gates.py` only, for `REQ-001`, `REQ-002` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- Assert on the exact set of toolchain names, so another gate entering fast mode fails.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tests/tools/test_run_validation_gates.py`
### Procedure
Update two existing tests and add one parametrized test.
### Method
Edit `test_selection_scripts_fast_excludes_toolchain` and `test_modes_full_adds_toolchain_sequence`.
### Details
- Rename `test_selection_scripts_fast_excludes_toolchain` to say that fast mode selects only `bandit`; assert the toolchain names of the selection equal `{"bandit"}`.
- In `test_modes_full_adds_toolchain_sequence`, replace the "no toolchain gate in fast" assertion with the same equality.
- Add a parametrized test: `bandit` is selected for `scripts/x.py` and `scripts/a/x.py`, and not for `docs/a.md`, `tools/x.py`, `scripts/a/x.sh`.

## Compatibility considerations
N/A: no public contract; a validation tool and its documents

## Security considerations
N/A: no runtime code, input, or secret is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/tools/test_run_validation_gates.py`; the new cases fail when the two source edits are reverted.

## Completion criteria
- All tests of the file pass.

## Out of Scope
- Every other file; the files under `scripts/`; the CI workflow.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261226-152107 | 20261226-152107 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261226-152107 | 20261226-152107 |  |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261226-113128_flowfix002_bandit-fast-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-145200_flowfix002_bandit-fast-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150252
- **Related target files**: `tests/tools/test_run_validation_gates.py`
