## Goal
- Modify: delete the local intent and scope constants and import them from `events` and `maintenance_protocol`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/audit_store/retention.py`.

## Assumptions
- `retention` constants block (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/audit_store/retention.py`
### Procedure
- Modify: delete the local intent and scope constants and import them from `events` and `maintenance_protocol`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `INTENT_EVENT_TYPES` and `INTENT_OUTCOME` are defined only in `events.py`.
- `REQ-002`: `SCOPE_ALL` and `SCOPE_STREAM_PREFIX` are defined only in `maintenance_protocol.py`.

## Compatibility considerations
N/A: see the Plan's Risks section.

## Security considerations
N/A: see the Plan's Risks section.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- Targeted tests of the changed module, then the repository validation gates.

## Completion criteria
- `rg '^INTENT_(EVENT_TYPES|OUTCOME)' scripts` matches only `events.py` and `lint-imports` passes.
- `rg '^SCOPE_(ALL|STREAM_PREFIX)' scripts` matches only `maintenance_protocol.py`.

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
- **Source issue**: issues/done/20261223-235646_audit004_single-intent-scope-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003047_audit004_single-intent-scope-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004326
- **Related target files**: `scripts/audit_store/retention.py`
