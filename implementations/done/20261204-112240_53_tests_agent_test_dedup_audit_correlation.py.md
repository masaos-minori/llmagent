## Goal

Assert correlation through the client identity instead of the local record fields.

## Scope
**Release unit**: E tests

Phase 7 of Plan `plans/20261203-092459_auditsql003_audit-emission-migration.md`. Change Responsibility (frozen row 53): Modify: correlation is asserted through the client identity.

## Assumptions

- 11 audit assertions today; Baseline (2026-12-04) uses per-file totals.

## Design decisions

- Correlation fields move to the client identity.

## Alternatives considered

N/A: correlation asserted on a local shape is what the migration removes.

## Implementation
### Target file
`tests/agent/test_dedup_audit_correlation.py`

### Procedure
Assert the correlation fields come from the client identity.

### Method
Read the appended event's identity through the shared fixture.

### Details
Shared row with Plan `auditsql004`, which adds the intent-side join assertions after this Plan; only the identity-side assertions belong here.



## Compatibility considerations

Shared row with Plan `auditsql004`; do not restructure the file here.

## Security considerations

N/A: test change.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/agent/test_dedup_audit_correlation.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

Correlation is asserted through the client identity and the file passes.

## Out of Scope

The intent-side correlation assertions owned by Plan `auditsql004`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-090121 | 20261206-090121 | Applied per Procedure to tests/agent/test_dedup_audit_correlation.py |
| 2 | Move the identity assertions per Validation plan | Completed | 20261206-090121 | 20261206-090121 | tests/agent/test_dedup_audit_correlation.py: 1 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-091113 | 20261206-091113 | gates pass; awaiting end-of-batch full suite |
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
- **Requirement ID**: REQ-009 (caller identity passed once), REQ-014 (assertions updated without weakening)
- **Source issue**: `issues/20261201-182228_auditsql003_audit-emission-migration.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-092459_auditsql003_audit-emission-migration.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `tests/agent/test_dedup_audit_correlation.py`
