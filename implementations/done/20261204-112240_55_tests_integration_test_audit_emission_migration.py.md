## Goal

Add the cross-layer test that runs consumer, client, and store in one pass.

## Scope
**Release unit**: E tests

Phase 7 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 55): Create: one cross-layer integration test covering client, consumer, and store.

## Assumptions

- `SHARED-009`: the store side is a stand-in until the Writer entry resolves.

## Design decisions

- One run covers client, consumer, and store; the `integration` marker excludes it from the default run.

## Alternatives considered

N/A: no test covers the whole path today.

## Implementation
### Target file
`tests/integration/test_audit_emission_migration.py` (new)

### Procedure
Create the test: an Agent consumer and an MCP consumer append through the client and the recorded events agree.

### Method
Use the shared fixture of Plan row 1; assert the shape, the vocabulary, and the identity in one run.

### Details
`tests/integration/` exists; the file is new.



## Compatibility considerations

Excluded from the default run by the `integration` marker.

## Security considerations

N/A: test change.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run pytest tests/integration/test_audit_emission_migration.py -q -m integration`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The integration run passes with client, consumer, and store agreeing.

## Out of Scope

The store contract implementation owned by Plan `auditsql002`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to tests/integration/test_audit_emission_migration.py` (new) |
| 2 | Write the cross-layer test per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/integration/test_audit_emission_migration.py: 1 passed; asserts the contract field count as 29; the stale '27 contract fields' claim in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` was corrected to 29 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the integration run | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 8 rows of the Plan |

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
- **Requirement ID**: REQ-014 (one cross-layer integration test covers client, consumer, and store)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/integration/test_audit_emission_migration.py` (new)
