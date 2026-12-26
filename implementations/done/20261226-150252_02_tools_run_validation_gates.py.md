## Goal
Let fast mode select a toolchain gate that declares fast mode and matches a changed path.

## Scope
**Release unit**: N/A: not part of a release unit
- `tools/run_validation_gates.py` only, for `REQ-001`, `REQ-002` of the Plan.

## Assumptions
- Overlapping frozen Plans edit other parts of the shared files (recorded in the Plan's Assumptions); re-read the file before editing.

## Design decisions
- A toolchain gate without fast mode or without patterns stays full-mode only.

## Alternatives considered
N/A: decided in the Plan's Design section

## Implementation
### Target file
`tools/run_validation_gates.py`
### Procedure
Change the toolchain branch of `select_gates`, its docstring, and the module docstring.
### Method
Widen the final `elif mode == MODE_FULL` condition; keep the single pass over `_ALL_GATES` so the documented order holds.
### Details
- Toolchain branch: append when `mode == MODE_FULL`, or when `gate.mode == MODE_FAST` and `_matches(changed_list, gate.patterns)` is true.
- `_matches` returns false for empty patterns, so no other toolchain gate enters fast mode.
- Module docstring: "Fast mode runs only the matched routing gates; full mode adds every toolchain gate" gains the exception that `bandit` also runs in fast mode for `scripts/` Python files.
- `select_gates` docstring: state the same exception.

## Compatibility considerations
N/A: no public contract; a validation tool and its documents

## Security considerations
N/A: no runtime code, input, or secret is touched

## Rollback considerations
N/A: revert the commit

## Validation plan
`uv run pytest tests/tools/test_run_validation_gates.py`; `uv run mypy --no-namespace-packages tools/run_validation_gates.py`; `uv run python tools/check_module_size.py --scripts-dir tools --baseline tools/check_module_size_tools_baseline.txt`.

## Completion criteria
- A fast selection for `scripts/x.py` and for `scripts/a/x.py` holds `bandit`; for `docs/x.md` it does not.
- The full selection is unchanged.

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261226-113128_flowfix002_bandit-fast-gate.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-145200_flowfix002_bandit-fast-gate.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-150252
- **Related target files**: `tools/run_validation_gates.py`
