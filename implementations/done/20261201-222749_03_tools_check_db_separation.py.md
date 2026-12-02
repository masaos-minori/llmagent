# Add the Canonical Session Tables to the Table-Ownership Inventory

## Goal

Add the canonical Session Memory tables to the table-ownership inventory that the ADR-008 gate reads,
so the inventory names the canonical shape while the legacy entries stay (`REQ-003`, keep every
inventory aligned with the canonical shape).

## Scope
**Release unit**: Canonical schema with its inventories

- Only the `TABLE_OWNERSHIP` inventory in `tools/check_db_separation.py` changes.
- The DDL source (`scripts/db/schema_sql.py`) and the deploy expectation (`deploy/init_db.sh`) are
  separate rows of the same release unit.

## Assumptions

- The canonical table names are not fixed by this Plan (`UNK-05`); the inventory entries are added with
  the names the Agent spec records, and this document does not invent one.
- `tests/tools/test_legacy_memory_surface_inventory.py` lists this tool as a legacy-token owner, so the
  legacy entries stay in the inventory and the fence passes without modification of the fence test.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-05`: the canonical FTS and Vector table names are `episodic_events_fts` and `episodic_events_vec`.

## Design decisions

- The canonical tables are added to the `session` ownership set; no table is moved between domains, so
  the cross-store access rule stays untouched.
- The inventory grows by entry, not by restructuring the comparison, so the tool's existing exact-set
  behavior is preserved.

## Alternatives considered

- Derive the ownership set from the DDL text instead of listing it: rejected, the tool compares a
  declared ownership set, and deriving it would change what the gate asserts.

## Implementation
### Target file
`tools/check_db_separation.py`

### Procedure
- Add the canonical Session table names to the `session` entry of `TABLE_OWNERSHIP`.
- Add `episodic_events_vec` to the `session` entry of `VEC_TABLES` (Step 3a finding, 2026-12-02: the
  canonical Vector table is a vec0 table, so the sqlite-vec scope row of `rules/tool-gates.md` requires it
  here too; the procedure listed only `TABLE_OWNERSHIP`).
- Keep the existing entries (`memories`, `memories_fts`, `memories_vec`, `memory_links`) in the same set.

### Method
- One inventory edit; no new check or report path, so the tool's exit behavior is unchanged.

### Details
- The set comparison is exact, so an added table must also appear in the DDL and in the deploy
  expectation in the same unit; otherwise the gate reports the table as unowned.
- `tools/TOOL_DESCRIPTIONS.md` is not affected: no tool is added or removed.

### Companion test files
- N/A: this row has no test row; the gate itself is verified by running the tool.

## Compatibility considerations

- Land in the same commit as `scripts/db/schema_sql.py` and `deploy/init_db.sh`, per the Plan's release
  unit; a DDL-only commit fails the CI gate.
- `tools/` is not rsynced by `deploy.sh`, so deployment of this change is a separate operator step.

## Security considerations

- N/A: an inventory of table ownership, no trust-boundary change.

## Rollback considerations

- N/A: revert the commit; the inventory is a declared set with no persisted state.

## Validation plan

- `uv run python tools/check_db_separation.py`
- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- Expected: the inventory matches the canonical shape; the fence test still passes.

## Completion criteria

- The `session` ownership set names the canonical tables and still names the legacy tables, and the tool
  exits 0 against a database built from the canonical DDL.

## Out of Scope

- The final validation gate and the invariant matrix record (amem010); legacy removal (amem008).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical entries to the `session` ownership set | Completed | 20261202-073923 | 20261202-073923 | Files: tools/check_db_separation.py (TABLE_OWNERSHIP session set + VEC_TABLES session set; VEC_TABLES added by Step 3b correction) |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-172541 | 20261202-172541 | check_db_separation: No violations found; tests/tools/test_check_db_separation.py 22 passed + fence test 10 passed. Unit A end-of-unit run: 35 failed / 17372 passed / 4 skipped, diff-cover 95% (allowed red attributed to row 47 and the recorded flaky case). Gates pass. |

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
- **Requirement ID**: `REQ-003` (keep the Session Memory inventories aligned with the canonical shape)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `tools/check_db_separation.py`
