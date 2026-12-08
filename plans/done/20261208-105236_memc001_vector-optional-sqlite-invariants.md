## Goal
- Make Episodic Vector storage an explicitly owned optional capability of `session.sqlite` through a dedicated `session_vector_enabled` setting (default `true`), keep FTS5, canonical events and verified-backup recovery required in both modes, and give ADR-008 INV-20, INV-21 and INV-22 executed test evidence or an accurate Partial / Not verified statement.

## Priority
High

## Scope
- **In-Scope**: the `session_vector_enabled` setting and its strict parsing; vector-disabled session DDL and fingerprint; conditional sqlite-vec loading for the `session` target; mode-aware consistency check, retention, event write, recovery verification and recovery drill; the deploy fingerprint gate; tests for both modes; INV-20/21/22 tests; ADR-008 evidence and the vector schema-mode decision record.
- **Out-of-Scope**: RAG DB schema and extension loading (`sqlite_vec_so` stays required by `build_db_config()`); retrieval, dedup, embedding validation and legacy API removal; curated Memory design pages; ADR Index regeneration (handed to the documentation gate work); wiring the Memory services into the Agent runtime; creating `memory_services.py` or `retention_scheduler.py`; closing SHARED-003 / SHARED-004 in the ledger.
- **Dependencies**: none for the Issue. The owner decision on the schema mode is recorded (2026-12-08: dedicated `[db]`-level `session_vector_enabled`, default `true`, independent of `memory_embed_enabled`). Blocks the embedding/dedup contract Plan (memc002), the design-reconcile Plan (memc005) and the documentation-gate Plan (memc006).

## Background
ADR-008 DD-09 and DD-24 (approved 2026-11-24) approve loading sqlite-vec into `session.sqlite` only while Episodic Vector support is enabled, but `scripts/db/helper.py` loads it unconditionally for `rag` and `session` and `SHARED-003` keeps the enablement switch open. Verified 2026-12-08: DDL, consistency, retention, write path, recovery verification and drill all assume `episodic_events_vec` exists. INV-20 is Not verified; INV-21 and INV-22 are Partial in the ADR.

## Problem
A session DB cannot be created, opened, retained or recovered without sqlite-vec and a vector table, although Vector is optional derived functionality. A runtime embedding outage is not a schema mode, and no switch exists for a vector-disabled mode. Three invariants lack executed test evidence.

## Reason for Change
The session DB is the only persistent Agent memory store (INV-21). A lifecycle that cannot open or recover without sqlite-vec is a startup-reliability and data-integrity risk, and this Plan is the dependency root of the other three Memory Plans.

## Implementation Intent
Add one typed boolean to `DbConfig`, derive the session DDL (and therefore the fingerprint) from it, make the `session` helper default and every vector touch point read the same value, and treat a mode mismatch as the existing fail-closed fingerprint refusal resolved by operator Archive/Recreate. No migration, no automatic mode switch. Then add real tests for both modes and for INV-20 to INV-22.

## Requirements
- `REQ-001`: Add `session_vector_enabled: bool = True` to `DbConfig`, parsed strictly by `build_db_config()` and set explicitly in `config/agent.toml`; independent of `memory_embed_enabled`.
- `REQ-002`: Build the session DDL from the mode: vector-enabled DDL is byte-identical to today's; vector-disabled DDL omits `episodic_events_vec`. Schema creation and the deploy fingerprint gate use the mode; a database of the other mode is refused fail-closed.
- `REQ-003`: The `session` helper loads sqlite-vec only when the mode is enabled; the `rag` target and explicit-path helpers are unchanged; the static vec-scope check follows the new rule.
- `REQ-004`: Session consistency, Episodic retention, canonical event write, recovery verification and the recovery drill are mode-aware: no vector query, delete or insert runs in the disabled mode, and FTS, canonical events and relations stay required.
- `REQ-005`: Add tests for both modes: schema creation and fingerprint, helper connection, consistency, retention, write, backup restore, rollback and drill; a vector-disabled DB works FTS-only without sqlite-vec; both modes reject an incompatible schema and an invalid backup.
- `REQ-006`: Add executed evidence for ADR-008 INV-20 (Repository Context creates no DB rows or files; a snapshot with secret material is rejected), INV-21 (Episodic tables only in `session.sqlite`; recovery only from a verified SQLite backup) and INV-22 (no memory JSONL path; docs-side coverage), or keep the Partial / Not verified statement accurate.
- `REQ-007`: Update ADR-008 verification evidence and the vector schema-mode decision record from executed results only; document the new key in the configuration and database pages; hand the ADR Index regeneration to the documentation-gate Plan.

## Implementation Target Files
**Freeze status**: Frozen (`issue-to-plan` Step 8 validation passed at 20261208: every row `Verified`,
paths audited by `finalize_plan.py`; see `rules/workflow-lifecycle.md` Implementation Target Files
Validation (Plan Freeze)).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/config.py` | Add `session_vector_enabled` field and strict bool parsing in `build_db_config()` | New typed setting is the single owner of the mode | REQ-001 / AC-001 | `scripts/db/config.py` DbConfig fields lines 33-42 and `build_db_config()` lines 202-228; `scripts/agent/production_config_validator.py` derives accepted keys from DbConfig fields so no validator edit is needed (checked in Step 3) | `tests/db/test_db_config.py` | Verified |
| `scripts/db/schema_sql.py` | Split the vec DDL fragment and add `vector_enabled` parameter to `build_session_schema_sql()` | Mode-specific DDL and fingerprint | REQ-002 / AC-002 | `scripts/db/schema_sql.py` lines 158-163 (`episodic_events_vec`) and 171-173 (`build_session_schema_sql(dims)`); consumers per `tools/scan_change_consumers.py`: `scripts/db/create_schema.py`, `scripts/db/recovery_drill.py`, `scripts/db/session_consistency.py`, `deploy/init_db.sh` (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `scripts/db/helper.py` | Make the `session` default `load_vec` follow the mode and expose a read-only `session_vector_enabled` property | sqlite-vec is loaded only where the table exists | REQ-003 / AC-003 | `scripts/db/helper.py` line 137 `self._default_load_vec = resolved in ("rag", "session")`, lines 122 and 425; 23961 B so under the 32768 B gate (checked in Step 3) | `tests/db/test_sqlite_helper.py` | Verified |
| `tools/check_db_separation.py` | Update the pinned `_default_load_vec` vec-scope pattern (lines 155 and 396) to the new rule | The static check pins the old literal and would fail | REQ-003 / AC-003 | `tools/check_db_separation.py` lines 155 and 396 and `tests/tools/test_check_db_separation.py` lines 304-344 pin the literal (checked in Step 3) | `tests/tools/test_check_db_separation.py` | Verified |
| `scripts/db/create_schema.py` | Pass the mode to `build_session_schema_sql()` in `create_session_schema()` | Schema creation and the drift refusal use the mode DDL | REQ-002 / AC-002 | `scripts/db/create_schema.py` lines 102-115 build the DDL and call `_refuse_existing_drift` (checked in Step 3) | `tests/db/test_create_schema.py` | Verified |
| `scripts/db/session_consistency.py` | Use the mode for the fingerprint (line 203) and skip the vector queries (lines 102, 109, 153) in the disabled mode | Consistency must not query a table that does not exist | REQ-004 / AC-004 | `scripts/db/session_consistency.py` lines 102, 109, 153, 190-204; report fields in `scripts/db/models.py` default to zero for vector counts (checked in Step 3) | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/episodic_retention.py` | Skip the `episodic_events_vec` delete (line 203) when the mode is disabled | Retention must run without the vector table | REQ-004 / AC-004 | `scripts/db/episodic_retention.py` line 203 deletes by `event_id`; the run receives a helper (checked in Step 3) | `tests/db/test_episodic_retention.py` | Verified |
| `scripts/db/recovery_verification.py` | Thread the mode into the restore verification; load sqlite-vec only when enabled | Restore verification loads sqlite-vec unconditionally (lines 195-213) from the done recovery work | REQ-004 / AC-004 | `scripts/db/recovery_verification.py` lines 195-213 and `implementations/done/20261115-075008_1_scripts_db_recovery_verification.py.md` (checked in Step 3) | `tests/db/test_db_recovery.py` | Verified |
| `scripts/db/recovery_drill.py` | Use the mode DDL (line 75) and pass the mode to the isolated helper (lines 96-128) | The drill copies must match the active mode | REQ-004 / AC-004 | `scripts/db/recovery_drill.py` lines 75, 96-128, 234, 385 (checked in Step 3) | `tests/db/test_recovery_drill.py` | Verified |
| `scripts/agent/memory/write_ops.py` | Skip the vector insert (lines 114-119) in the disabled mode; FTS-only event is still saved | Write path must not touch a missing table | REQ-004 / AC-004 | `scripts/agent/memory/write_ops.py` `_insert_event` lines 100-125; `scripts/agent/memory/ingestion.py` line 142 is the only caller (checked in Step 3) | `tests/agent/memory/test_memory_vec_session.py` | Verified |
| `config/agent.toml` | Add `session_vector_enabled = true` next to `sqlite_vec_so` (line 12) | Explicit, owner-visible setting | REQ-001 / AC-001 | `config/agent.toml` lines 5-14 hold the DB keys; `scripts/db/create_schema.py` line 150 and `scripts/agent/config_builders.py` line 215 read this file (checked in Step 3) | N/A: documentation or test row | Verified |
| `deploy/init_db.sh` | Build the session fingerprint target from the configured mode in the gate heredoc | The gate calls `build_session_schema_sql(dims)` with no mode (lines 67-78) | REQ-002 / AC-002 | `deploy/init_db.sh` lines 57-95 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_db_config.py` | Add tests for the new field default, strict bool parsing and rejection of a non-bool | Cover REQ-001 | REQ-001 / AC-001 | `tests/db/test_db_config.py` is the DbConfig test module (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_sqlite_helper.py` | Update the pinned default (lines 253, 328) and add enabled/disabled session cases | The test pins the unconditional default | REQ-003 / AC-003 | `tests/db/test_sqlite_helper.py` lines 253 and 328 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/tools/test_check_db_separation.py` | Update the vec-scope fixtures (lines 304-344) to the new literal | Follows the checker change | REQ-003 / AC-003 | `tests/tools/test_check_db_separation.py` lines 304, 333, 344 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_create_schema.py` | Add disabled-mode creation, fingerprint and cross-mode refusal tests | Cover REQ-002 and REQ-005 | REQ-002 / AC-002 | `tests/db/test_create_schema.py` lines 4, 36, 66 describe the no-vec fixtures (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_session_consistency.py` | Add disabled-mode consistency tests | Cover REQ-004 | REQ-004 / AC-004 | `tests/db/test_session_consistency.py` exists (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_episodic_retention.py` | Add disabled-mode retention test | Cover REQ-004 | REQ-004 / AC-004 | `tests/db/test_episodic_retention.py` is cited by the ADR for INV-21 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_db_recovery.py` | Add restore, rollback and invalid-backup cases for both modes | Cover REQ-004, REQ-005 and INV-21 | REQ-005 / AC-005 | `tests/db/test_db_recovery.py` has `test_recover_bad_backup` and wrong-domain cases (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_recovery_drill.py` | Add drill cases for both modes | Cover REQ-004 | REQ-004 / AC-004 | `tests/db/test_recovery_drill.py` exists (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/integration/test_session_recovery.py` | Add an end-to-end recovery from a verified backup in the disabled mode | INV-21 recovery half | REQ-006 / AC-006 | `tests/integration/test_session_recovery.py` exists (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Keep the enabled-mode tests; add FTS-only save in the disabled mode | Pins the unconditional default at line 83 | REQ-005 / AC-005 | `tests/agent/memory/test_memory_vec_session.py` lines 60-105 (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/db/test_session_vector_mode.py` | New file: mode matrix without sqlite-vec (create, open, read, write, retain, recover) and INV-21 table ownership | Single place that proves the vector-disabled DB works without the extension | REQ-005 / AC-005 | New file; no existing test runs the session lifecycle without sqlite-vec (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/agent/repository_context/test_loader.py` | Add assertions that loading creates no DB rows or files (INV-20 first half) | INV-20 evidence; the secret-rejection half exists at line 274 | REQ-006 / AC-006 | `tests/agent/repository_context/test_loader.py` line 274 `test_secret_hit_rejects_the_whole_candidate`; `tests/agent/repository_context/test_selector.py` line 415 covers the selector only (checked in Step 3) | N/A: documentation or test row | Verified |
| `tests/tools/test_removed_memory_surface_scan.py` | Extend the removed-name scan to `docs/` with the `is_historical_line` exemption of `tools/_docs_consistency_lib.py` (add `docs` as a scanned root for non-historical lines only) and add a fixture case that a retired name in a live docs line is reported while a historical docs line is not | INV-22 docs coverage: the `removedfiles` check only flags removed doc file names, so decision A8's premise that it enforces retired identifiers in `docs/` is false; owner approval 2026-12-08 | REQ-006 / AC-006 | `tests/tools/test_removed_memory_surface_scan.py` docstring (decision A8) and `SCAN_ROOTS`; `tools/_docs_consistency_lib.py` `check_removed_file_references` matches only backticked `NN_name.md` names; a read-only run on 2026-12-08 found 4 retired-name lines in `docs/`, all historical (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Record the vector schema-mode decision details and update INV-20/21/22 verification evidence from executed results only | Evidence must reflect executed tests | REQ-007 / AC-007 | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` lines 126, 141, 376-377 and the Manual Review evidence (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/41_db/db_08_active_databases.md` | State the mode-dependent vector schema line | Page names the vector schema as unconditional (line 56) | REQ-007 / AC-007 | `docs/41_db/db_08_active_databases.md` lines 54-56 (checked in Step 3) | N/A: documentation or test row | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Add a `session_vector_enabled` row to the key table | New config key must be documented | REQ-007 / AC-007 | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` lines 60 and 200-213 hold the key table (checked in Step 3) | N/A: documentation or test row | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/recovery.py` | Issue lists it, but `rg` finds no vec or session-fingerprint code in it; recovery verification lives in `recovery_verification.py` | REQ-004 |
| `scripts/shared/schema_fingerprint.py` | `assert_matches` is the only accept/refuse mechanism; extra or missing tables are refused | REQ-002 |
| `scripts/db/models.py` | `SessionConsistencyReport` vector counts default to zero | REQ-004 |
| `scripts/db/store_protocols.py` | `get_embedding_dims()` supplies DDL dims | REQ-002 |
| `scripts/agent/memory/ingestion.py` | Only production caller of `save_event` (line 142) | REQ-004 |
| `scripts/agent/memory/retriever.py` | Read-only per the Issue: `VectorRetriever.knn_search` queries the table; owner Plan is memc002 | REQ-004 |
| `scripts/agent/memory/store.py` | Read-only per the Issue; owner Plan is memc002 | REQ-004 |
| `scripts/agent/repository_context/loader.py` | Secret detection and no-persistence behavior for INV-20 | REQ-006 |
| `tools/_docs_consistency_lib.py` | `is_historical_line` is the exemption the docs scan reuses (read-only here; its narrowing is owned by the documentation-gate Plan) | REQ-006 |
| `rules/persisted-schema-change.md` | Checklist outcomes recorded in Design | REQ-002 |

## Acceptance Criteria
- `AC-001` (REQ-001): `build_db_config()` returns `session_vector_enabled` (default `True`); a non-bool value raises `ValueError`; `config/agent.toml` sets it explicitly.
- `AC-002` (REQ-002): Enabled-mode session DDL equals the current DDL (existing session DBs still pass the fingerprint); disabled-mode DDL has no `episodic_events_vec`; each mode refuses a DB of the other mode and the deploy gate uses the configured mode.
- `AC-003` (REQ-003): `SQLiteHelper("session")` loads sqlite-vec iff the mode is enabled; `rag` still loads it; `tools/check_db_separation.py` passes on the new literal.
- `AC-004` (REQ-004): In the disabled mode, consistency, retention, write, restore verification and drill run without sqlite-vec and without a vector table, and FTS, events and relations remain required.
- `AC-005` (REQ-005): A vector-disabled DB creates, opens, reads, writes, retains and recovers without sqlite-vec; both modes reject an incompatible schema and an invalid backup; the enabled mode keeps current behavior.
- `AC-006` (REQ-006): INV-20, INV-21 and INV-22 each cite an executed test, or the ADR keeps an accurate Partial / Not verified statement with the remaining scope.
- `AC-007` (REQ-007): ADR-008 evidence and decision record match the executed results; the new key is documented; commands and exit codes of the executed tests and documentation checks are recorded.

## Tests
- REQ-001: `tests/db/test_db_config.py` default, bool, non-bool.
- REQ-002: `tests/db/test_create_schema.py` both-mode creation, fingerprint and cross-mode refusal.
- REQ-003: `tests/db/test_sqlite_helper.py` session load follows the mode; `tests/tools/test_check_db_separation.py` new literal.
- REQ-004: `tests/db/test_session_consistency.py`, `tests/db/test_episodic_retention.py`, `tests/db/test_recovery_drill.py`, `tests/agent/memory/test_memory_vec_session.py` disabled-mode cases.
- REQ-005: `tests/db/test_session_vector_mode.py` matrix without sqlite-vec; `tests/db/test_db_recovery.py` restore and invalid backup in both modes.
- REQ-006: `tests/integration/test_session_recovery.py`, `tests/agent/repository_context/test_loader.py`, `tests/tools/test_removed_memory_surface_scan.py`, `tests/db/test_session_vector_mode.py` (table ownership).

## Documentation Impact
Yes. REQ-007 drives ADR-008 (vector schema-mode decision record and INV-20/21/22 evidence), the database page that states the vector schema, and the Agent configuration key table, located through `docs/00_index.md` Document References by Task. ADR Index regeneration is handed to the documentation-gate Plan (memc006); the ledger entries SHARED-003 and SHARED-004 are closed by their owner once the switch and INV scope are verified.

## Assumptions
- The user approved the recommended schema-mode option on 2026-12-08: `session_vector_enabled` at the `[db]` configuration level, default `true`, independent of `memory_embed_enabled`; the key lives at the top level of `config/agent.toml` because `build_db_config()` reads that mapping.
- A mode mismatch is handled by the existing fail-closed fingerprint refusal and operator Archive/Recreate; no migration is added (`rules/persisted-schema-change.md` items 1-7 do not apply: no version store, no table rebuild, no NOT NULL column, no old-meaning rows; item 2 applies only to the disabled mode, whose fingerprint is new).
- `sqlite_vec_so` stays required by `build_db_config()` because the `rag` target needs it; a vector-disabled session DB does not load it.
- An embedding given to `save_event` in the disabled mode is ignored (FTS-only save) because the vector index is optional derived data.
- No other process opens `session.sqlite` with its own configuration: every `SQLiteHelper("session")` caller under `scripts/` uses `cfg.db` or `build_db_config()` from `config/agent.toml` (rg, checked in Step 3).
- Overlap judgment (Step 8b, compatible): Plans ragrem009 and ragrem003 also edit `scripts/db/recovery_verification.py`, `tests/db/test_db_recovery.py` and `tests/db/test_recovery_drill.py`, but for RAG vector-element and probe-outcome reporting; this Plan only threads the session mode through the same functions, so the designs do not contradict and whichever lands second adapts to the other's signatures.
- The Memory services are not constructed in production code (rg, `Needs confirmation` for dynamic wiring); wiring is out of scope by user decision, so mode awareness is verified at module and test level.

- Plan correction (Step 3a, 2026-12-08, owner approval): the Plan assumed the docs-side `removedfiles` check enforces retired memory identifiers; it only flags removed doc file names, so the INV-22 docs half is covered by extending the removed-name scan to `docs/` (historical lines exempt) instead.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the Memory services are wired into the Agent runtime at all | No construction site of `MemoryStore`, `HybridRetriever`, `MemoryIngestionService` or `MemoryServices` found in `scripts/` outside `scripts/agent/memory/` | Owner confirms intent; recorded in the design-reconcile Plan; no wiring is added here | False |
| UNK-02 | Exact repository-context API the INV-20 no-rows/no-files test should drive | `scripts/agent/repository_context/loader.py` public entry not read beyond the secret check | Read the loader entry when generating the procedure for the test row | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/config.py` | Modify | Medium: DbConfig is read by every DB consumer | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/schema_sql.py` | Modify | High: DDL authority for every session DB check | 14 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/helper.py` | Modify | High: every connection passes this constructor | 7 | High (98% single author) | not applicable (rsynced) |
| `tools/check_db_separation.py` | Modify | Medium: a CI gate | 13 | High (100% single author) | not applicable (not rsynced) |
| `scripts/db/create_schema.py` | Modify | Medium | 5 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/session_consistency.py` | Modify | Medium: feeds recovery verification | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/episodic_retention.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_verification.py` | Modify | Medium | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_drill.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/write_ops.py` | Modify | Low: single production caller | 7 | High (100% single author) | not applicable (rsynced) |
| `config/agent.toml` | Modify | Low: default equals current behavior | 25 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `deploy/init_db.sh` | Modify | Medium: production init gate | 9 | High (100% single author) | not applicable (not rsynced) |
| `tests/db/test_db_config.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_sqlite_helper.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_db_separation.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_create_schema.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_session_consistency.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_episodic_retention.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_recovery.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_recovery_drill.py` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_session_recovery.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_session_vector_mode.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |
| `tests/agent/repository_context/test_loader.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_removed_memory_surface_scan.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Low | 18 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Low | 9 | High (100% single author) | not applicable (rsynced) |

## Design
Decisions: (1) one boolean in `DbConfig` (owner: `scripts/db/config.py`), rejected alternatives: reuse `memory_embed_enabled` (couples a runtime outage to a schema mode), a separate config file (new deploy `cp` line). (2) `build_session_schema_sql(dims, *, vector_enabled=True)`: the default keeps the byte-identical current DDL, so existing databases keep passing. (3) Consumers read the mode from the `SQLiteHelper` they already hold (read-only property), so retention, consistency and write need no new parameter plumbing; recovery verification and the drill receive the `DbConfig`. Consumer scan (`tools/scan_change_consumers.py`, seeds `episodic_events_vec`, `build_session_schema_sql`, `_default_load_vec`): targets are the rows above; reference rows: `scripts/db/models.py`, `scripts/shared/schema_fingerprint.py`; `not affected`: `scripts/db/rag_consistency_queries.py` (RAG only), `scripts/agent/memory/sql_constants.py` line 36 (constant used only by memory code that this Plan leaves unchanged; the write path is `write_ops.py`), `docs/01_overview/overview_01_03-arch-features.md` line 61 and `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` line 66 (describe vec loading in general terms; re-check with the documentation gate). Predictable fallout: module size - all edited `scripts/` files stay under 32768 B (`helper.py` 23961 B, `session_consistency.py` 14137 B); pinned counts - `tests/db/test_sqlite_helper.py` lines 253/328 and `tests/tools/test_check_db_separation.py` pin the old default (rows above); tool inventory - `tools/check_db_separation.py` behavior description is unchanged so `tools/TOOL_DESCRIPTIONS.md` needs no row; generated blocks - none changed here (ADR Index is handed over). Architecture: `lint-imports` cannot run in this environment ("Could not find package 'agent'"), so layering was checked by reading imports; no new import is introduced. Operational: no `/opt/llm` database is touched by this Plan; production activation is a separate deploy decision.

## Implementation steps
Each step cites rows of `Implementation Target Files` in 1-indexed row order; each step is a Phase.

1. **Phase 1: Setting and DDL**
   - [ ] Add `session_vector_enabled` to `DbConfig` and `build_db_config()` (REQ-001; `scripts/db/config.py`).
   - [ ] Add the mode parameter and split the vec DDL fragment (REQ-002; `scripts/db/schema_sql.py`).
2. **Phase 2: Helper and static check**
   - [ ] Make the session default `load_vec` follow the mode and expose the property (REQ-003; `scripts/db/helper.py`).
   - [ ] Update the pinned vec-scope pattern (REQ-003; `tools/check_db_separation.py`).
3. **Phase 3: Mode-aware DB paths**
   - [ ] Schema creation uses the mode (REQ-002; `scripts/db/create_schema.py`).
   - [ ] Consistency check, retention, restore verification, drill and event write become mode-aware (REQ-004; `scripts/db/session_consistency.py`, `scripts/db/episodic_retention.py`, `scripts/db/recovery_verification.py`, `scripts/db/recovery_drill.py`, `scripts/agent/memory/write_ops.py`).
4. **Phase 4: Configuration and deploy gate**
   - [ ] Set the key explicitly (REQ-001; `config/agent.toml`).
   - [ ] Use the configured mode in the init fingerprint gate (REQ-002; `deploy/init_db.sh`).
5. **Phase 5: Tests**
   - [ ] Config, helper, static check, creation, consistency, retention, recovery, drill and write tests (REQ-001..REQ-005; `tests/db/test_db_config.py`, `tests/db/test_sqlite_helper.py`, `tests/tools/test_check_db_separation.py`, `tests/db/test_create_schema.py`, `tests/db/test_session_consistency.py`, `tests/db/test_episodic_retention.py`, `tests/db/test_db_recovery.py`, `tests/db/test_recovery_drill.py`, `tests/integration/test_session_recovery.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/db/test_session_vector_mode.py`).
   - [ ] INV-20 and INV-22 evidence tests (REQ-006; `tests/agent/repository_context/test_loader.py`, `tests/tools/test_removed_memory_surface_scan.py`).
6. **Phase 6: Documentation**
   - [ ] Record the decision and executed evidence (REQ-007; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/41_db/db_08_active_databases.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`); run `uv run python tools/run_validation_gates.py`.
7. **Phase 7: Deployment and verification**
   - [ ] Hand-off to `skills/deploy/SKILL.md`: the change is committed and pushed first; deploying and enabling the disabled mode on `/opt/llm` is the user's decision, and a mode change on an existing DB requires operator Archive/Recreate (REQ-002; `config/agent.toml`, `deploy/init_db.sh`).

### Release units
**Unit**: mode-switch | **Phases**: 1, 2, 3 | **Reason**: the new `DbConfig` field, the mode DDL and the helper default must land together, because the helper reads the field the DDL and consumers depend on and the pinned tests fail between them.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/` modules and `scripts/agent/memory/write_ops.py` | Unit and integration, both modes | `uv run pytest tests/db tests/integration/test_session_recovery.py tests/agent/memory/test_memory_vec_session.py` | Pass; disabled-mode cases run without sqlite-vec |
| `tools/check_db_separation.py` | Unit and static | `uv run pytest tests/tools/test_check_db_separation.py` and `uv run python tools/check_db_separation.py` | Pass on the new literal |
| INV-20/22 tests | Unit | `uv run pytest tests/agent/repository_context tests/tools/test_removed_memory_surface_scan.py` | Pass |
| Changed Python files | Static | `uv run ruff format`, `uv run ruff check`, `uv run mypy`, `uv run bandit -r scripts -c pyproject.toml` | No findings |
| Docs and tools | Gates | `uv run python tools/run_validation_gates.py` after `git add -N` of new files | Exit 0 |
| Coverage | diff-cover | per `rules/toolchain.md` section 7 (threshold raised to that section's value) | At or above threshold |

## Risks
- **Risk**: Default-mode regression changes the session fingerprint and refuses existing databases → **Mitigation**: The default DDL stays byte-identical to today's; a test compares the enabled-mode DDL with a stored snapshot of the current DDL
- **Risk**: A mode mismatch on a deployed DB blocks startup → **Mitigation**: Fail-closed refusal is the existing contract; the deploy step states that a change needs operator Archive/Recreate and the default is unchanged
- **Risk**: A missed vector touch point raises `no such table` in the disabled mode → **Mitigation**: Consumer scan lists every `episodic_events_vec` reference; the mode matrix test exercises each path; `retriever.py` is guarded by owner Plan memc002 and is unreachable in production per UNK-01
- **Risk**: High churn in `scripts/db/schema_sql.py` and `scripts/db/recovery_drill.py` (see Affected areas) causes merge conflicts with other active Plans → **Mitigation**: Run the post-freeze overlap report and sequence before the RAG Plans that touch the same files
- **Risk**: Doc pages that describe vec loading go stale (`docs/01_overview/overview_01_03-arch-features.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`) → **Mitigation**: Listed as `not affected` with re-check at the documentation gate; the documentation-gate Plan owns the sweep

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`.

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Setting and DDL | Completed | — | 20261208-124719 |  |
| 2 | Helper and static check | Completed | — | 20261208-124719 |  |
| 3 | Mode-aware DB paths | Completed | — | 20261208-124719 |  |
| 4 | Configuration and deploy gate | Completed | — | 20261208-124719 |  |
| 5 | Tests | Completed | — | 20261208-124719 |  |
| 6 | Documentation | Completed | — | 20261208-124719 |  |
| 7 | Deployment and verification | Pending | — | — | |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261208-112731_01_scripts_db_config.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-112731_02_scripts_db_schema_sql.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261208-112731_03_scripts_db_helper.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-112731_04_tools_check_db_separation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261208-112731_05_scripts_db_create_schema.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-112731_06_scripts_db_session_consistency.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-112731_07_scripts_db_episodic_retention.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-112731_08_scripts_db_recovery_verification.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-112731_09_scripts_db_recovery_drill.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-112731_10_scripts_agent_memory_write_ops.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261208-112731_11_config_agent.toml.md | 4,7 | Procedure | Completed | — | — |
| implementations/20261208-112731_12_deploy_init_db.sh.md | 4,7 | Procedure | Completed | — | — |
| implementations/20261208-112731_16_tests_db_test_create_schema.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-112731_21_tests_integration_test_session_recovery.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-112731_23_tests_db_test_session_vector_mode.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-112731_24_tests_agent_repository_context_test_loader.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-112731_25_tests_tools_test_removed_memory_surface_scan.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261208-112731_26_docs_10_adr_adr_02_05_008_db-seven-sqlite-store-separation.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261208-112731_27_docs_41_db_db_08_active_databases.md.md | 6 | Procedure | Completed | — | — |
| implementations/20261208-112731_28_docs_23_agent_agent_08_01_configuration-loading-agent-config.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261207-160239_memc001_vector-optional-sqlite-invariants.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261208-105236
- **Evidence revision**: affcbd475c833f25995fa50fdbf67d56e5cd2584
- **Related target files**: `scripts/db/config.py`, `scripts/db/schema_sql.py`, `scripts/db/helper.py`, `tools/check_db_separation.py`, `scripts/db/create_schema.py`, `scripts/db/session_consistency.py`, `scripts/db/episodic_retention.py`, `scripts/db/recovery_verification.py`, `scripts/db/recovery_drill.py`, `scripts/agent/memory/write_ops.py`, `config/agent.toml`, `deploy/init_db.sh`, `tests/db/test_db_config.py`, `tests/db/test_sqlite_helper.py`, `tests/tools/test_check_db_separation.py`, `tests/db/test_create_schema.py`, `tests/db/test_session_consistency.py`, `tests/db/test_episodic_retention.py`, `tests/db/test_db_recovery.py`, `tests/db/test_recovery_drill.py`, `tests/integration/test_session_recovery.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/db/test_session_vector_mode.py`, `tests/agent/repository_context/test_loader.py`, `tests/tools/test_removed_memory_surface_scan.py`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/41_db/db_08_active_databases.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Implementation Intent; owner decision 2026-12-08; scripts/db/config.py | `scripts/db/config.py` | 1 | AC-001 | `tests/db/test_db_config.py` | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes (vector-disabled DDL and fingerprints); scripts/db/schema_sql.py:158-173 | `scripts/db/schema_sql.py` | 1 | AC-002 | `tests/db/test_create_schema.py` | Confirmed by repository evidence |
| REQ-003 | scripts/db/helper.py:137; SHARED-003 | `scripts/db/helper.py` | 2 | AC-003 | `tests/db/test_sqlite_helper.py` | Confirmed by repository evidence |
| REQ-003 | scripts/db/helper.py:137; SHARED-003 | `tools/check_db_separation.py` | 2 | AC-003 | `tests/tools/test_check_db_separation.py` | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (vector-disabled DDL and fingerprints); scripts/db/schema_sql.py:158-173 | `scripts/db/create_schema.py` | 3 | AC-002 | `tests/db/test_create_schema.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `scripts/db/session_consistency.py` | 3 | AC-004 | `tests/db/test_session_consistency.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `scripts/db/episodic_retention.py` | 3 | AC-004 | `tests/db/test_episodic_retention.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `scripts/db/recovery_verification.py` | 3 | AC-004 | `tests/db/test_db_recovery.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `scripts/db/recovery_drill.py` | 3 | AC-004 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `scripts/agent/memory/write_ops.py` | 3 | AC-004 | `tests/agent/memory/test_memory_vec_session.py` | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent; owner decision 2026-12-08; scripts/db/config.py | `config/agent.toml` | 4, 7 | AC-001 | N/A | Derived from confirmed evidence |
| REQ-002 | Issue Required Changes (vector-disabled DDL and fingerprints); scripts/db/schema_sql.py:158-173 | `deploy/init_db.sh` | 4, 7 | AC-002 | N/A | Confirmed by repository evidence |
| REQ-001 | Issue Implementation Intent; owner decision 2026-12-08; scripts/db/config.py | `tests/db/test_db_config.py` | 5 | AC-001 | N/A | Derived from confirmed evidence |
| REQ-003 | scripts/db/helper.py:137; SHARED-003 | `tests/db/test_sqlite_helper.py` | 5 | AC-003 | N/A | Confirmed by repository evidence |
| REQ-003 | scripts/db/helper.py:137; SHARED-003 | `tests/tools/test_check_db_separation.py` | 5 | AC-003 | N/A | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes (vector-disabled DDL and fingerprints); scripts/db/schema_sql.py:158-173 | `tests/db/test_create_schema.py` | 5 | AC-002 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `tests/db/test_session_consistency.py` | 5 | AC-004 | N/A | Confirmed by repository evidence |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `tests/db/test_episodic_retention.py` | 5 | AC-004 | N/A | Confirmed by repository evidence |
| REQ-005 | Issue Testing Expectations | `tests/db/test_db_recovery.py` | 5 | AC-005 | N/A | Explicit in issue |
| REQ-004 | Issue Required Changes (mode-aware paths); consumer scan | `tests/db/test_recovery_drill.py` | 5 | AC-004 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue Required Changes (INV tests); ADR index rows | `tests/integration/test_session_recovery.py` | 5 | AC-006 | N/A | Explicit in issue |
| REQ-005 | Issue Testing Expectations | `tests/agent/memory/test_memory_vec_session.py` | 5 | AC-005 | N/A | Explicit in issue |
| REQ-005 | Issue Testing Expectations | `tests/db/test_session_vector_mode.py` | 5 | AC-005 | N/A | Explicit in issue |
| REQ-006 | Issue Required Changes (INV tests); ADR index rows | `tests/agent/repository_context/test_loader.py` | 5 | AC-006 | N/A | Explicit in issue |
| REQ-006 | Issue Required Changes (INV tests); ADR index rows | `tests/tools/test_removed_memory_surface_scan.py` | 5 | AC-006 | N/A | Explicit in issue |
| REQ-007 | Issue Documentation Impact | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 6 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Issue Documentation Impact | `docs/41_db/db_08_active_databases.md` | 6 | AC-007 | N/A | Explicit in issue |
| REQ-007 | Issue Documentation Impact | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 6 | AC-007 | N/A | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261208-112731 -->
