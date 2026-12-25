## Goal
- REQ-001 and REQ-002: classify virtual entries by their definition string.

## Scope
**Release unit**: N/A: not part of a release unit

- The one target file and its companion test.

## Assumptions
- The Plan's assumptions apply.

## Design decisions
- Only virtual entries carry a `str` in `columns_or_definition`.

## Alternatives considered
N/A: a new entry field would change the audit stamp bytes.

## Implementation
### Target file
`scripts/shared/schema_fingerprint.py`
### Procedure
1. Add the failing tests.
2. Change `_is_name_only`.

### Method
Type check on `columns_or_definition`.

### Details
Return `isinstance(entry.columns_or_definition, str)`; update the docstring.

### Companion test files
- `tests/shared/test_schema_fingerprint.py`
  - Procedure: refuse an extra index, trigger, and table next to a column-only table.
  - Validation: fails before the change.

## Compatibility considerations
Stricter refusal; accepted existing databases are unchanged (Plan AC-2).

## Security considerations
N/A: the gate only becomes stricter.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared tests/db tests/deploy tests/audit_store` passes.

## Completion criteria
- The three extra objects are refused.

## Out of Scope
- DDL normalization.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | — | — |  |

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
- **Source issue**: issues/20261225-232357_schemagate001_stop-treating-column-only.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-082806_schemagate001_stop-treating-column-only.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261226-082806
- **Related target files**: `scripts/shared/schema_fingerprint.py`, `tests/shared/test_schema_fingerprint.py`
