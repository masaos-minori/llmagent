## Goal
Convert a non-operational database error into the typed refusal at the open boundary.

## Scope
**Release unit**: N/A: not part of a release unit

- Only `scripts/shared/mcp_dedup.py`.

## Assumptions
N/A: none

## Design decisions
- Behaviour not named in the Plan stays unchanged.

## Alternatives considered
N/A: private helpers or test change only

## Implementation
### Target file
`scripts/shared/mcp_dedup.py`

### Procedure
1. In `DedupStore.__init__`, move the PRAGMA statements that follow `sqlite3.connect` into the classification `try`.
2. Add `except sqlite3.OperationalError:` that closes and re-raises, then `except sqlite3.DatabaseError as exc:` that closes and raises `DedupStoreError` with `legacy_or_unverified`.

### Method
Direct edit.

### Details
N/A: the procedure steps are complete

## Compatibility considerations
N/A: private helpers or test change only

## Security considerations
N/A: private helpers or test change only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run ruff check`, `uv run mypy`, and `uv run pytest` for the module

## Completion criteria
- The procedure steps are applied and the checks pass.

## Out of Scope
- Any other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-002211 | 20261225-002211 | Checks passed |
| 2 | Add or update tests per Validation plan | Completed | 20261225-002211 | 20261225-002211 | Checks passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-002211 | 20261225-002211 | Checks passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-002211 | 20261225-002211 | Checks passed |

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
- **Source issue**: issues/20261224-235801_dedupfix001_corrupt-dedup-store-resolution.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-235907_dedupfix001_corrupt-dedup-store-resolution.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-000118
- **Related target files**: `scripts/shared/mcp_dedup.py`
