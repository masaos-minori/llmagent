## Goal

Apply the recorded vocabulary decision at the definition: the underscore spelling, no new outcome, membership unchanged.

## Scope
**Release unit**: A vocabulary decision

Phase 1 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 01): Modify: rename the not-applied value to the decided spelling `confirmed_not_applied` (new) (value and `WriteOutcome` literal) only; no new outcome, `NO_AUTO_RETRY_OUTCOMES` unchanged; keep `AUDIT_PHASES` and the field builder as the single contract.

## Assumptions

- UNK-01 closed on 2026-12-04 by the owner decision: the underscore spelling `confirmed_not_applied` (new) everywhere; the rename is executed by this Plan's own procedure.
- UNK-02 closed on 2026-12-04: no new write outcome is approved, so `NO_AUTO_RETRY_OUTCOMES` membership stays `{outcome_unknown, applied_audit_failed}`.
- The persisted databases hold no value equal to the hyphenated outcome today, so a value-only rename needs no data migration.
- Baseline (2026-12-04): `WriteOutcome` lines 21-23 has three members; `NO_AUTO_RETRY_OUTCOMES` lines 33-35 has two and no `scripts/` consumer; `build_write_audit_fields()` line 40 has no `operation_id`.
- `SHARED-009`: the Writer and `audit.sqlite` are not implemented, so the field builder's consumer side is asserted against the stand-in client from Plan `auditsql003`.

## Design decisions

- The definition is the single authority read through constants by nine importers; consumers read the vocabulary here, so only the value and the literal change.

## Alternatives considered

N/A: keeping the hyphenated spelling is the state the recorded decision replaces.

## Implementation
### Target file
`scripts/shared/write_outcome.py`

### Procedure
Rename the not-applied value and the `WriteOutcome` literal to `confirmed_not_applied` (new); add no outcome member.

### Method
Edit the value and the literal together; keep `NO_AUTO_RETRY_OUTCOMES` members and `AUDIT_PHASES` unchanged.

### Details
Consumers that read the value through the constants are named by the plan's impact analysis; the pinned assertion is the companion test. The `operation_id` gap in `build_write_audit_fields()` is not this row's scope.

### Companion test files
- `tests/shared/test_write_outcome.py`
  - Procedure: Assert the resolved value, the extended membership, and that the not-applied outcome stays retryable; the pinned literal at line 25 and the exact set at line 34 change with the rename.
  - Validation: `uv run pytest tests/shared/test_write_outcome.py -q`.

## Compatibility considerations

Nine direct importers across `shared`, `agent`-adjacent, and four server packages read the vocabulary through this definition; the spelling change is observable to each.

## Security considerations

N/A: value spelling.

## Rollback considerations

Revert the commit.

## Validation plan

- `uv run pytest tests/shared/test_write_outcome.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The value and the literal are the decided spelling, membership is unchanged, and the pinned assertions pass.

## Out of Scope

The consumer-side rename at the doc and test sites, which the Phase 7 rows handle; the `operation_id` field builder gap.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Update the tests per Validation plan (companion) | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | Update documentation | N/A | — | — | N/A: documentation is Phase 7 rows of the Plan |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003; AC-1, AC-2, AC-4
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/shared/write_outcome.py`, `tests/shared/test_write_outcome.py`
