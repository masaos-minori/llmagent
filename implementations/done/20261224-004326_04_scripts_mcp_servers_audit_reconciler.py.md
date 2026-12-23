## Goal
- Modify: import the intent constants from `audit_store.events` instead of `writer_server`.

## Scope
**Release unit**: N/A: not part of a release unit
- One target file: `scripts/mcp_servers/audit_reconciler.py`.

## Assumptions
- an import line (module audit_store.writer_server import INTENT_EVENT_TYPES, INTENT_OUTCOME) (checked while the Plan was verified).

## Design decisions
- Follow the Design section of the Plan.

## Alternatives considered
N/A: settled in the Plan.

## Implementation
### Target file
`scripts/mcp_servers/audit_reconciler.py`
### Procedure
- Modify: import the intent constants from `audit_store.events` instead of `writer_server`.
### Method
- Direct edit of the file.
### Details
- `REQ-001`: `INTENT_EVENT_TYPES` and `INTENT_OUTCOME` are defined only in `events.py`.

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/done/20261223-235646_audit004_single-intent-scope-vocabulary.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-003047_audit004_single-intent-scope-vocabulary.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-004326
- **Related target files**: `scripts/mcp_servers/audit_reconciler.py`
