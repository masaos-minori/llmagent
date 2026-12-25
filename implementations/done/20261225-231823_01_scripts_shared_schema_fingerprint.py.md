## Goal
Introduce the NamedTuple and use attribute names.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- None beyond the Plan.

## Design decisions
- Separate columns and definition fields would change the serialized layout and so the audit stamp; one slot keeps it.

## Alternatives considered
N/A: small change.

## Implementation
### Target file
`scripts/shared/schema_fingerprint.py`
### Procedure
Introduce the NamedTuple and use attribute names.
### Method
Direct edit.
### Details
REQ-001: TableEntry is a NamedTuple of the same six slots, slot two named columns_or_definition; no numeric indexing remains; comparison results and messages are unchanged.

## Compatibility considerations
Stamp bytes and messages are unchanged.

## Security considerations
The startup schema gate keeps its current comparisons; a pre-existing gap for column-only tables is reported, not changed here.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q`

## Completion criteria
- REQ-001 holds and the validation passes.

## Out of Scope
- DDL normalization rules and the name-only classification rule (filed separately as schemagate001).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change | Completed | 20261225-232341 | 20261225-232341 |  |
| 2 | Run the validation | Completed | 20261225-232341 | 20261225-232341 |  |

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
- **Source issue**: issues/20261225-211414_fptuple001_name-schema-fingerprint-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-231817_fptuple001_name-schema-fingerprint-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-231823
- **Related target files**: `scripts/shared/schema_fingerprint.py`
