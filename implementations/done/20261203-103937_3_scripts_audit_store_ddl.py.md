## Goal
- Create the single canonical DDL authority for the five audit tables plus the INSERT-only guard, so the shape is written in exactly one place and read by the inventory gates (REQ-004 canonical DDL, REQ-007 INSERT-only; AC-3, AC-5).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Precedent: `scripts/shared/mcp_dedup_schema.py` is the module-owned canonical DDL that `tools/check_db_separation.py::_schema_ddl()` reads; the same shape is followed here.
- The five tables are the issue's canonical set: `audit_events` (new), `audit_stream_heads` (new), `audit_retention_state` (new), `audit_legal_holds` (new), `store_meta`.
- Per `rules/persisted-schema-change.md`, `PRAGMA user_version` is stamped at creation only; the first version is 1 and drift is refused, not migrated.
- The INSERT-only guard is enforced in code, not by triggers, because the maintenance connection for retention belongs to issue 005.

## Design decisions
- One module-level string `AUDIT_CANONICAL_DDL` (new) as the only source of the shape; every gate and document reads it, none restates it.
- `NOT NULL` and uniqueness on `event_id` in the DDL itself, so duplicate rejection is a schema property before any code runs.

## Alternatives considered
- DDL read from a `.sql` file like `scripts/eventbus/schema.sql`: rejected; the event contract in `scripts/audit_store/events.py` derives the columns, and a module string keeps DDL and contract in one commit.

## Implementation
### Target file
`scripts/audit_store/ddl.py` (new)

### Procedure
- Define `AUDIT_CANONICAL_DDL` (new) for the five tables, derived from the field list in `scripts/audit_store/events.py` (procedure 2).
- Define `ensure_insert_only` (new), the code-level INSERT-only guard, and `AUDIT_USER_VERSION` (new) as the constant 1 that the manifest generator reads (procedure 7).

### Method
- Column types follow the `mcp_dedup` DDL precedent; `audit_stream_heads` (new) carries `stream_id` (new) per `service_instance_id` (new) per the Plan's recorded assumption pending UNK-02 (stream choice does not change this row's file).

### Details
- No FTS or virtual tables, so the fingerprint's virtual-statement handling does not apply (Plan's persisted-schema check).
- The guard function raises before executing any statement other than `INSERT` and the identity stamp at creation.

## Compatibility considerations
- `tools/check_db_separation.py` (procedure 6) and `tools/generate_reference_table.py` (procedure 7) read this module's constants; renaming them breaks two gates at once.

## Security considerations
- The DDL grants no mutation path; enforcement of the append-only rule is the runtime authorizer in procedure 5.

## Rollback considerations
- N/A: revert the commit; no persisted store exists yet, so no data is affected.

## Validation plan
- `uv run pytest tests/audit_store/test_ddl.py (new) -q`: canonical DDL builds the five tables through `apply_ddl_in_memory` and the INSERT-only guard holds.

## Completion criteria
- A fresh database is created from this string only, and the guard rejects any `UPDATE`, `DELETE`, or DDL statement (AC-3, AC-5).

## Out of Scope
- Store identity and fingerprint refusal (procedure 4); the maintenance connection (issue 005).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/audit_store/ddl.py` per Procedure/Method/Details | Completed | 20261203-125641 | 20261203-125641 | Files: scripts/audit_store/ddl.py. AUDIT_CANONICAL_DDL (five tables, NOT NULL + UNIQUE event_id, UNIQUE (stream_id, event_seq)), ensure_insert_only, AUDIT_USER_VERSION=1. |
| 2 | Add `tests/audit_store/test_ddl.py` per Validation plan | Completed | 20261203-125641 | 20261203-125641 | tests/audit_store/test_ddl.py created (companion). Targeted run: 12 collected, 1 failed (partial-row INSERT vs NOT NULL columns), fixed by full-row helper + added NOT NULL test (attempt 2), re-run 11/11 pass. |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261203-140017 | 20261203-140017 | Batch member row completed by the end-of-batch run. Step 3e pass: ruff, mypy, bandit (-ll, no findings), lint-imports 9 KEPT, gates pass (stale-detector Fail is the new_target_exists artifact for targets created by this batch). | End-of-batch full suite: 17615 passed, 4 skipped in 257.89s (tests/, -n logical, --cov=scripts, -m 'not integration and not production_paths_allowed and not repo_scan'). Diff coverage against master 98% (263 lines, 4 missing) >= 90. run_validation_gates.py fast mode: all gates Pass; detect_stale_references Fail only as the new_target_exists artifact for targets this batch created. |
| 4 | No documentation change; the DDL is recorded in procedure 12 | N/A | 20261203-125641 | — | N/A: no documentation change; DDL ownership statement lives in procedure 12. |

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
- **Requirement ID**: REQ-004, REQ-007 (canonical DDL authority and INSERT-only guard)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `scripts/audit_store/ddl.py`
