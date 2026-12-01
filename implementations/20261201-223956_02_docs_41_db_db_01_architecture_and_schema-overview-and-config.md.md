## Goal

Align this document with the canonical model defined by the plan's inventory row: state its own responsibility, remove the duplicated per-store inventory and the duplicated identity-stamp value, correct the stale `PRAGMA user_version` claim, and qualify its count statement (`REQ-001` single maintained inventory, `REQ-003` per-document responsibility statement, `REQ-004` duplicates reduced to links, `REQ-005` scoped counts, `REQ-006` role term for `mcp_dedup.sqlite`, `REQ-010` existing gates only).

## Scope
**Release unit**: N/A: not part of a release unit

- Edit the overview section that carries the per-store inventory detail and the two derived/disposable stores paragraph.

## Assumptions

- Step 3a verification (2026-12-01): the statement at line 36 that the identity stamp carries `PRAGMA user_version = 1` contradicts `scripts/shared/mcp_dedup_schema.py` (`_USER_VERSION = 2`) and contradicts `docs/41_db/db_08_active_databases.md` line 72. Removing the restatement is the fix, because `REQ-004` keeps the value in one place.
- `scripts/db/create_schema.py` validates by shared fingerprint and reads no `user_version`; the Plan's claim about that is confirmed, so no code change is implied here.
- The role term for `mcp_dedup.sqlite` stays ADR-008's term (plan decision D2); the sentence is qualified with the operational-status and evidence attributes.

## Design decisions

- The responsibility statement names this document's own concern only: the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior.
- The count sentence keeps the scoped term `platform database` defined by `docs/41_db/db_08_active_databases.md` instead of restating the store list.

## Alternatives considered

N/A: docs-only single-file change; keeping the duplicated inventory would reproduce the drift the Plan reports.

## Implementation
### Target file
`docs/41_db/db_01_architecture_and_schema-overview-and-config.md`

### Procedure

1. Add the one-sentence canonical-responsibility statement for the separation rationale, `DbConfig`, `SQLiteHelper`, and connection behavior.
2. Replace the per-store inventory detail at line 34 (the store list with purposes) with a link to `docs/41_db/db_08_active_databases.md`, and qualify the count statement with the scoped term.
3. Remove the identity-stamp value from line 36, leaving the link to the canonical inventory for the value, and qualify the `mcp_dedup.sqlite` description with the operational-status and reconciliation-evidence attributes.
4. Keep the separation rationale sentence (access patterns and WAL contention), which is this document's own concern.

### Method

- Documentation-only change; no code, schema, or configuration reference is removed, so `tools/check_docs_consistency.py --domain db` continues to cross-check the same config keys.
- The import-boundary paragraph and the schema-validation paragraph are not edited; `tools/check_db_separation.py` must still pass.

### Details

- Config-key names (`rag_db_path`, `session_db_path`, `workflow_db_path`, `db_path`) remain in place where this document states them; only the inventory purposes are delegated.

## Compatibility considerations

N/A: no test asserts this document's wording; `tests/db/test_schema_validation_per_database.py` is run unchanged.

## Security considerations

N/A: no runtime, permission, or data-handling behavior changes.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/check_docs_structure.py docs/41_db/db_01_architecture_and_schema-overview-and-config.md` — no findings; internal links resolve.
- `uv run python tools/check_docs_consistency.py --domain db` — no claim conflict against `scripts/` and config.
- `uv run python tools/check_docs_content_policy.py --strict`, `uv run python tools/check_docs_quality.py`, `uv run python tools/check_metadata_field_policy.py` — no findings.
- `uv run python tools/run_validation_gates.py` and `uv run python tools/run_validation_gates.py drift` — pass.
- `uv run pytest tests/db/test_schema_validation_per_database.py` — pass unchanged.

## Completion criteria

- The document carries its own responsibility statement and reaches the shared facts by link (`AC-003`).
- No five-attribute detail and no identity-stamp value remains in this document (`AC-004`, `AC-006`).
- Its count statement names its scope (`AC-005`), and the `mcp_dedup.sqlite` description carries the status and evidence qualification (`AC-006`).
- The stale `PRAGMA user_version = 1` claim no longer appears in the repository.

## Out of Scope

- Editing `docs/40_shared/shared_02_03_types_and_protocols-reference.md` line 19, which the Plan records as an implementation-time decision; any code change; new tests; the Agent persistence refocus (`dbdocs002`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Pending | — | — | |
| 2 | Run the documentation checkers named in the Validation plan (`rules/tool-gates.md`) | Pending | — | — | |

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
- **Requirement ID**: `REQ-001` (single maintained inventory), `REQ-003` (responsibility statement), `REQ-004` (duplicate detail reduced to links), `REQ-005` (scoped counts), `REQ-006` (role term), `REQ-010` (existing gates only)
- **Source issue**: `issues/done/20261201-173301_dbdocs001_db-canonical-responsibility-model.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261201-192410_dbdocs001_db-canonical-responsibility-model.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-223956
- **Related target files**: `docs/41_db/db_01_architecture_and_schema-overview-and-config.md`
