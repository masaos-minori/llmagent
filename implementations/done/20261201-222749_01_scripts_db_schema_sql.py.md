# Canonical Session DDL for Episodic Events and Relations

## Goal

Define the canonical Session DDL in `scripts/db/schema_sql.py`: the event table, the relation
table, required FTS, optional Vector, their constraints and index families, and UTC defaults
(`REQ-001`), while every legacy DDL item stays declared.

## Scope
**Release unit**: Canonical schema with its inventories

- Only the Session DDL builder changes: `build_session_schema_sql`.
- The inventories that read the DDL (`tools/check_db_separation.py`, `deploy/init_db.sh`) are
  separate rows of the same release unit.

## Assumptions

- The shape is additive: `memories`, `memories_fts`, `memories_vec`, `memory_links`, the
  `semantic` CHECK alternative, and `pinned` remain declared, so
  `tests/tools/test_legacy_memory_surface_inventory.py` passes unchanged.
- The exact canonical column set, index names, tokenizer rules, and the canonical FTS and Vector
  table names are not invented here (`UNK-01`, `UNK-05`); this row implements only the constraint
  and index families the Plan names.
- The shape fingerprint is derived from this DDL, so a persisted Session DB that deviates is
  refused by `scripts/db/create_schema.py`, not migrated.
- Maintainer decision (2026-12-02): Supersedes this document's open `UNK-01` and `UNK-05`: the decided values are the canonical column set (event_id, event_type, resolution_state, repository, branch, session_id, turn_id, tool_call_id, content, summary, entities, recurrence, importance, event_time, created_at, updated_at), index names `idx_episodic_events_<column>`, enum spellings unresolved/resolved/verified and duplicate_of/resolution_of/evidence_of, the FTS5 default `unicode61` tokenizer, and the table names `episodic_events_fts` (new) and `episodic_events_vec` (new).

## Design decisions

- The canonical relation table is named `episodic_relations` (new); `memory_links` stays a legacy
  artifact, so no rename happens.
- FTS is required and Vector is optional: the FTS entry is always part of the canonical shape, the
  Vector entry stays conditional on `dims` as it is today.
- UTC default for observation time is expressed inside the DDL so the stored value does not depend
  on the caller's local time.

## Alternatives considered

- Rename `memory_links` into the canonical relation table: rejected, because that is an in-place
  migration the Issue forbids and it breaks the fence enumeration.
- Define the canonical event table in a separate module: rejected, `scripts/db/create_schema.py`
  reads this module as the single DDL source.

## Implementation
### Target file
`scripts/db/schema_sql.py`

### Procedure
- In `build_session_schema_sql`, add the canonical event table `episodic_events` (new) and the
  canonical relation table `episodic_relations` (new).
- Add the required FTS entry over the canonical event table and the optional Vector entry.
- Add the constraint families named by `REQ-001`: event type, resolution state, importance range.
- Add the index families named by `REQ-001`: repository, branch, event type, observation time, and
  source session, turn, tool call.
- Leave every legacy DDL string byte-for-byte unchanged, including the exact spacing of the `pinned`
  column line that the fence test pins.

### Method
- Append the canonical statements after the legacy block rather than editing the legacy statements,
  so the fence enumeration still resolves.
- Keep the existing `IF NOT EXISTS` style; drift handling stays in `scripts/db/create_schema.py`.

### Details
- The event table carries the event type, resolution state, importance range, and session, turn, and
  tool-call provenance columns. Step 3a finding, corrected 2026-12-02: the Plan's `Design` sentence
  attributes those columns to `episodic_relations`; the maintainer decision assigns them to the event
  table, so the relation table stays `source_event_id`, `target_event_id`, `relation_type`, and
  `created_at` with the pair as its primary key, and references the canonical event table with
  `ON DELETE CASCADE`, matching the key behavior the legacy `memory_links` already has.
- Index names are recorded by the amem009 Agent-spec pass (`UNK-01`); until then stay inside the
  families the Plan names and do not rename an existing index.
- Canonical FTS and Vector table names stay as `UNK-05`; the DDL text uses the names the Agent spec
  records, and this document does not fix a value.

### Companion test files
- `tests/db/test_schema_validation_per_database.py`
  - Procedure: add the canonical session entry patches for the event, relation, FTS, and Vector
    tables, keeping the existing `CHECK(memory_type IN ('semantic','episodic'))` snippet test.
  - Validation: `uv run pytest tests/db/test_schema_validation_per_database.py`, which asserts the
    canonical shape is accepted and the drift matrix still refuses the mutated entries.

## Compatibility considerations

- `scripts/db/create_schema.py` and `tools/check_db_separation.py` read the DDL text, so the
  inventories must land in the same commit as this row.
- The fingerprint comparison is an exact match, so any added table must also be listed in the
  expected inventory before deployment runs.

## Security considerations

- No trust-boundary change: the DDL declares constraints only. Importance range and event type
  constraints are the enforcement point for values validated in `scripts/agent/memory/models.py`.

## Rollback considerations

- Revert the commit; the canonical tables are additive, so no legacy statement has to be restored.

## Validation plan

- `uv run pytest tests/db/test_create_schema.py tests/db/test_schema_validation_per_database.py`
- `uv run python tools/check_db_separation.py`
- `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py`
- Expected: canonical shape asserted; legacy items still present; fence test passes.

## Completion criteria

- The canonical event, relation, FTS, and Vector statements exist in the Session DDL with the
  constraint and index families `REQ-001` names.
- The fence test and the DDL fixture tests pass with both the legacy and canonical items declared.

## Out of Scope

- Removing any legacy DDL item (amem008 cutover).
- Retention policy (amem005), documentation of the canonical shape (amem009), and the final
  validation gate (amem010).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the canonical DDL statements and index families | Completed | 20261202-072048 | 20261202-073736 | Files: scripts/db/schema_sql.py, tests/db/test_schema_validation_per_database.py Step 3b: relation-table column reading corrected per maintainer decision 2026-12-02 |
| 2 | Update the companion test fixtures per Validation plan | Completed | 20261202-073736 | 20261202-073736 | companion test additions (canonical shape assertions + three canonical drift cases); targeted tests 118 passed + fence repo_scan test passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261202-172541 | 20261202-172541 | Unit A end-of-unit run (20261202-082115): full suite 35 failed / 17372 passed / 4 skipped; the 34 test_memory_retriever.py failures are the recorded allowed red state owned by row 47, the single other failure is the recorded flaky lease-heartbeat case that passes in isolation. diff-cover gate passes at 95%. Gates pass, with the 2 recorded mypy errors in scripts/agent/commands/memory_data_ops.py owned by the amem008 cutover. |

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
- **Requirement ID**: `REQ-001` (canonical Session DDL for Episodic events and relations)
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261201-211818_amem003_episodic-core-recovery.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261201-222749
- **Related target files**: `scripts/db/schema_sql.py`, `tests/db/test_schema_validation_per_database.py`
