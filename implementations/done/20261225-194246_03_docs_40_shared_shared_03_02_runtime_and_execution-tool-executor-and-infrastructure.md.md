## Goal
Delete the unused estimating token counter.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: describe only the exact counters in the token counter section.

## Assumptions
N/A: none

## Design decisions
- Delete the function, its private helpers and the unused imports; describe only the exact counters.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
### Procedure
Modify: describe only the exact counters in the token counter section.
### Method
Edit in place; no behavior change.
### Details
The section describes a fallback no production path performs.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
The cases move to the exact counter, which stays fail-closed.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n -w 'get_token_count|_WarnOnce' scripts tests docs` returns nothing. `tests/shared/test_token_counter.py` and `tests/agent` pass.

## Out of Scope
`shared/token_estimation.py`, budget logic in `scripts/agent`, configuration keys.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-194433 | 20261225-194433 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-194433 | 20261225-194433 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-194433 | 20261225-194433 | Implemented and verified |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261225-170228_toktail001_remove-unused-estimate-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-194241_toktail001_remove-unused-estimate-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194246
- **Related target files**: `docs/40_shared/shared_03_02_runtime_and_execution-tool-executor-and-infrastructure.md`
