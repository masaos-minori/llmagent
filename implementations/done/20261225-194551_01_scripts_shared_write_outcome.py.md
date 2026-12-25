## Goal
Delete the legacy write-audit field builder.

## Scope
**Release unit**: N/A: not part of a release unit
- Modify: remove the builder and phase set; rewrite the docstring.

## Assumptions
N/A: none

## Design decisions
- Delete the builder and its phase set; describe the module as the write-outcome vocabulary only.

## Alternatives considered
N/A: refactor without contract impact.

## Implementation
### Target file
`scripts/shared/write_outcome.py`
### Procedure
Modify: remove the builder and phase set; rewrite the docstring.
### Method
Edit in place; no behavior change.
### Details
Dead record shape with a false docstring.

### Companion test files
- `tests/shared/test_write_outcome.py`
  - Procedure: Modify: delete the tests of the removed symbols.
  - Validation: `uv run pytest tests/shared/test_write_outcome.py -q`

## Compatibility considerations
N/A: behavior is unchanged.

## Security considerations
`validate_event()` stays the enforcement point for audit records.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/shared/test_write_outcome.py tests/audit_store -q`; ruff, mypy, `uv run lint-imports`, `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
`rg -n 'build_write_audit_fields|AUDIT_PHASES' scripts tests docs` returns nothing. `tests/shared/test_write_outcome.py` and `tests/audit_store` pass.

## Out of Scope
Audit emission in `scripts/mcp_servers` and `scripts/agent`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation | Completed | 20261225-194630 | 20261225-194630 | Implemented and verified |
| 2 | Add or update tests per Validation plan | Completed | 20261225-194630 | 20261225-194630 | Implemented and verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-194630 | 20261225-194630 | Implemented and verified |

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
- **Source issue**: issues/20261225-170228_wraudit001_remove-legacy-audit-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-194545_wraudit001_remove-legacy-audit-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-194551
- **Related target files**: `scripts/shared/write_outcome.py`, `tests/shared/test_write_outcome.py`
