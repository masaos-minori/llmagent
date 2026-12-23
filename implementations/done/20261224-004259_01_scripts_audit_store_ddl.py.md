## Goal
- Modify: delete the two guard functions and their constant and rewrite the docstring to name `store._authorizer`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/ddl.py`, with its companion tests.

## Assumptions
- `rg 'ensure_insert_only|assert_insert_only_script'` (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/ddl.py`
### Procedure
- Modify: delete the two guard functions and their constant and rewrite the docstring to name `store._authorizer`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `ensure_insert_only`, `assert_insert_only_script`, and `_ALLOWED_STATEMENT_PREFIXES` are removed.
- `REQ-002`: The `ddl.py` docstring names `store._authorizer` as the append-only enforcement.

### Companion test files
- `tests/audit_store/test_ddl.py`
  - Procedure: Modify: delete `TestInsertOnlyGuard` and the guard mention in the module docstring.
  - Validation: the file's tests pass, or the file is gone when deleted.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg 'insert_only|_ALLOWED_STATEMENT_PREFIXES' scripts tests` returns nothing and the store append-only tests pass.
- The docstring mentions no code guard in `ddl.py`.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-021721 | 20261224-021721 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261224-021721 | 20261224-021721 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261224-021721 | 20261224-021721 |  |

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
- **Source issue**: issues/done/20261223-235644_audit002_remove-dead-insert-guard.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003034_audit002_remove-dead-insert-guard.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004259
- **Related target files**: `scripts/audit_store/ddl.py`, `tests/audit_store/test_ddl.py`
