## Goal
Serialize the named tuples as arrays.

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
`scripts/audit_store/identity.py`
### Procedure
Serialize the named tuples as arrays.
### Method
Direct edit.
### Details
REQ-002: fingerprint_text produces the same audit stamp for the same schema (orjson does not serialize tuple subclasses without a default).

## Compatibility considerations
Stamp bytes and messages are unchanged.

## Security considerations
The startup schema gate keeps its current comparisons; a pre-existing gap for column-only tables is reported, not changed here.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/shared tests/db tests/deploy tests/audit_store -q`

## Completion criteria
- REQ-002 holds and the validation passes.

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
- **Requirement ID**: REQ-002
- **Source issue**: issues/20261225-211414_fptuple001_name-schema-fingerprint-fields.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-231817_fptuple001_name-schema-fingerprint-fields.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-231823
- **Related target files**: `scripts/audit_store/identity.py`
