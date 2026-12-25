## Goal
Write the EventBus column names directly in SQL and delete `scripts/eventbus/_constants.py`.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: inline the column names in SQL and row access.

## Assumptions
N/A: none

## Design decisions
- Mechanical replacement only.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/eventbus/delivery_repo.py`
### Procedure
Modify: inline the column names in SQL and row access.
### Method
Edit in place; no behavior change.
### Details
Interpolates constants into static SQL.

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Values stay parameter-bound; only constant column names move into the SQL text.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/eventbus -q`, ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n '_COL_|eventbus._constants' scripts tests docs` returns no hit. `uv run bandit -r scripts/eventbus -c pyproject.toml -ll` reports no new finding and `tests/eventbus` passes.

## Out of Scope
Query logic and transaction boundaries.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-200734 | 20261225-200734 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-200734 | 20261225-200734 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-200734 | 20261225-200734 | Implemented and verified |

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261225-170230_ebcol001_inline-eventbus-column-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-200615_ebcol001_inline-eventbus-column-constants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-200622
- **Related target files**: `scripts/eventbus/delivery_repo.py`
