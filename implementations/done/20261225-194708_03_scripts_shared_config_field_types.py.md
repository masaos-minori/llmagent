## Goal
Remove two unused shared definitions.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: remove the `declared_type` field and arguments.

## Assumptions
N/A: none

## Design decisions
- Delete both and name `DEFAULT_WARNING_FRACTION` in the comments.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/shared/config_field_types.py`
### Procedure
Modify: remove the `declared_type` field and arguments.
### Method
Edit in place; no behavior change.
### Details
Unread field.

### Companion test files
- `tests/shared/test_config_field_types.py`
  - Procedure: Modify: remove the assertions that only read `declared_type`.
  - Validation: `uv run pytest tests/shared/test_config_field_types.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
Each rule has a distinct `name`.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/shared -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n 'declared_type|WARNING_FRACTION = DEFAULT' scripts tests` returns nothing. `tests/shared` passes.

## Out of Scope
Dedup state vocabularies and the metrics adapter.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-194751 | 20261225-194751 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-194751 | 20261225-194751 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-194751 | 20261225-194751 | Implemented and verified |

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
- **Source issue**: issues/20261225-170228_shunused001_remove-unused-shared-constants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-194702_shunused001_remove-unused-shared-constants.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194708
- **Related target files**: `scripts/shared/config_field_types.py`, `tests/shared/test_config_field_types.py`
