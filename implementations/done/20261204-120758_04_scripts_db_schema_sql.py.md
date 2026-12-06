## Goal

Verify that the persisted CHECK vocabulary is unchanged by the state decision.

## Scope
**Release unit**: B state vocabulary and intent gate

Phase 2 of Plan `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. Change Responsibility (frozen row 04): Verify only: the `tool_call_state.state` CHECK stays unchanged, because the state decision adds no member (`rules/persisted-schema-change.md` does not apply; decision UNK-03, closed 2026-12-04).

## Assumptions

- UNK-03 closed on 2026-12-04: no CHECK member is added, so no fingerprint or archive-and-recreate path is triggered.
- In `scripts/db/schema_sql.py` the `CREATE TABLE IF NOT EXISTS tool_call_state` is at line 234 and the state CHECK at line 238, re-measured 2026-12-06 at HEAD `7df285b9c3aa` (the frozen citation was two lines higher in a longer file; the superseded numbers are recorded in the Execution Status Notes). The index is at line 245. The CHECK members are the nine states of `TOOL_CALL_STATES` with no addition, which confirms the recorded decision.
- In `docs/41_db/db_02_architecture_and_schema-schema-reference.md` the paragraph that records the CHECK pattern for `tool_call_state.state` and the fingerprint refusal is line 44 (re-measured 2026-12-06), and it reads the DDL through `scripts/db/schema_sql.py`.

## Design decisions

- A verify-only row changes nothing; the gate proves the decision is consistent with the DDL authority.

## Alternatives considered

N/A: adding a member is closed by the recorded decision.

## Implementation
### Target file
`scripts/db/schema_sql.py`

### Procedure
Confirm the CHECK members match the nine-state vocabulary with no addition.

### Method
Read the CHECK definition and run the schema gate; no edit.

### Details
Lightweight row: verification only, no code change.



## Compatibility considerations

The DDL authority is read by the schema fingerprint gate and the schema-reference doc; both must show no drift.

## Security considerations

N/A: verification.

## Rollback considerations

N/A: no change.

## Validation plan

- `uv run pytest tests/deploy/test_init_db_schema_gate.py -q`.
- Full validation per `rules/toolchain.md`.

## Completion criteria

The gate passes with the CHECK unchanged, which confirms the recorded decision.

## Out of Scope

The schema-reference doc confirmation, which Plan row 28 owns.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261206-123208 | 20261206-123208 | verify-only: CHECK members equal TOOL_CALL_STATES (9 members, no addition) |
| 2 | Run the tests named by Related Tests per Validation plan | Completed | 20261206-123208 | 20261206-123208 | tests/deploy/test_init_db_schema_gate.py 10 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261206-123208 | 20261206-123208 | pre-commit gates pass for schema_sql.py; full suite deferred to the release-unit B boundary (row 07) |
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
- **Requirement ID**: REQ-004, REQ-007; AC-3, AC-6
- **Source issue**: `issues/20261201-182229_auditsql004_audit-intent-before-dispatch.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261204-112240
- **Related target files**: `scripts/db/schema_sql.py`
