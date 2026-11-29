# Implementation Procedure — scripts/mcp_servers/mdq/db_schema.py

## Goal

Read the canonical mdq shape from the shared module so the same text is both the create-path DDL
and the identity source, and expose `mdq_schema_id` (new) through this module (REQ-003, REQ-001).

## Scope
**Release unit**: N/A: not part of a release unit (the Plan lists no release units)

Requirements: REQ-003 (canonical identity from the single DDL source), REQ-001 (definition
comparison). Acceptance criterion: AC-2.

## Assumptions
- Full form: this row moves the canonical DDL text out of the mdq layer, which changes the module's
  persistence and import contract.
- The mdqmcp004 plan executes first (Plan dependency bullet), so the DDL constants this row moves
  already carry the renamed `documents` columns and the new `chunks` columns.
- The DDL text and the hash live in `scripts/shared/mdq_schema.py` (new) (Plan row 19); this
  document does not define that module's contents.
- `tests/mcp_servers/mdq/test_db_schema.py` is a Plan row with its own document (row 14), so it is
  not a companion here.

## Design decisions
- No DDL literal stays in this file: the module imports the shared text and passes it to
  `assert_matches`, so the create path and the fingerprint input cannot drift apart.
- The identity value is computed by the shared module and only read here, which keeps `shared` a
  leaf under the `shared-is-leaf` contract.

## Alternatives considered
- Keep the DDL constants here and let the snapshot builder read them: rejected, because
  `.importlinter` (lines 20-28) forbids `shared` importing `mcp_servers`.

## Implementation
### Target file
`scripts/mcp_servers/mdq/db_schema.py`

### Procedure
- Replace the five DDL constants (`_DOCUMENTS_DDL` line 26, `_CHUNKS_DDL` line 38,
  `_CHUNKS_FTS_DDL` line 62, `_FTS_SYNC_TRIGGERS_DDL` line 74, `_INDEX_STATE_DDL` line 98 — the
  pre-implementation file; none of them remains after this row) with the shared module's text:
  `from shared.mdq_schema import MDQ_CANONICAL_DDL, mdq_schema_id (new)`, now at line 23.
- Keep `create_production_tables()` (line 36) as the create-and-validate entry point; the
  `assert_matches` call at line 56 passes the shared text instead of the locally joined string.

### Method
- The create branch (line 52) executes the shared statements in the order the shared module declares
  them, so a fresh database is built from the same text the fingerprint compares.
- The module-level docstring (lines 6-10) is updated to say the canonical shape is owned by the
  shared module.

### Details
- Statement order stays documents, chunks, chunks_fts, the three triggers, index_state, so the
  existing read-path `SELECT` shapes and the trigger bodies are unaffected.
- The refusal label `mdq.sqlite` is unchanged (line 56).
- `_CREATE_STATEMENTS` (line 33) stays as the single-source name, assigned from
  `MDQ_CREATE_STATEMENTS`: the Plan row keeps that name, and
  `tests/db/test_schema_validation_per_database.py:41` imports it. It is an alias, not a DDL literal.
- `mdq_schema_id` is re-exported through `__all__` (line 28) so the import is used and ruff F401 does
  not fire on a read-only re-export.

## Compatibility considerations
- `tests/mcp_servers/mdq/test_db_schema.py` pins the table names (lines 41, 82) and the mismatch
  message (line 129); the shape is unchanged, so those assertions keep passing.
- `tests/mcp_servers/mdq/test_mdq_schema_migration.py:19` imported `_CHUNKS_DDL` and `_DOCUMENTS_DDL`
  from this module to build its fixture. With the literals gone it imports the same constants from
  `scripts/shared/mdq_schema.py`, which keeps the fixture tied to the single source. Blast radius
  measured before the change: 2 files, 4 references per constant (`rules/toolchain.md` impact-radius
  check).
- `tests/db/test_schema_validation_per_database.py:41` imports `_CREATE_STATEMENTS` and builds the
  canonical text at line 151; the alias keeps that import working.
- `deploy/init_db.sh` has no mdq gate; the identity is new published metadata only.

## Security considerations
- N/A: no path, permission, or secret handling changes; the published identity is a hash.

## Rollback considerations
- Reverting the import restores the local constants; a database built from the shared text matches
  the same shape, so no recreation is required by this row alone.

## Validation plan
- `uv run pytest tests/mcp_servers/mdq/test_mdq_schema_identity.py tests/mcp_servers/mdq/test_db_schema.py`
- `uv run lint-imports` — `shared-is-leaf` stays KEPT.
- `uv run python tools/run_validation_gates.py`, then `uv run pytest`.

## Completion criteria
- The file contains no DDL literal and imports the shared canonical text.
- The identity value this module exposes changes only when the canonical shape changes (AC-2).

## Out of Scope
- The shared module itself (Plan row 19); the FTS5 comparison (row 2); readiness and the health
  publication (row 4).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-124002 | 20261129-124002 | Phase 3 Implemented as written. The five DDL literals are gone; the module imports `MDQ_CANONICAL_DDL`, `MDQ_CREATE_STATEMENTS`, `mdq_schema_id` from `scripts/shared/mdq_schema.py` (row 19) and `assert_matches` now receives `MDQ_CANONICAL_DDL` directly. Deviation recorded in Details: `_CREATE_STATEMENTS` is kept as an alias of `MDQ_CREATE_STATEMENTS` (line 33) because the Plan row keeps that name and `tests/db/test_schema_validation_per_database.py:41` imports it. `mdq_schema_id` is re-exported through `__all__` (line 28) so the read-only re-export does not trip ruff F401. Citation corrections applied to the pre-implementation file (38/62/74/98, create_production_tables 116, assert_matches 136-138, label 137) and to the post-implementation file (import 23, alias 33, create loop 52, assert_matches 56, docstring 6-10). |
| 2 | Add or update tests per Validation plan | N/A | — | — | Covered by Plan rows 8 and 14 N/A: no test change by this member. The identity pins are plan row 8 and the shape pins are plan row 14. Existing pins pass unchanged: tests/mcp_servers/mdq/test_db_schema.py + tests/db/test_schema_validation_per_database.py + tests/mcp_servers/mdq/test_mdq_schema_migration.py = 58 passed. The import fix in `tests/mcp_servers/mdq/test_mdq_schema_migration.py:19` is the only test change, required because the constants this row removes were its fixture source (not listed in this document's Compatibility section before implementation). |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-124002 | 20261129-124002 | `uv run lint-imports` included Fast gates pass (ruff format and check, module size, docstrings, test taxonomy, bandit, run_validation_gates); mypy clean; `lint-imports` keeps shared-is-leaf KEPT. Targeted run 58 passed, and tests/mcp_servers/mdq tests/shared was 2300 passed before this row's test import fix. Impact radius measured before the change: 4 references per removed constant across 2 files. |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261129-124002 | 20261129-124002 | `docs/22_mcp/mcp_04_04_mdq.md` (row 15) N/A: docs task-scope mapping handled by the plan's doc procedure (row 15, `docs/22_mcp/mcp_04_04_mdq.md`). The module docstring line 12 records the dependency direction `db_schema → models, shared`. |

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
- **Requirement ID**: REQ-003 (canonical identity from the single DDL source), REQ-001
  (definition comparison)
- **Source issue**: `issues/20261119-142128_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261127-172305_mdqmcp006_mdq-fts5-schema-identity.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261128-003946
- **Related target files**: `scripts/mcp_servers/mdq/db_schema.py`