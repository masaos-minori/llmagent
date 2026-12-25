## Goal
- Fetching, listing and cascade-deleting by `session_id` use an index on `messages`, and an existing session database gets it without losing any data.

## Priority
Medium

## Scope
- **In-Scope**: the `(session_id, message_id)` index in the canonical session DDL; the operator step for existing databases, its hint in the deploy gate, and documentation; regression tests.
- **Out-of-Scope**: column definitions, other tables, query rewrites, the fingerprint comparison, and any automatic migration.
- **Dependencies**: `N/A: none`. The ddlcheck001 Issue also concerns schema definitions; no ordering is required.

## Background
`messages` declares no index besides its integer primary key. The session schema is accepted by an exact shape fingerprint that includes indexes, and ADR-020 DD-09 prescribes archive-and-recreate for a mismatch.

## Problem
Fetching one session and the cascade delete scan the whole `messages` table, so the cost grows with the history of all sessions.

## Reason for Change
The table only grows.

## Implementation Intent
Add the index to the canonical DDL. For existing files, document one operator-run `CREATE INDEX` statement instead of the destructive recreate path.

## Requirements
- `REQ-001`: the canonical session DDL MUST declare `idx_messages_session` on `messages(session_id, message_id)`.
- `REQ-002`: an existing session database MUST be brought to the accepted shape by one non-destructive operator statement; the software MUST NOT run it.
- `REQ-003`: the deploy gate's refusal MUST tell the operator that statement, so that the generic archive-and-recreate advice is not followed for this difference.
- `REQ-004`: the ADR and the DB documentation MUST record the exception to archive-and-recreate and its effect on older backups.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify `_SESSION_SCHEMA_TEMPLATE`: add the index after the `messages` table. | No index covers `session_id`. | `REQ-001` / `AC-1` | `scripts/db/schema_sql.py:104` `messages`; `:123` only `idx_session_diagnostics_session` (checked in Step 2) | `tests/db/test_session_messages_index.py`, `tests/db/test_schema_validation_per_database.py` | Verified |
| `tests/db/test_session_messages_index.py` | Create tests for the query plans and for the old-shape database before and after the statement. | No test covers the access path or the upgrade. | `REQ-001`, `REQ-002` / `AC-1`, `AC-2` | `rg -n "idx_messages" tests` finds nothing (checked in Step 3) | itself | Verified |
| `deploy/init_db.sh` | Modify the schema-gate FATAL block: add the index statement for session.sqlite. | The block tells the operator to remove the database and recreate it. | `REQ-003` / `AC-3` | `deploy/init_db.sh` text `Database schema does not match the current schema (workflow/rag/session)` (checked in Step 3) | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `tests/deploy/test_init_db_schema_gate.py` | Modify: add the case of a session database that lacks only this index. | The new hint needs a pin, and the statement must satisfy the real gate. | `REQ-002`, `REQ-003` / `AC-3` | `tests/deploy/test_init_db_schema_gate.py:57` `_FINGERPRINT_FATAL` (checked in Step 3) | itself | Verified |
| `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | Modify DD-09 and the matrix cell: record the additive-index exception. | DD-09 says a refused file is recreated and no migration exists. | `REQ-004` / `AC-4` | `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md:88` `DD-09` (checked in Step 2) | `N/A: documentation gates` | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify sections 8, 8e and 9: add the operator step and the backup note. | They state that every shape change requires recreation. | `REQ-004` / `AC-4` | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md:104` `## 9. Schema Evolution` (checked in Step 2) | `N/A: documentation gates` | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify the schema-mismatch paragraph and name the index. | It tells the operator to recreate for any mismatch. | `REQ-004` / `AC-4` | `docs/23_agent/agent_09_01_data-layer-session-db.md:61` `archived and recreated (ADR-020 DD-09)` (checked in Step 3) | `N/A: documentation gates` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/schema_fingerprint.py` | `_indexes` puts index name and columns into the fingerprint. | `REQ-001`, `REQ-002` |
| `scripts/db/create_schema.py` | `_refuse_existing_drift` refuses before any DDL runs, so `IF NOT EXISTS` never reaches an old file. | `REQ-002` |
| `scripts/db/session_consistency.py` | `_check_schema_fingerprint` is used by recovery verification, so old-shape backups are refused. | `REQ-004` |
| `tests/db/test_create_schema.py` | Its hand-written session DDL is a fixture, not compared with the canonical shape. | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): on a database created from the canonical DDL, the plans for the session fetch, the `MAX(message_id)` read and the cascade delete use `idx_messages_session`.
- `AC-2` (`REQ-002`): a database of the previous shape is refused; after the statement it matches, with every row still present.
- `AC-3` (`REQ-003`): the deploy gate output for such a database contains the statement, and the gate passes after it is applied.
- `AC-4` (`REQ-004`): the ADR and both pages describe the exception, and the documentation gates pass.

## Tests
- `tests/db/test_session_messages_index.py` (`REQ-001`, `REQ-002`): `EXPLAIN QUERY PLAN` for fetch and cascade; refusal of the old shape; row counts and acceptance after the statement.
- `tests/deploy/test_init_db_schema_gate.py` (`REQ-002`, `REQ-003`): old-shape session database, hint in stderr, pass after applying the statement printed by the script.

## Documentation Impact
Update ADR-020, `db_03` and `agent_09_01` (`REQ-004`). The deployment note is the gate hint plus the `db_03` step.

## Assumptions
- Decision D-1 (the Issue's open question): existing databases get the index from a documented statement run by the operator with the services stopped: `sqlite3 /opt/llm/db/session.sqlite "CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, message_id);"`. Rejected: archive-and-recreate (destroys conversation history and Episodic Memory); automatic creation at startup (breaks the no-automatic-migration rule); letting the fingerprint ignore missing indexes (weakens the gate for every store).
- Decision D-2: this is recorded as a narrow exception to ADR-020 DD-09, limited to an added non-unique index that changes no table, column, constraint or row. Uniqueness is excluded because a unique index can fail on existing rows.
- Decision D-3: the index includes `message_id` as the Issue asks, although `message_id` is the rowid.
- Decision D-4: the agent does not check the session shape at startup, so an existing database keeps working without the index. The deploy gate and recovery verification refuse it until the step is applied.
- Backups taken before the step have the old shape. The documentation tells the operator to take a new backup after the step, and that the same statement may be run on a copy of an older backup before it is used.
- Overlap judgment: the cmdrm001 command-removal Plan also targets the session data-layer page. Compatible: it is completed and in HEAD.
- Overlap judgment: the sess006 purge-rule Plan also targets that page, in the retention section. Compatible: either order.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| — | None | — | — | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify | High: moves the session fingerprint for every existing database | 8 | High (97% single author) | not applicable (rsynced) |
| `tests/db/test_session_messages_index.py` | Create | Low: test only | N/A (new) | N/A (new) | not applicable (rsynced) |
| `deploy/init_db.sh` | Modify | Low: message text | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Low: test only | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | Modify | Low: documentation | 3 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Low: documentation | 12 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Low: documentation | 14 | High (100% single author) | not applicable (rsynced) |

## Design
Path B: schema change.

Verification (throwaway database from the canonical DDL):
- Before: the session fetch plans `SCAN messages`; the cascade delete also scans `messages`. The `message_id > ?` reads use the primary key and do not filter by index. Confirmed.
- With the index: fetch, `MAX`, range delete, list join and cascade all search `idx_messages_session`; rows are unchanged and the fingerprint matches.
- The Issue names `create_schema.py` and `schema_fingerprint.py`; neither changes.
- Test fallout: a scratch copy of the repository with the index added gave no failure attributable to it (10 failures: 3 pre-existing in `test_tool_runner.py`; 7 lifecycle tests that pass in the real tree and fail only from the scratch location).

Persisted-schema checklist (`rules/persisted-schema-change.md`):
1. Only `session.sqlite` canonical DDL changes (`rg "messages" scripts/` shows no other DDL).
2. The fingerprint moves; existing files are refused by the gate and recovery verification; handled by D-1.
3. No table rebuild, no foreign-key cascade risk.
4. No new column.
5. The canonical DDL stays the only source of shape; the documented statement is pinned against it by tests.
6. Pinning tests: none failed in the scratch run.
7. No value changes meaning.

## Implementation steps
1. **Phase 1: Schema**
   - [ ] Add the index in `scripts/db/schema_sql.py` (`REQ-001`).
   - [ ] Create `tests/db/test_session_messages_index.py` (`REQ-001`, `REQ-002`).
2. **Phase 2: Deploy gate**
   - [ ] Add the hint in `deploy/init_db.sh` and its case in `tests/deploy/test_init_db_schema_gate.py` (`REQ-002`, `REQ-003`).
3. **Phase 3: Documentation and verification**
   - [ ] Update `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` and `docs/23_agent/agent_09_01_data-layer-session-db.md` (`REQ-004`).
   - [ ] Run ruff, mypy, shellcheck if available, the DB and deploy tests, and `tools/run_validation_gates.py`.
   - [ ] Hand off deployment to `skills/deploy/SKILL.md`: commit and push first; on the existing install stop the services, run the statement of D-1, run `bash deploy/init_db.sh`, then take a backup. Deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `tests/db/test_session_messages_index.py` | Integration | `uv run pytest tests/db/test_session_messages_index.py -q` | Pass; fails without the index | File absent; scratch run planned `SCAN messages` |
| `tests/deploy/test_init_db_schema_gate.py` | Integration | `uv run pytest tests/deploy/test_init_db_schema_gate.py -q` | Pass | Passed within the scratch-copy full run |
| `tests/` | Unit and integration | `uv run pytest tests -n logical -q -m "not integration and not production_paths_allowed and not repo_scan"` | No new failure | Scratch copy with the index: 20492 passed, 10 failed (see Design), 1 skipped |
| changed lines | Coverage | `rules/toolchain.md` section 7 | At least 90% of changed lines | Not run: no `scripts/` diff at plan time |
| documentation | Gates | `uv run python tools/run_validation_gates.py` | Pass | Not run: no change yet |

## Risks
- **Risk**: an operator follows the generic refusal message and recreates the database, losing history and memory. → **Mitigation**: the gate hint (`REQ-003`) and the documentation; the step precedes `init_db.sh` in the deploy hand-off.
- **Risk**: pre-change backups are refused as restore sources. → **Mitigation**: D-1 backup note; new backup right after the step.
- **Risk**: index creation locks the database. → **Mitigation**: run with the services stopped.
- **Risk**: the exception is read as permission for other in-place changes. → **Mitigation**: D-2 limits it to added non-unique indexes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Schema | In Progress | — | — |  |
| 2 | Deploy gate | In Progress | — | — |  |
| 3 | Documentation and verification | In Progress | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261225-120401_01_scripts_db_schema_sql.py.md | 1 | Procedure | Pending | — | — |
| implementations/20261225-120401_03_deploy_init_db.sh.md | 2 | Procedure | Pending | — | — |
| implementations/20261225-120401_05_docs_10_adr_adr_02_05_020_db-sqlite-store-recovery.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-120401_06_docs_41_db_db_03_architecture_and_schema-migration-and-scaling.md.md | 3 | Procedure | Pending | — | — |
| implementations/20261225-120401_07_docs_23_agent_agent_09_01_data-layer-session-db.md.md | 3 | Procedure | Pending | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-211810_sess005_messages-session-index.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261225-092826
- **Evidence revision**: 76528f25faaa4ff17f49453053cbcb788ef21336
- **Related target files**: `scripts/db/schema_sql.py`, `tests/db/test_session_messages_index.py`, `deploy/init_db.sh`, `tests/deploy/test_init_db_schema_gate.py`, `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/db/schema_sql.py` | 1 | AC-1 | `tests/db/test_session_messages_index.py`, `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-001 | Required Changes | `tests/db/test_session_messages_index.py` | 1 | AC-1, AC-2 | `tests/db/test_session_messages_index.py` | Explicit in issue |
| REQ-002 | Unresolved Questions; Constraints | `tests/db/test_session_messages_index.py` | 1 | AC-1, AC-2 | `tests/db/test_session_messages_index.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria; deploy gate message | `deploy/init_db.sh` | 2 | AC-3 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-002 | Unresolved Questions; Constraints | `tests/deploy/test_init_db_schema_gate.py` | 2 | AC-3 | `tests/deploy/test_init_db_schema_gate.py` | Derived from confirmed evidence |
| REQ-003 | Acceptance Criteria; deploy gate message | `tests/deploy/test_init_db_schema_gate.py` | 2 | AC-3 | `tests/deploy/test_init_db_schema_gate.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `docs/10_adr/adr_02_05_020_db-sqlite-store-recovery.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Confirmed by repository evidence |
| REQ-004 | Documentation Impact | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 3 | AC-4 | `tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261225-120401 -->
