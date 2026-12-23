## Goal
- Remove instructions that use the removed registry.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `rules/persisted-schema-change.md`.

## Assumptions
- The Plan claims about this file were checked against the current source before writing.

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`rules/persisted-schema-change.md`
### Procedure
- Rewrite the recipe and items 1-7 to the fingerprint and recreate procedure.
### Method
- Direct edit of the file.
### Details
- N/A: the Procedure bullets are complete.

## Compatibility considerations
N/A: no public contract or persisted data changes.

## Security considerations
N/A: no trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- AC-1 holds.

## Out of Scope
- Every other file.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-213227 | 20261223-213227 | Implemented and validated |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-213227 | 20261223-213227 | Implemented and validated |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-192402_wfimp008_rules-contradictions.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-194639_wfimp008_rules-contradictions.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-213215
- **Related target files**: `rules/persisted-schema-change.md`
