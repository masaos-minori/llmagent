## Goal
- Create store identity for the audit store — store UUID, generation, `PRAGMA user_version`, schema fingerprint, installation marker — with refusal states that fire before any modification (REQ-005 identity and drift refusal; AC-3).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The identity pattern follows `scripts/shared/mcp_dedup_schema.py` (store uuid, generation, `user_version`, marker, refusal states) but is re-implemented inside `audit_store`; the mcp_dedup modules are not imported (Plan Assumptions, extraction is a separate scope decision).
- Acceptance or refusal of a persisted database happens only through `scripts/shared/schema_fingerprint.py::assert_matches` (line 388) with `expected_fingerprint` (line 321) built from `AUDIT_CANONICAL_DDL` (procedure 3).
- Refusal states follow the vocabulary recorded in `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`: `lost`, `replaced`, `legacy_or_unverified`, `schema_mismatch`, `identity_mismatch`; a refused store is never silently recreated or migrated.

## Design decisions
- Identity check runs on every open and refuses before any write, mirroring the dedup store so one reader-facing rule applies to both stores: a state that is not `healthy` is a refusal.
- The first `user_version` is 1, stamped at creation only; there is no migration runner for the audit store.

## Alternatives considered
- Importing the dedup identity module: rejected, it would create a cross-purpose coupling and `docs/41_db/db_10_audit_store.md` states the audit store defines its own authority.

## Implementation
### Target file
`scripts/audit_store/identity.py` (new)

### Procedure
- Define `StoreIdentity` (new) carrying the store UUID, generation, `user_version`, fingerprint, and installation marker, and `verify_identity` (new) that stamps a fresh store or compares the existing stamp on open.
- Raise the recorded refusal states on drift, a missing stamp, or a stamp naming a different store; the refusal names the state and the file path.

### Method
- Build the expected fingerprint from `AUDIT_CANONICAL_DDL`; reuse `schema_fingerprint` rather than re-implementing hashing.

### Details
- No file is changed on refusal — the refusal is the whole behavior; the operator runbook in `docs/41_db/db_10_audit_store.md` resolves a refused store.

## Compatibility considerations
- The state vocabulary is shared with the dedup store through documentation only; no import from `scripts/shared/mcp_dedup*`.

## Security considerations
- Refusal-before-write prevents a drifted or wrong store from being silently modified.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run pytest tests/audit_store/test_identity.py (new) -q`: fresh store stamped; fingerprint or identity mismatch refused before any write (AC-3).

## Completion criteria
- A drifted or identity-mismatched store is refused before any modification, and a fresh store is created from the canonical DDL with version 1.

## Out of Scope
- The append path and authorizer (procedure 5); the operator runbook content (procedure 12 documents it, this row creates no doc).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Create `scripts/audit_store/identity.py` per Procedure/Method/Details | Pending | — | — | |
| 2 | Add `tests/audit_store/test_identity.py` per Validation plan | Pending | — | — | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Pending | — | — | |
| 4 | No documentation change; behavior is recorded in procedure 12 | Pending | — | — | |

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
- **Requirement ID**: REQ-005 (store identity and drift refusal)
- **Source issue**: `issues/20261201-182227_auditsql002_audit-event-store-contract.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-072812_auditsql002_audit-event-store-contract.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-103937
- **Related target files**: `scripts/audit_store/identity.py`
