## Goal
- Implement the approved canonical Episodic Memory core in `session.sqlite`: the canonical event and relation schema, extraction, validation, save, deduplication, relations, FTS-required and Vector-optional retrieval, safe prompt injection, consistency checks, backup coverage, and the tests that prove them.

## Priority
High

## Scope
- **In-Scope**: the canonical Session DB shape for Episodic events, relations, required FTS and optional Vector structures with their constraints and indexes; archive-and-recreate handling of an old Session DB; the canonical extraction, save, relation, dedup, retrieval, injection, consistency, backup, and rebuild behavior; the consumer inventories that read the shape (`tools/check_db_separation.py`, `deploy/init_db.sh`); the canonical configuration keys; the test files that pin the current shape.
- **Out-of-Scope**: retention policy, context budgeting and diagnostics, removal of the legacy Semantic/JSONL/pin/`/memory` surface, and documentation updates. Legacy removal is carried by the cutover issue (amem008); documentation sync by amem009; the final validation gate by amem010. In-place Session DB migration, JSONL import, and user-facing Episodic CRUD are excluded by the Issue's Constraints.
- **Dependencies**: this Plan depends on the closed amem001 map (its cutover order is already recorded there); it blocks amem005, amem007, amem008, and amem010. Schema ownership was decided before this Plan: the cutover owner is amem008, and adrr010 keeps document corrections, the removal inventory, the gate, and the fence test only, so the canonical shape is defined once here.
  - **Depends on**: `plans/done/20261201-092430_amem001_memory-impact-cutover-map.md` | phase all | the impact/cutover map defined the layer groups, the fence test, and the cutover order that this Plan must not contradict.

## Background
ADR-008 Decision Detail 24 defines Repository Context and Episodic Memory as the only memory model, with events and relations authoritative in `session.sqlite` and FTS and Vector as derived indexes, and delegates the event taxonomy, ranking, tokenizer rules, Vector enablement, and injection formatting to the Agent Memory specification. `SHARED-003` records that the code still implements the old Semantic/Episodic model and memory JSONL across four coupled layers; `SHARED-004` is the retention-implementation gap and `SHARED-005` the retention-configuration gap, so the schema mismatch named by the Issue is `SHARED-003`, not `SHARED-004` (corrected in Step 2). `SHARED-003` names this Plan as the place where the canonical Episodic shape and the `memory_links` disposition are decided.

## Problem
The legacy Memory surface mixes Semantic and Episodic types, JSONL, pinning, manual writes, common scoring, and user-facing CRUD, while the approved architecture allows only internally generated Episodic events. The current Session DDL still carries `memories`, `memories_fts`, `memory_links`, and `memories_vec` with the `semantic` alternative of the `memory_type` CHECK and the `pinned` column (confirmed in Step 2). A retriever reading legacy rows or a new schema driving old extraction creates an incompatible intermediate state.

## Reason for Change
Schema, extraction, storage, retrieval, and recovery are tightly coupled; splitting them creates incompatible intermediate states. They are one unit tested together. The legacy removal (amem008) depends on this Plan, so the canonical shape must exist here without performing the destructive removal that ADR-008 Decision Detail 27 gates.

## Implementation Intent
Create a minimal, explicit event model for reusable work experience: canonical events and relations in SQLite, required FTS, optional Vector retrieval, and archive-and-recreate for an old Session DB schema instead of in-place migration. Legacy rows and JSONL are not imported, and no field, limit, or rule that the approved text does not define is invented.

## Requirements
- `REQ-001`: Inventory the current Memory tables, triggers, FTS and Vector tables, and indexes, and define the canonical DDL for events, relations, required FTS, and optional Vector structures, with event type, resolution state, and importance-range constraints, indexes for repository, branch, event type, observation time, and source session, turn, and tool call, and UTC timestamps.
- `REQ-002`: Archive the old Session DB and its sidecars as one unit and refuse existing drift; do not perform in-place migration and do not import legacy rows or JSONL.
- `REQ-003`: Keep every inventory that names Session Memory tables aligned with the canonical shape: the table-ownership inventory, the deploy schema gate's expected table list, and the tests that pin the current shape.
- `REQ-004`: Provide the canonical configuration keys for the configurable per-session event limit and the canonical shape, with the existing key-plumbing and its tests.
- `REQ-005`: Define the canonical event model (event type, resolution state, importance range, provenance, relation shape) as enums and frozen DTOs, and validate DTO and enum values.
- `REQ-006`: Extraction emits only canonical event types (`failure`, `resolution`, `review_finding`, `investigation_result`, `work_result`, `decision_history`); Semantic and generic Q&A extraction is removed; Japanese and English evidence is supported; role, neighboring messages, turn structure, and structured tool outcomes are evaluated; raw tool results, full logs, and full code are not stored; unknown root causes are not inferred; several independently supported events per message are allowed; session, turn, and tool-call provenance is attached; secrets and unnecessary personal data are rejected or redacted; the configurable per-session event limit is enforced.
- `REQ-007`: Save validates DTOs and enums, normalizes summary and content, validates embedding type, dimension, and finite values, and writes events and the required FTS state consistently; Vector remains optional and FTS-only events survive an embedding failure.
- `REQ-008`: Deduplicate exactly by normalized hash and by the approved near-duplicate rule, increment recurrence for the same failure, link resolutions and verification evidence to failures, and report relation-write failure accurately; expose no manual-write or CRUD API.
- `REQ-009`: Retrieval is Episodic-only with FTS, optional Vector, and hybrid merge; the current session is excluded; repository and branch are hard filters; ranking is by relevance, recency, resolution state, and recurrence; unresolved failures are preferred only when relevant.
- `REQ-010`: Injection limits injected events by the approved count and size, labels them as past observation rather than current policy, keeps them out of conversation history, and records FTS-only degraded mode safely.
- `REQ-011`: Consistency checks validate event-to-FTS, event-to-Vector, and relation integrity plus enum, importance, embedding dimension, and finite values.
- `REQ-012`: Episodic data is covered by the SQLite Online Backup path, with backups validated after creation, before activation, and after restore, and internal FTS and Vector rebuild operations kept. `/session export` stays conversation export only.
- `REQ-013`: Test coverage for the canonical shape: schema and fingerprint tests, archive-and-recreate, extraction in Japanese and English, generic Q&A exclusion, secret and personal-data exclusion, exact and near-duplicate, recurrence and relations, FTS-only and optional Vector, repository, branch, and current-session scoping, and backup, restore, consistency, and rebuild.

## Implementation Target Files
**Freeze status**: Frozen — all 49 rows `Verified` at freeze (2026-12-01). Every row names one
existing file, states a concrete modification, cites checkable repository evidence, and links to a
Requirement or Acceptance criterion defined in this Plan; no path appears in both `Implementation
Target Files` and `Reference Files`. Step 8 checks at this revision:
`tools/audit_plan_target_paths.py` 0 findings, `tools/check_plan_target_overlaps.py` no findings,
`tools/check_workitem_structure.py` no findings, `tools/check_evidence_freshness.py` 84 cited files
unchanged at revision `72b64ed73e8614948f02fe87c078a12ac56f8483`, and
`tools/check_plan_target_rows.py` 49 rows with 13 companion test rows, 36 documents to generate.
Rows are ordered by implementation sequence and `Implementation steps` cites them in that 1-indexed order.

Corrections made during the `plan-to-implementation-procedure` cycle (2026-12-01), after revalidation:
the `scripts/agent/factory.py` row was removed from `Reference Files` because that path is a modification
target (row 9) and cannot be a reference-only row; row 11's evidence was restated to name
`scripts/agent/memory/types.py` as the actual location of the importance-range check; and
`scripts/agent/memory/types.py` was added to `Reference Files` as a read-only boundary, with the DTO
placement decision recorded in `Assumptions`, and row 9's evidence was restated because no extraction policy
is constructed in `scripts/agent/factory.py` today. No target row was added, so row numbering and `seq` values
are unchanged.

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify | Define the canonical Session DDL: event table, relation table, required FTS, optional Vector, constraints, indexes, UTC defaults | `REQ-001` / AC-01 | Step 2: legacy `memories`, `memories_fts`, `memory_links`, `memories_vec` still declared with the `semantic` CHECK alternative and `pinned`; `memory_links` cascade keys confirmed | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Verified |
| `scripts/db/create_schema.py` | Modify | Apply the canonical DDL and keep the existing-drift refusal that implements archive-and-recreate for an old Session DB | `REQ-002` / AC-02 | Step 2: `create_session_schema()` builds the session DDL and refuses existing drift | `tests/db/test_create_schema.py` | Verified |
| `tools/check_db_separation.py` | Modify | Add the canonical Session tables to the table-ownership inventory read by the ADR-008 gate | `REQ-003` / AC-03 | Step 3 consumer scan: `memories`, `memories_fts`, `memories_vec`, `memory_links` named in the inventory; tool gate `check_db_separation.py` runs on a DDL change | — | Verified |
| `config/agent.toml` | Modify | Add the canonical Memory keys for the configurable per-session event limit and the canonical shape | `REQ-004` / AC-04 | Step 3: the Memory section keys read by the config builder and the fence inventory; no per-session-limit key exists | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Add the dataclass fields for the new canonical Memory keys | `REQ-004` / AC-04 | Step 3: `MemoryConfig` holds the current Memory keys and is pinned by its test | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Read the canonical Memory keys into `MemoryConfig` | `REQ-004` / AC-04 | Step 3 consumer scan: `_build_memory_config` maps each Memory key to a dataclass field | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | Add the validator for the canonical per-session event limit | `REQ-004` / AC-04 | Step 3 consumer scan: the Memory validators are imported by the field registry | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Register the canonical per-session event limit so `/reload` reports it instead of `[RESTART]` | `REQ-004` / AC-04 | Step 3 consumer scan: `CONFIG_FIELD_REGISTRY` holds the Memory entries; a key outside it is reported as `[RESTART]` in `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `scripts/agent/factory.py` | Modify | Pass the configured per-session event limit to the extraction policy | `REQ-004`, `REQ-006` / AC-04 | Step 3 re-verification: `factory` builds `DedupPolicy` and `InjectionPolicy` from the Memory configuration, but no extraction policy is constructed there today — `ExtractionPolicy` is created from module-level defaults inside `extract_memories` (`scripts/agent/memory/extract.py:313`), so this row constructs the policy from the configured limit and passes it through the ingestion service, whose constructor parameter is the ingestion row | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/memory/enums.py` | Modify | Canonical event-type taxonomy, resolution state, and relation type enums; keep the legacy values until the amem008 cutover | `REQ-005` / AC-05 | Step 3: `MemoryType`, `RetrievalMode`, `ExtractionDecision`, `DedupAction`, `DedupPolicy` read by the extraction, dedup, and scoring paths | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/models.py` | Modify | Canonical event DTO with DTO and enum validation, normalization, and importance-range validation | `REQ-005`, `REQ-007` / AC-05 | Step 3 re-verification: `models.py` holds the frozen DTOs (`HistoryMessage`, `JsonlRecord`, `ConsistencyReport`, `MemorySnippet`); the canonical DTO is added there as new symbols. The current importance-range check and the pinned field set live in `scripts/agent/memory/types.py` (`MemoryEntry.__post_init__`, asserted by `tests/agent/memory/test_memory_docs_examples.py`), which this Plan does not modify | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/mapper.py` | Modify | Map canonical event rows to the canonical DTO for the read path and the retriever | `REQ-009`, `REQ-011` / AC-04, AC-06 | Step 3 consumer scan: shared row-to-`MemoryEntry` conversion used by the store and retriever read paths | `tests/agent/memory/test_mapper.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify | Replace Semantic/Q&A classification with canonical event extraction, Japanese and English evidence, redaction, provenance, and the configurable per-session limit | `REQ-006` / AC-03 | Step 3: `ExtractionPolicy` and the Semantic keyword classification; `max_entries` is the existing per-call limit | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/sql_constants.py` | Modify | SQL statements and helpers for the canonical event, FTS, and optional Vector write and read paths | `REQ-007`, `REQ-009` / AC-04 | Step 3 consumer scan: SQL constants for the Memory tables read by the store and write paths | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/agent/memory/write_ops.py` | Modify | Canonical event save, consistent FTS write, optional Vector write, relation write, and accurate relation-write failure reporting | `REQ-007`, `REQ-008` / AC-04 | Step 3 consumer scan: write path including the `memory_links` writes; the module is a recorded legacy-token owner, so the fence can pass without modification | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/agent/memory/store.py` | Modify | Read path over the canonical tables plus the maintenance accessors that keep FTS and Vector state consistent | `REQ-007`, `REQ-011` / AC-04, AC-06 | Step 3 consumer scan: the store is the single owner of the Memory maintenance write path | `tests/agent/memory/test_memory_store.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify | Exact-hash dedup plus the approved near-duplicate rule, recurrence increment, and no JSONL persistence | `REQ-008` / AC-04 | Step 3 consumer scan: the extraction-to-persist pipeline and duplicate-link writes; no hash-based dedup exists today | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/fts_query.py` | Modify | FTS5 query building for the canonical event table with tokenizer behavior for Japanese and English | `REQ-006`, `REQ-009` / AC-04 | Step 3 consumer scan: query builder used by the FTS retrieval path | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/rrf.py` | Modify | Hybrid merge over the canonical retrieval result shape, used only when Vector is enabled | `REQ-009` / AC-04 | Step 3 consumer scan: RRF merge over `MemoryHit`; kept as the optional-Vector hybrid path | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/scoring.py` | Modify | Ranking by relevance, recency, resolution state, and recurrence, with unresolved-failure preference only when relevant | `REQ-009` / AC-04 | Step 3 consumer scan: scoring functions for FTS results; the legacy importance/pin scoring is replaced | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify | Episodic-only FTS, optional Vector, and hybrid retrieval; current-session exclusion; repository and branch as hard filters | `REQ-009` / AC-04 | Step 3: the branch filter is currently permissive (`AND (? = '' OR m.branch = '' OR m.branch = ?)`), so it must become a hard filter | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/snippet_filter.py` | Modify | Redaction and size enforcement for injected snippets, and labeling injected events as past observation | `REQ-006`, `REQ-010` / AC-03, AC-05 | Step 3: PII and credential redaction plus maximum snippet length enforcement are already owned here | `tests/agent/memory/test_snippet_filter.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify | Injection limited by the approved count and size, past-observation labeling, and no entry into conversation history | `REQ-010` / AC-05 | Step 3: `InjectionPolicy` injection counts and prefix labeling; build path for injected snippets | `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `scripts/db/session_consistency.py` | Modify | Consistency checks for event-to-FTS, event-to-Vector, and relation integrity plus enum, importance, dimension, and finite-value validation | `REQ-011` / AC-06 | Step 2 and Step 3 consumer scan: orphan `memory_links` count feeds the recovery classification | `tests/db/test_session_consistency.py` | Verified |
| `scripts/db/recovery.py` | Modify | Include canonical Episodic data in the SQLite Online Backup coverage and keep per-domain recovery behavior | `REQ-012` / AC-06 | Step 2 and Step 3 consumer scan: session-domain recovery and backup verification | `tests/db/test_recovery_drill.py`, `tests/integration/test_session_recovery.py` | Verified |
| `scripts/db/rotation.py` | Modify | Archive the old Session DB and its sidecars as one unit for archive-and-recreate | `REQ-002` / AC-02 | Step 2: `rotate_db()` uses `src.backup(dst)` and the archive directory; sidecar handling is the archive-unit behavior | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/recovery_verification.py` | Modify | Validate backups after creation, before activation, and after restore for the canonical session shape | `REQ-012` / AC-06 | Step 2: `_verify_session_logic()` and the domain-identity check; the consistency signal it reads names `memory_links` | `tests/db/test_recovery_drill.py` | Verified |
| `tests/db/test_create_schema.py` | Modify | Schema test fixtures that reproduce the session DDL must assert the canonical shape | `REQ-013` / AC-07 | Step 3 consumer scan: fixture DDL for `memories`, `memories_fts`, `memories_vec` | — | Verified |
| `tests/db/test_schema_validation_per_database.py` | Modify | Drift matrix that pins the current `CHECK(memory_type IN ('semantic','episodic'))` snippet must pin the canonical shape | `REQ-013` / AC-07 | Step 3: the pinned CHECK snippet for the session database | — | Verified |
| `tests/db/test_db_store_impl.py` | Modify | Store tests that create and query `memories`, `memories_fts`, `memories_vec` fixtures must assert the canonical shape | `REQ-013` / AC-07 | Step 3 consumer scan: the largest read-path hit set for the Memory tables | — | Verified |
| `tests/db/test_session_consistency.py` | Modify | Fixture schema derived from the canonical DDL and the orphan-relation test must cover the canonical relation table | `REQ-013` / AC-07 | Step 3 consumer scan: orphan `memory_links` insertion test | — | Verified |
| `tests/db/test_recovery_drill.py` | Modify | Per-domain verification fixtures that pin `memories_vec` must cover the canonical tables | `REQ-013` / AC-07 | Step 3 consumer scan: `memories_vec` fixture DDL | — | Verified |
| `tests/db/test_db_maintenance.py` | Modify | FTS maintenance tests that create `memories_fts` fixtures must cover the canonical FTS table | `REQ-013` / AC-07 | Step 3 consumer scan: `memories_fts` fixtures and count assertions | — | Verified |
| `tests/integration/test_session_recovery.py` | Modify | Integration fixtures for an orphaned relation and a backup missing the canonical tables must be rebuilt on the canonical shape | `REQ-013` / AC-07 | Step 3 consumer scan: `memory_links` fixture and a backup missing `memory_links` | — | Verified |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Gate test that inserts into `memory_links` and reads the expected table inventory must assert the canonical shape | `REQ-013` / AC-07 | Step 3 consumer scan: `memory_links` insertion in the gate test, matched with the expected table list in `deploy/init_db.sh` | — | Verified |
| `deploy/init_db.sh` | Modify | The expected session-table inventory must list the canonical tables, so the pre-deploy gate matches the canonical shape | `REQ-003` / AC-03 | Step 3 consumer scan: `memory_links` appears in the expected-table expectation line | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify | The pinned `MemoryConfig` field set must include the new canonical keys | `REQ-013` / AC-07 | Step 3: the Memory field set is asserted in this test | — | Verified |
| `tests/agent/test_config_builders.py` | Modify | The pinned Memory builder field set must include the new canonical keys | `REQ-013` / AC-07 | Step 3 consumer scan: `_build_memory_config` expectations enumerate the Memory keys | — | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify | The Memory value table run through both entry points must include the new key | `REQ-013` / AC-07 | Step 3 consumer scan: the parity contract runs the Memory fields through the field registry | — | Verified |
| `tests/agent/test_agent_factory.py` | Modify | Factory tests must assert the per-session limit reaches the extraction policy | `REQ-013` / AC-07 | Step 3 consumer scan: the Memory configuration fixture set in the factory test | — | Verified |
| `tests/agent/test_session_memory_boundary.py` | Modify | Boundary acceptance test asserting that memory operations change `memories*` only must assert the canonical table names | `REQ-013` / AC-07 | Step 3 consumer scan: fixture DDL and the boundary assertion | — | Verified |
| `tests/agent/memory/test_mapper.py` | Modify | Row-to-DTO conversion tests must cover the canonical event DTO | `REQ-013` / AC-07 | Step 3 consumer scan plus the named test area in the Issue | — | Verified |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | The pinned DTO field set and importance-range validation must be asserted on the canonical DTO | `REQ-013` / AC-07 | Step 3: `pinned` and the importance-range check are asserted against `MemoryEntry` | — | Verified |
| `tests/agent/memory/test_memory_extract.py` | Modify | Extraction tests for the canonical event types, Japanese and English evidence, exclusions, and the per-session limit | `REQ-013` / AC-07 | Step 3 consumer scan plus the Issue's testing expectations | — | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify | Pipeline tests for exact-hash dedup, near-duplicate, recurrence, and no JSONL persistence | `REQ-013` / AC-07 | Step 3 consumer scan plus the Issue's testing expectations | — | Verified |
| `tests/agent/memory/test_memory_store.py` | Modify | Store tests that build `memories` fixtures must assert the canonical shape | `REQ-013` / AC-07 | Step 3 consumer scan: the largest hit set under `tests/agent/memory/` | — | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Retrieval tests for FTS-only, optional Vector, hybrid, hard filters, ranking, and current-session exclusion | `REQ-013` / AC-07 | Step 3 consumer scan plus the Issue's testing expectations | — | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Injection tests for the approved count and size limits, past-observation labeling, and history exclusion | `REQ-013` / AC-07 | Step 3 consumer scan plus the Issue's testing expectations | — | Verified |
| `tests/agent/memory/test_snippet_filter.py` | Modify | Redaction and size tests for secrets, personal data, and snippet length on the canonical path | `REQ-013` / AC-07 | Step 3 consumer scan plus the Issue's testing expectations | — | Verified |

Rules (see `rules/workflow-lifecycle.md` Implementation Target Files Validation (Plan
Freeze) for the full validation procedure):
- One row per file. A directory, glob pattern (`*`, `**`), component/module name, file
  group, or a vague phrase (e.g. "related files", "as necessary", "etc.") MUST NOT
  appear as a row — list each file individually by its exact repository-relative path.
- Record a test, configuration, schema, migration, deployment, or documentation file as
  its own row when it requires modification — do not fold it into the row for the
  source file it accompanies.
- `Validation Status` is `Verified` or `Needs confirmation` per row; every row must be
  `Verified` before this section may be marked `Frozen`.
- Write every `File Path` cell, every `tests/...py` path in `Related Tests`, and every path in
  `Implementation steps` in backticks: `tools/close_procedures_batch.py` and the companion check read
  only backticked paths. `uv run python tools/backtick_plan_related_tests.py plans/{filename}.md`
  normalizes a Plan, and `tools/check_workitem_structure.py` reports a plain path
  (`plain-path-citation`).
- Order rows by implementation sequence: row N is the Nth implementation unit, and
  `plan-to-implementation-procedure` derives each procedure's `seq` from this 1-indexed
  position, so the rows of a `Frozen` table MUST NOT be reordered. Canonical
  implementation order lives in this table.
## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-file discipline as `Implementation Target Files` above — no directories,
glob pattern, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/schema_fingerprint.py` | `assert_matches` is the only mechanism that accepts or refuses a persisted database; the fingerprint is derived from the canonical DDL | `scripts/db/create_schema.py`, `REQ-002` |
| `scripts/db/store_protocols.py` | Defines the store protocols and `validate_embedding_blob` used by the save and consistency paths | `scripts/agent/memory/models.py`, `REQ-007`, `REQ-011` |
| `scripts/db/store_impl.py` | The consumer scan names it for the Memory tables: `SQLiteMemoryDeleteStore` deletes legacy `memories*` rows, which this Plan does not change because user-facing CRUD removal is the amem008 cutover | `REQ-008`, Assumptions |
| `scripts/db/maintenance.py` | Reads the consistency report and the age-purge behavior that this Plan must not change (retention is amem005) | `scripts/db/session_consistency.py`, `REQ-011` |
| `scripts/agent/memory/embedding_client.py` | The embedding helper boundary for the optional Vector path and the FTS-only degraded mode | `scripts/agent/memory/ingestion.py`, `REQ-007` |
| `scripts/agent/memory/exceptions.py` | `MemoryConsistencyError` and the domain exceptions used for relation-write failure reporting | `scripts/agent/memory/write_ops.py`, `REQ-008` |
| `scripts/agent/memory/rebuild_ops.py` | The internal FTS and Vector rebuild operations that must be kept, not extended | `REQ-012` |
| `scripts/agent/session_persister.py` | The confirmed session-end extraction call site (`on_session_stop` through the memory facade); the Issue left it unre-read, Step 3 confirmed it | `scripts/agent/memory/ingestion.py`, `REQ-006` |
| `scripts/db/__init__.py` | Re-exports the memory maintenance entry points that must not be re-pointed at legacy tables | `scripts/db/session_consistency.py`, `REQ-011` |
| `scripts/agent/memory/types.py` | Holds `MemoryEntry`, `MemoryHit`, and `MemoryQuery`, the types the read path returns today (`mapper.row_to_entry`, `scoring.py`, `injection._exclude_current_session`); it is read to confirm the boundary, and the canonical DTO is defined in `scripts/agent/memory/models.py` instead, so this file is not modified | `scripts/agent/memory/models.py`, `REQ-005`, `REQ-009` |
| `tests/tools/test_legacy_memory_surface_inventory.py` | Fence test that pins the legacy DDL items, legacy-token owners, and the `/memory` route; its inventory must not be broken by this Plan | `REQ-003`, Assumptions |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Decision Detail 24 delegation and Decision Detail 27 destructive gate | `REQ-001`, `REQ-005` |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Canonical source for the event taxonomy and the injection formatting where the relation-table decision is recorded by the amem009 pass | `REQ-005`, `REQ-010` |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | Canonical source for the gate model and data model that the canonical shape must match | `REQ-005`, `REQ-009` |
| `rules/persisted-schema-change.md` | Planning-time checklist applied to this Plan's Design section | `REQ-001`, `REQ-002` |

## Acceptance Criteria
- AC-01: Only Episodic events and relations are authoritative Memory data in the canonical shape; the schema and fingerprint tests assert it (`REQ-001`, `REQ-005`).
- AC-02: An old Session DB is archived as one unit with its sidecars and recreated from the canonical DDL; no in-place migration path exists (`REQ-002`).
- AC-03: Extraction produces only canonical event types from Japanese and English evidence, and generic Q&A, unsupported inference, raw tool results, full logs, full code, secrets, and unnecessary personal data are not persisted (`REQ-003`, `REQ-006`).
- AC-04: FTS works without Vector support; an embedding failure leaves canonical events and FTS search intact; exact-hash and near-duplicate dedup, recurrence, and relation links behave as specified (`REQ-004`, `REQ-008`, `REQ-009`).
- AC-05: Injected events stay within the approved count and size, are labeled as past observation, and do not enter conversation history (`REQ-005`, `REQ-010`).
- AC-06: Backup, restore, consistency, and rebuild preserve canonical Episodic data (`REQ-011`, `REQ-012`).
- AC-07: Every test row named in `Implementation Target Files` passes with the canonical shape, and no legacy-token owner outside the fence inventory gains a legacy token (`REQ-003`, `REQ-013`).

## Tests
- Schema and fingerprint tests for the canonical shape: `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` (`REQ-001`, `REQ-005`, `REQ-013`).
- Archive-and-recreate and sidecar-as-one-unit behavior: `tests/db/test_db_maintenance.py`, `tests/db/test_recovery_drill.py` (`REQ-002`, `REQ-013`).
- Extraction in Japanese and English, generic Q&A exclusion, secret and personal-data exclusion: `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_snippet_filter.py` (`REQ-006`, `REQ-013`).
- Exact and near-duplicate dedup, recurrence, and relations: `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_mapper.py` (`REQ-008`, `REQ-013`).
- FTS-only and optional Vector retrieval, hard repository and branch filters, current-session exclusion, ranking: `tests/agent/memory/test_memory_retriever.py` (`REQ-009`, `REQ-013`).
- Injection count and size limits and past-observation labeling: `tests/agent/memory/test_memory_injection_security.py` (`REQ-010`, `REQ-013`).
- Backup, restore, consistency, and rebuild: `tests/db/test_session_consistency.py`, `tests/integration/test_session_recovery.py`, `tests/deploy/test_init_db_schema_gate.py` (`REQ-011`, `REQ-012`, `REQ-013`).
- Configuration key plumbing for the canonical keys: `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/agent/test_agent_factory.py` (`REQ-004`, `REQ-013`).
- Read the validation sequence in `rules/toolchain.md` and the diff-cover threshold in its Completion checklist (`REQ-013`).

## Documentation Impact
N/A for this Plan as a document-only phase: no `docs/*.md` file is modified here. The canonical data model, extraction boundaries, retrieval and degraded modes, recovery behavior, and the `episodic_relations` decision are recorded by the Agent spec task scope in `docs/00_index.md`'s Document References by Task, handled by amem009. The ADR invariant matrix entry for `ADR-008 INV-20` and `INV-21` stays `Not verified` until the Integration Test evidence exists; that record is amem010's, and this Plan supplies the testable behavior it names.

## Assumptions
- The canonical schema is defined additively: legacy DDL items (`memories`, `memories_fts`, `memories_vec`, the `semantic` CHECK alternative, `pinned`, `memory_links`) remain until the amem008 cutover, so the fence test and its inventory pass unchanged and no destructive removal happens before ADR-008 Decision Detail 27 is satisfied.
- The canonical event DTO and its hit shape are defined in `scripts/agent/memory/models.py` as new symbols (decision recorded in the plan-to-implementation-procedure cycle, 2026-12-01); `scripts/agent/memory/types.py` is read only to confirm the boundary and is not modified, so the legacy `MemoryEntry`, `MemoryHit`, and `MemoryQuery` stay until the amem008 cutover, and the canonical read path uses the new DTO through `scripts/agent/memory/mapper.py`.
- `memory_links` is treated as a legacy artifact. The canonical relation table is named `episodic_relations` in this Plan's Design decision; a rename of the existing table is not used because in-place migration is forbidden.
- The exact canonical column set, index names, and tokenizer details are delegated to the Agent Memory specification; this Plan records only the constraint and index families the Issue names, and no concrete value is invented.
- The approved near-duplicate rule is read as the existing embedding-distance rule plus exact normalized-hash dedup; the threshold value is not changed by this Plan.
- The session-end extraction call site stays at `scripts/agent/session_persister.py`; only the extraction behavior behind it changes.
- Consumer-scan candidates under `scripts/agent/memory/` that implement only the retired surface (`jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`) are not affected by this Plan; they belong to the amem008 cutover.
- `deploy.sh` needs no new `cp` line: `config/agent.toml` is already copied and `tests/` is rsynced. `tools/` is not rsynced by `deploy.sh`, so a tool change is reported as not applicable in `Affected areas`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The exact canonical Episodic column set, index names, and tokenizer rules | `SHARED-003` records the delegation to the Agent Memory specification; no canonical source lists them | Maintainer records the shape in the Agent spec during the amem009 pass; implementation uses only the constraint and index families named by the Issue | False |
| UNK-02 | The approved near-duplicate rule as a canonical rule (hash equality plus which distance rule and threshold) | No approved text names the rule beyond the existing threshold constant | Maintainer approves the rule in the Agent spec; until then the existing threshold is used unchanged | False |
| UNK-03 | The approved injected-event count and size limit | No approved canonical value; only current builder defaults exist | Maintainer approves the values in the Agent spec; this Plan adds the keys without fixing values | False |
| UNK-04 | The approved per-session event limit key name and default | No key exists in `config/agent.toml` | Maintainer approves the key and default; this Plan adds the key through the existing policy plumbing | False |
| UNK-05 | The canonical FTS and Vector table names | `ADR-008` names required FTS and optional Vector without fixing names | Same resolution as UNK-01 through the Agent spec pass | False |
| UNK-06 | Whether the current-session exclusion belongs to the retrieval filter or the injection layer | No canonical source assigns the responsibility | Maintainer records the boundary in the Agent spec; this Plan implements it in the retrieval filter as named by the Issue | False |

No Unknown is `BLOCKING: True`: every one qualifies how a row is verified or documented, and the rows that decide files and symbols are fixed by the Design section.

## Affected areas
`skills/DESIGN.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify | High | 14 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/create_schema.py` | Modify | Medium | 7 | High (96% single author) | not applicable (rsynced) |
| `tools/check_db_separation.py` | Modify | Medium | 9 | High (100% single author) | not applicable (not rsynced) |
| `config/agent.toml` | Modify | Medium | 21 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `scripts/agent/config_dataclasses.py` | Modify | Medium | 14 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/memory/enums.py` | Modify | Medium | 0 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/memory/models.py` | Modify | Medium | 1 | High (83% single author) | not applicable (rsynced) |
| `scripts/agent/memory/mapper.py` | Modify | Medium | 0 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | High | 0 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/memory/sql_constants.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/write_ops.py` | Modify | High | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/store.py` | Modify | High | 3 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | High | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/memory/fts_query.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/rrf.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/scoring.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | High | 1 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/snippet_filter.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | High | 0 | High (90% single author) | not applicable (rsynced) |
| `scripts/db/session_consistency.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery.py` | Modify | High | 9 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/rotation.py` | Modify | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/recovery_verification.py` | Modify | Medium | 9 | High (100% single author) | not applicable (rsynced) |
| `deploy/init_db.sh` | Modify | Medium | 9 | High (100% single author) | not applicable (not rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_memory_boundary.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_mapper.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_extract.py` | Modify | Medium | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_store.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_snippet_filter.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_create_schema.py` | Modify | Medium | 16 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_schema_validation_per_database.py` | Modify | Medium | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_store_impl.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_session_consistency.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_recovery_drill.py` | Modify | Medium | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Medium | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_session_recovery.py` | Modify | Medium | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Medium | 11 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | Medium | 10 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | Medium | 7 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | Medium | 10 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | High | 6 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | 15 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |

## Design
Path B (persisted schema change, more than three affected files).

Canonical shape decision (decided at this Plan's time per the handed-over decision):
- Canonical Session tables are defined additively: `episodic_events` (the table named by the Issue), `episodic_relations` (relation table with event type, resolution state, importance range, and session, turn, and tool-call provenance), required FTS over the canonical event table, and optional Vector. The canonical FTS and Vector table names are recorded as UNK-05 rather than invented here.
- `memory_links` disposition: legacy artifact, not the canonical relation table. A rename is rejected because it is an in-place migration, which the Issue forbids, and because the fence test pins the legacy DDL items until the cutover. `episodic_relations` is the relation table from this Plan forward; `memory_links` is removed in the amem008 cutover. The decision is recorded in the Agent Memory specification during the amem009 pass, per the ADR-008 delegation.
- The legacy DDL items stay present, so the fence test, the deploy gate expectation, and the `check_db_separation.py` inventory continue to pass; `check_db_separation.py` gains the canonical tables, and `deploy/init_db.sh` gains them in the same commit.

Persisted-schema checklist outcomes (`rules/persisted-schema-change.md`): shape fingerprint is derived from the canonical DDL and `assert_matches` refuses a persisted database that deviates, so an old Session DB is archived and recreated rather than migrated; the canonical DDL stays the single source; `sqlite-vec` is loaded only when Episodic Vector support is enabled; no `ATTACH` or schema-qualified cross-store access is introduced; sidecars (WAL and SHM) are archived with the database as one unit.

Consumer scan (`tools/scan_change_consumers.py`, Step 3, candidates only): `memories` 331 candidates across 72 files, `memories_fts` 87 across 36, `memories_vec` 129 across 45, `memory_links` 59 across 26, `pinned` 111-plus across the memory modules, `episodic_events` zero candidates (the schema is new, confirming the Issue). Candidates recorded as target rows: the `scripts/agent/memory/` modules and `scripts/db/` files named in `Implementation Target Files`, the config-plumbing files that own the Memory key (`scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/factory.py`), and the test files that pin the current shape. Candidates recorded as reference rows: `scripts/db/store_protocols.py`, `scripts/db/store_impl.py`, `scripts/db/maintenance.py`, `scripts/db/__init__.py`, `scripts/agent/memory/exceptions.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/rebuild_ops.py`, `scripts/agent/session_persister.py`, `docs/23_agent/agent_11_02_memory-gate-data-model-search.md`. Candidates recorded as `not affected`: the retired-surface modules (`jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`), the `/memory` command files, `scripts/agent/commands/cmd_config_display.py` (it prints the fields it lists explicitly, and a new key is not a retired key), `scripts/agent/services/config_reload.py` (it reads the field registry generically), `docs/*.md`, `implementations/done/*`, and `tests/agent/commands/*` — all owned by the amem008 cutover or documentation-only. Testmon state was used (`.testmondata` 1.4 days old); a missing consumer is not evidence of absence.

Predictable fallout check (Step 3): module size — every target `scripts/` module is under the 24576 B gate at its current size; the smallest headroom is `scripts/db/recovery.py` at 23103 B (1473 B headroom), then `scripts/agent/config_dataclasses.py` at 18072 B (6504 B headroom), so a growth in either is a split-row candidate rather than a silent crossing; the gate is measured per step with `tools/check_module_size.py`. Pinned counts — the pinned assertions are the session DDL fixture set, the `MemoryConfig` field set, the `MemoryEntry` field set, the expected-table inventory in `deploy/init_db.sh`, and the fence test's four enumerations; each is either a target row or unchanged by the additive design. Tool inventory — no tool is added or removed, so `tools/TOOL_DESCRIPTIONS.md` is not affected. Generated blocks — `scripts/agent/memory/` is a generated-reference domain, so `tools/generate_reference_table.py --check` must pass with the generated Agent memory reference block refreshed by the amem009 pass; no target row is added here. Skill size — no covered instruction file gains text.

Validation quality baseline (Step 5, Path B): `radon cc -s` on every Python target returns A for all measured targets; `vulture scripts/ --min-confidence 80` reports no finding inside `scripts/agent/memory/` or `scripts/db/` (11 findings elsewhere); `bandit -r scripts/ -c pyproject.toml` reports 0 high and 0 medium; the diff-cover baseline against `master` at this HEAD measures nothing because the diff is empty (`No lines with coverage information in this diff`, 17305 passed and 4 skipped over `tests/` with the marker filter), so the Plan requires the `rules/toolchain.md` Completion checklist threshold of 90% on changed lines from the first implementation diff onward. Architecture analysis: `lint-imports` reports 9 contracts kept, 0 broken; the `db` layer must not import `agent`, so the canonical event model stays in `scripts/agent/memory/` and the persistence helpers stay in `scripts/db/`. Operational dependency inspection: `fuser` on the production `session.sqlite` reports no process holding the file (exit 1), and `pip-audit` is not run because no dependency upgrade is planned. Historical analysis: `scripts/db/schema_sql.py` (14 commits in 30 days) and `scripts/db/recovery.py` (9) are the highest-churn targets.

## Implementation steps

1. **Phase 1: Canonical schema**
   - [ ] Inventory the current Memory tables, triggers, FTS, Vector tables, and indexes and record the inventory result (`REQ-001`; `scripts/db/schema_sql.py`)
   - [ ] Define the canonical DDL for events, relations, required FTS, optional Vector, the event type, resolution state, and importance constraints, the index set, and UTC defaults (`REQ-001`; `scripts/db/schema_sql.py`)
   - [ ] Keep the existing-drift refusal and archive-and-recreate path for an old Session DB, with sidecars archived as one unit, and no import of legacy rows or JSONL (`REQ-002`; `scripts/db/create_schema.py`, `scripts/db/rotation.py`)

2. **Phase 2: Inventory and configuration alignment**
   - [ ] Add the canonical Session tables to the table-ownership inventory (`REQ-003`; `tools/check_db_separation.py`)
   - [ ] Add the canonical Memory keys for the configurable per-session event limit (`REQ-004`; `config/agent.toml`)
   - [ ] Add the matching dataclass fields (`REQ-004`; `scripts/agent/config_dataclasses.py`)
   - [ ] Read the new keys in the Memory section builder (`REQ-004`; `scripts/agent/config_section_builders.py`)
   - [ ] Add the validator for the new key (`REQ-004`; `scripts/agent/services/config_validators.py`)
   - [ ] Register the new key in the field registry so `/reload` reports it as startup-only (`REQ-004`; `scripts/agent/services/config_field_registry.py`)
   - [ ] Pass the configured limit to the extraction policy (`REQ-004`; `scripts/agent/factory.py`)
   - [ ] Update the deploy gate expected-table inventory in the same commit as Phase 1 (`REQ-003`; `deploy/init_db.sh`)

3. **Phase 3: Canonical event model**
   - [ ] Define the canonical event-type taxonomy, resolution state, and relation type enums without removing the legacy values (`REQ-005`; `scripts/agent/memory/enums.py`)
   - [ ] Define the canonical event DTO with DTO, enum, normalization, and importance-range validation (`REQ-005`, `REQ-007`; `scripts/agent/memory/models.py`)
   - [ ] Map canonical rows to the canonical DTO on the read path (`REQ-009`, `REQ-011`; `scripts/agent/memory/mapper.py`)

4. **Phase 4: Extraction**
   - [ ] Remove Semantic and generic Q&A classification and emit only canonical event types (`REQ-006`; `scripts/agent/memory/extract.py`)
   - [ ] Support Japanese and English evidence, role, neighboring messages, turn structure, and structured tool outcomes; store no raw tool results, full logs, or full code, and infer no unknown root causes (`REQ-006`; `scripts/agent/memory/extract.py`)
   - [ ] Attach session, turn, and tool-call provenance, and reject or redact secrets and unnecessary personal data (`REQ-006`; `scripts/agent/memory/extract.py`, `scripts/agent/memory/snippet_filter.py`)
   - [ ] Enforce the configurable per-session event limit through the existing policy plumbing (`REQ-006`; `scripts/agent/memory/extract.py`, `config/agent.toml`)

5. **Phase 5: Save, FTS, and optional Vector**
   - [ ] Validate DTOs, enum values, and embedding type, dimension, and finite values before save (`REQ-007`; `scripts/agent/memory/models.py`, `scripts/agent/memory/sql_constants.py`)
   - [ ] Save events and the required FTS state consistently, keep Vector optional, and preserve FTS-only events when embedding fails (`REQ-007`; `scripts/agent/memory/write_ops.py`, `scripts/agent/memory/store.py`)

6. **Phase 6: Dedup, relations, and recurrence**
   - [ ] Deduplicate exactly by normalized hash and by the approved near-duplicate rule (`REQ-008`; `scripts/agent/memory/ingestion.py`)
   - [ ] Increment recurrence for the same failure and link resolutions and verification evidence to failures (`REQ-008`; `scripts/agent/memory/write_ops.py`)
   - [ ] Report relation-write failure accurately and expose no manual-write or CRUD API (`REQ-008`; `scripts/agent/memory/write_ops.py`)

7. **Phase 7: Retrieval**
   - [ ] Implement Episodic-only FTS retrieval over the canonical event table with the Japanese and English query builder (`REQ-009`; `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/retriever.py`)
   - [ ] Keep optional Vector and hybrid merge, and record FTS-only degraded mode safely (`REQ-009`, `REQ-010`; `scripts/agent/memory/rrf.py`, `scripts/agent/memory/retriever.py`)
   - [ ] Exclude the current session and apply repository and branch as hard filters (`REQ-009`; `scripts/agent/memory/retriever.py`)
   - [ ] Rank by relevance, recency, resolution state, and recurrence, preferring unresolved failures only when relevant (`REQ-009`; `scripts/agent/memory/scoring.py`)

8. **Phase 8: Injection**
   - [ ] Limit injected events by the approved count and size and label them as past observation, not current policy (`REQ-010`; `scripts/agent/memory/injection.py`, `scripts/agent/memory/snippet_filter.py`)
   - [ ] Keep injected events out of conversation history (`REQ-010`; `scripts/agent/memory/injection.py`)

9. **Phase 9: Consistency, backup, recovery, and rebuild**
   - [ ] Validate event-to-FTS, event-to-Vector, and relation integrity plus enum, importance, embedding dimension, and finite values (`REQ-011`; `scripts/db/session_consistency.py`)
   - [ ] Include canonical Episodic data in the SQLite Online Backup coverage and validate backups after creation, before activation, and after restore (`REQ-012`; `scripts/db/recovery.py`, `scripts/db/recovery_verification.py`)
   - [ ] Keep internal FTS and Vector rebuild operations, recreate embeddings during Vector rebuild, and keep the old index until the replacement completes (`REQ-012`; `scripts/db/rotation.py`)

10. **Phase 10: Test coverage**
    - [ ] Schema and fingerprint tests (`REQ-013`; `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py`)
    - [ ] Store and read-path shape tests (`REQ-013`; `tests/db/test_db_store_impl.py`, `tests/agent/memory/test_memory_store.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_memory_docs_examples.py`)
    - [ ] Extraction tests in Japanese and English with Q&A, secret, and personal-data exclusion (`REQ-013`; `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_snippet_filter.py`)
    - [ ] Dedup, recurrence, and relation tests (`REQ-013`; `tests/agent/memory/test_memory_layer.py`)
    - [ ] Retrieval scoping, hard filter, ranking, and FTS-only tests (`REQ-013`; `tests/agent/memory/test_memory_retriever.py`)
    - [ ] Injection limit and labeling tests (`REQ-013`; `tests/agent/memory/test_memory_injection_security.py`)
    - [ ] Consistency, backup, restore, archive-and-recreate, and gate tests (`REQ-013`; `tests/db/test_session_consistency.py`, `tests/db/test_recovery_drill.py`, `tests/db/test_db_maintenance.py`, `tests/integration/test_session_recovery.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/agent/test_session_memory_boundary.py`)
    - [ ] Config key-plumbing tests: the field set, the builder field set, the reload parity value table, and the policy wiring (`REQ-004`, `REQ-013`; `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/agent/test_agent_factory.py`)

11. **Phase 11: Deployment & Verification**
    - [ ] Run the `rules/toolchain.md` validation sequence and the diff-cover gate after each step (`REQ-013`; `scripts/db/schema_sql.py`)
    - [ ] Hand off to `skills/deploy/SKILL.md` only after the change is committed and pushed; deploying is the user's decision and has an approval gate. No `deploy.sh` change is required (`scripts/` is rsynced and `config/agent.toml` already has a `cp` line) (`REQ-004`; `config/agent.toml`)

### Release units
**Unit**: Canonical schema with its inventories | **Phases**: 1, 2 | **Reason**: `tools/check_db_separation.py` and the `deploy/init_db.sh` expectation read the DDL, so a DDL-only commit fails the gate until the inventory rows land; they are validated as one unit.
**Unit**: Extraction and persistence paths | **Phases**: 4, 5, 6 | **Reason**: removing Semantic and Q&A extraction breaks the pipeline tests until the canonical save and relation write path lands, so the members cannot be validated alone.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/schema_sql.py` | Unit: canonical DDL applied in memory plus fingerprint comparison | `uv run pytest tests/db/test_create_schema.py tests/db/test_schema_validation_per_database.py`, `uv run python tools/check_db_separation.py` | Canonical shape asserted; fence test still passes because the legacy items remain |
| `scripts/db/create_schema.py` | Unit: drift refusal and archive-and-recreate path | `uv run pytest tests/db/test_create_schema.py` | An old shape is refused and archived, not migrated |
| `scripts/db/rotation.py` | Unit: archive covers the database and sidecars as one unit | `uv run pytest tests/db/test_db_maintenance.py` | One archive unit; no partial sidecar |
| `scripts/db/recovery.py`, `scripts/db/recovery_verification.py` | Unit plus integration: backup created, verified, activated, restored | `uv run pytest tests/db/test_recovery_drill.py tests/integration/test_session_recovery.py` | Canonical data survives backup and restore; verification runs at the three points |
| `scripts/db/session_consistency.py` | Unit: relation, FTS, Vector, enum, importance, dimension, finite-value checks | `uv run pytest tests/db/test_session_consistency.py` | Inconsistencies are reported; orphan relations count is reported on the canonical relation table |
| `scripts/agent/memory/` modules | Unit per module behavior plus the pipeline tests | `uv run pytest tests/agent/memory/` | Canonical event types only; FTS-only mode survives embedding failure; hard filters applied; injection labeled as past observation |
| `config/agent.toml`, `scripts/agent/config_dataclasses.py` | Unit: key pluming and pinned field set | `uv run pytest tests/agent/test_config_dataclasses.py` | New key resolves and is validated; existing keys unchanged |
| `tools/check_db_separation.py`, `deploy/init_db.sh` | Gate and deploy gate test | `uv run python tools/check_db_separation.py`, `uv run pytest tests/deploy/test_init_db_schema_gate.py` | Inventory and expectation match the canonical shape |
| Whole plan per step | Full validation sequence | `uv run python tools/run_validation_gates.py` per `rules/toolchain.md` | No new failure; ruff, mypy, bandit, `lint-imports`, pre-commit pass; diff-cover at or above 90% on changed lines |

## Risks
- **Risk**: `scripts/db/schema_sql.py` is the highest-churn target (14 commits in 30 days) and is the DDL source read by the fingerprint, the gate, and the deploy check → **Mitigation**: land the DDL as one independently revertable step with the fingerprint and gate tests, and update the inventories in the same unit.
- **Risk**: the fence test asserts the presence of the legacy DDL items and pins legacy-token owners, so a partial removal in this Plan fails CI → **Mitigation**: the canonical shape is additive; removal is deferred to the amem008 cutover, and files that already carry a legacy token are the only ones allowed to reference it.
- **Risk**: adding canonical tables without updating `tools/check_db_separation.py` or the `deploy/init_db.sh` expectation breaks the CI gate and the deploy pre-deploy check → **Mitigation**: declared as a release unit with Phase 1; the gate test is a target row.
- **Risk**: the shape-fingerprint check refuses a persisted Session DB that deviates, so an existing database cannot be migrated in place → **Mitigation**: archive-and-recreate is the designed path, with the archive covering the sidecars as one unit.
- **Risk**: module growth can cross the 24576 B gate on the largest memory modules → **Mitigation**: measure with `tools/check_module_size.py` at each step; a crossing at amendment time requires a split row rather than a silent growth.
- **Risk**: a Vector or embedding failure could invalidate canonical events if Vector were treated as required → **Mitigation**: FTS-required behavior is asserted by the FTS-only test path, and Vector stays optional.
- **Risk**: the cutover issue amem008 could land before this Plan is implemented, leaving a half-retired surface → **Mitigation**: amem008 is sequenced after amem003, amem005, and amem007 by the closed amem001 map; the fence test prevents a partial removal.
- **Risk**: schema ownership could be exercised twice (here and in the sibling adrr010 issue) → **Mitigation**: the recorded decision assigns the shape to this Plan and the removal to amem008, and adrr010 keeps documentation and the fence test only.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Canonical schema and archive-and-recreate path | Completed | — | 20261202-172557 | Rows 1, 2, 26 Procedure generated this cycle (pass 20261201-222749) |
| 2 | Inventory and configuration alignment | Completed | — | 20261202-172557 | Rows 3, 4, 5, 6, 7, 8, 9, 36 Procedure generated this cycle (pass 20261201-222749) |
| 3 | Canonical event model | Completed | — | 20261202-144124 | Rows 10, 11, 12 Procedure generated this cycle (pass 20261201-222749) |
| 4 | Extraction | In Progress | — | — | Rows 13, 22 Procedure generated this cycle (pass 20261201-222749) |
| 5 | Save, FTS, and optional Vector | Completed | — | 20261202-144124 | Rows 11, 14, 15, 16 Procedure generated this cycle (pass 20261201-222749) |
| 6 | Dedup, relations, and recurrence | Completed | — | 20261202-144124 | Rows 15, 17 Procedure generated this cycle (pass 20261201-222749) |
| 7 | Retrieval | Completed | — | 20261202-144124 | Rows 18, 19, 20, 21 Procedure generated this cycle (pass 20261201-222749) |
| 8 | Injection | Completed | — | 20261202-152529 | Rows 22, 23 Procedure generated this cycle (pass 20261201-222749) |
| 9 | Consistency, backup, recovery, and rebuild | Completed | — | 20261202-162139 | Rows 24, 25, 26, 27 Procedure generated this cycle (pass 20261201-222749) |
| 10 | Test coverage | Completed | — | 20261202-182148 | Rows 28–49 Procedure generated this cycle (pass 20261201-222749) |
| 11 | Deployment & Verification | Completed | 20261202-195131 | 20261202-210936 | Deploy skill run: Phase 1 read-only checks clean, Phase 1b rebuilt the 11 stale binaries, Phase 2 synced and recorded DEPLOYED_REV 869382f0f4434b04690bf4f66262c454b67b8116, Phase 3 started the Event Bus only (agent REPL not started, no service was running), Phase 4 verified health and logs. Persisted stores archived and recreated from the canonical DDL; mdq re-indexed 176 documents / 2687 chunks. The agent binary is left stale against HEAD for a comment-only change (decision: keep as is) |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 11 | The persisted production stores did not match the canonical fingerprint (session missing `episodic_events`, workflow `tool_call_state` columns, eventbus missing `dlq_outbox`, dedup `legacy_or_unverified`, mdq `chunks` columns); no in-place migration exists | Yes — archive-and-recreate per the runbook (`db_03` section 8e); mdq sidecars quarantined and the store re-indexed | 20261202 |
| 11 | `deploy/setup_services.sh` reads the removed top-level `embed_url` key, so the LLM health gate aborted before the Event Bus start; the sandbox fixture was pinned to the same stale key and kept CI green | Yes — the gate reads the canonical `memory_embed_url` key and the fixture writes it (commit `e347f2b4b`) | 20261202 |
| 11 | The Event Bus readiness gate requires `EVENTBUS_AUTH_TOKEN`, which was absent from `/opt/llm/.env` | Yes — generated and appended with operator approval | 20261202 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261201-222749_01_scripts_db_schema_sql.py.md | 1,11 | Procedure | Completed | — | — |
| implementations/20261201-222749_02_scripts_db_create_schema.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261201-222749_03_tools_check_db_separation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_04_config_agent.toml.md | 2,4,11 | Procedure | Completed | — | — |
| implementations/20261201-222749_05_scripts_agent_config_dataclasses.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_06_scripts_agent_config_section_builders.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_07_scripts_agent_services_config_validators.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_08_scripts_agent_services_config_field_registry.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_09_scripts_agent_factory.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_10_scripts_agent_memory_enums.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-222749_11_scripts_agent_memory_models.py.md | 3,5 | Procedure | Completed | — | — |
| implementations/20261201-222749_12_scripts_agent_memory_mapper.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261201-222749_13_scripts_agent_memory_extract.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261201-222749_14_scripts_agent_memory_sql_constants.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-222749_15_scripts_agent_memory_write_ops.py.md | 5,6 | Procedure | Completed | — | — |
| implementations/20261201-222749_16_scripts_agent_memory_store.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261201-222749_17_scripts_agent_memory_ingestion.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261201-222749_18_scripts_agent_memory_fts_query.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261201-222749_19_scripts_agent_memory_rrf.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261201-222749_20_scripts_agent_memory_scoring.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261201-222749_21_scripts_agent_memory_retriever.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261201-222749_22_scripts_agent_memory_snippet_filter.py.md | 4,8 | Procedure | Completed | — | — |
| implementations/20261201-222749_23_scripts_agent_memory_injection.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261201-222749_24_scripts_db_session_consistency.py.md | 9 | Procedure | Completed | — | — |
| implementations/20261201-222749_25_scripts_db_recovery.py.md | 9 | Procedure | Completed | — | — |
| implementations/20261201-222749_26_scripts_db_rotation.py.md | 1,9 | Procedure | Completed | — | — |
| implementations/20261201-222749_27_scripts_db_recovery_verification.py.md | 9 | Procedure | Completed | — | — |
| implementations/20261201-222749_28_tests_db_test_create_schema.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_30_tests_db_test_db_store_impl.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_32_tests_db_test_recovery_drill.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_36_deploy_init_db.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261201-222749_37_tests_agent_test_config_dataclasses.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_39_tests_agent_services_test_config_reload_parity.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_41_tests_agent_test_session_memory_boundary.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_44_tests_agent_memory_test_memory_extract.py.md | 10 | Procedure | Completed | — | — |
| implementations/20261201-222749_47_tests_agent_memory_test_memory_retriever.py.md | 10 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/done/20261127-085931_amem003_episodic-core-recovery.md` (archived by this cycle)
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-211818
- **Evidence revision**: 72b64ed73e8614948f02fe87c078a12ac56f8483
- **Related target files**: `scripts/db/schema_sql.py`, `scripts/db/create_schema.py`, `tools/check_db_separation.py`, `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `scripts/agent/factory.py`, `scripts/agent/memory/enums.py`, `scripts/agent/memory/models.py`, `scripts/agent/memory/mapper.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/sql_constants.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/memory/store.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/rrf.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/agent/memory/injection.py`, `scripts/db/session_consistency.py`, `scripts/db/recovery.py`, `scripts/db/rotation.py`, `scripts/db/recovery_verification.py`, `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py`, `tests/db/test_db_store_impl.py`, `tests/db/test_session_consistency.py`, `tests/db/test_recovery_drill.py`, `tests/db/test_db_maintenance.py`, `tests/integration/test_session_recovery.py`, `tests/deploy/test_init_db_schema_gate.py`, `deploy/init_db.sh`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_session_memory_boundary.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_memory_extract.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_store.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_snippet_filter.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (Schema); the legacy DDL in `scripts/db/schema_sql.py` (Step 2) | `scripts/db/schema_sql.py` | 1, 11 | AC-01 | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (Schema) and Constraints; the drift refusal in `scripts/db/create_schema.py` (Step 2) | `scripts/db/create_schema.py` | 1 | AC-02 | `tests/db/test_create_schema.py` | Confirmed by repository evidence |
| REQ-003 | Derived from confirmed evidence: `tools/check_db_separation.py` and `deploy/init_db.sh` read the DDL (Step 3) | `tools/check_db_separation.py` | 2 | AC-03 | N/A | Derived from confirmed evidence |
| REQ-004 | Derived from confirmed evidence: the Extraction bullet's configurable per-session limit; no such key exists in `config/agent.toml` (Step 3) | `config/agent.toml` | 2, 4, 11 | AC-04 | `tests/agent/test_config_dataclasses.py` | Derived from confirmed evidence |
| REQ-004 | Derived from confirmed evidence: the Extraction bullet's configurable per-session limit; no such key exists in `config/agent.toml` (Step 3) | `scripts/agent/config_dataclasses.py` | 2 | AC-04 | `tests/agent/test_config_dataclasses.py` | Derived from confirmed evidence |
| REQ-004 | Derived from confirmed evidence: the Extraction bullet's configurable per-session limit; no such key exists in `config/agent.toml` (Step 3) | `scripts/agent/config_section_builders.py` | 2 | AC-04 | `tests/agent/test_config_builders.py` | Derived from confirmed evidence |
| REQ-004 | Derived from confirmed evidence: the Extraction bullet's configurable per-session limit; no such key exists in `config/agent.toml` (Step 3) | `scripts/agent/services/config_validators.py` | 2 | AC-04 | `tests/agent/services/test_config_reload_parity.py` | Derived from confirmed evidence |
| REQ-004 | Derived from confirmed evidence: the Extraction bullet's configurable per-session limit; no such key exists in `config/agent.toml` (Step 3) | `scripts/agent/services/config_field_registry.py` | 2 | AC-04 | `tests/agent/services/test_config_reload_parity.py` | Derived from confirmed evidence |
| REQ-004 | Derived from confirmed evidence: the Extraction bullet's configurable per-session limit; no such key exists in `config/agent.toml` (Step 3) | `scripts/agent/factory.py` | 2 | AC-04 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-006 | Required Changes (Extraction); the Semantic keyword classification in `scripts/agent/memory/extract.py` (Step 3) | `scripts/agent/factory.py` | 2 | AC-04 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-005 | Derived from confirmed evidence: DTO and enum validation in `scripts/agent/memory/models.py` plus the ADR-008 DD-24 taxonomy delegation (Step 2) | `scripts/agent/memory/enums.py` | 3 | AC-05 | `tests/agent/memory/test_memory_extract.py` | Derived from confirmed evidence |
| REQ-005 | Derived from confirmed evidence: DTO and enum validation in `scripts/agent/memory/models.py` plus the ADR-008 DD-24 taxonomy delegation (Step 2) | `scripts/agent/memory/models.py` | 3, 5 | AC-05 | `tests/agent/memory/test_memory_docs_examples.py` | Derived from confirmed evidence |
| REQ-007 | Required Changes (Save and relations) | `scripts/agent/memory/models.py` | 3, 5 | AC-05 | `tests/agent/memory/test_memory_docs_examples.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (Retrieval and injection); the permissive branch filter in `scripts/agent/memory/retriever.py` (Step 3) | `scripts/agent/memory/mapper.py` | 3 | AC-04, AC-06 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |
| REQ-011 | Required Changes (Backup and recovery); `check_session_consistency()` (Step 3) | `scripts/agent/memory/mapper.py` | 3 | AC-04, AC-06 | `tests/agent/memory/test_mapper.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes (Extraction); the Semantic keyword classification in `scripts/agent/memory/extract.py` (Step 3) | `scripts/agent/memory/extract.py` | 4 | AC-03 | `tests/agent/memory/test_memory_extract.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (Save and relations) | `scripts/agent/memory/sql_constants.py` | 5 | AC-04 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (Retrieval and injection); the permissive branch filter in `scripts/agent/memory/retriever.py` (Step 3) | `scripts/agent/memory/sql_constants.py` | 5 | AC-04 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (Save and relations) | `scripts/agent/memory/write_ops.py` | 5, 6 | AC-04 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes (Save and relations); the `memory_links` writes in `scripts/agent/memory/write_ops.py` (Step 3) | `scripts/agent/memory/write_ops.py` | 5, 6 | AC-04 | `tests/db/test_db_store_impl.py` | Confirmed by repository evidence |
| REQ-007 | Required Changes (Save and relations) | `scripts/agent/memory/store.py` | 5 | AC-04, AC-06 | `tests/agent/memory/test_memory_store.py` | Confirmed by repository evidence |
| REQ-011 | Required Changes (Backup and recovery); `check_session_consistency()` (Step 3) | `scripts/agent/memory/store.py` | 5 | AC-04, AC-06 | `tests/agent/memory/test_memory_store.py` | Confirmed by repository evidence |
| REQ-008 | Required Changes (Save and relations); the `memory_links` writes in `scripts/agent/memory/write_ops.py` (Step 3) | `scripts/agent/memory/ingestion.py` | 6 | AC-04 | `tests/agent/memory/test_memory_layer.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes (Extraction); the Semantic keyword classification in `scripts/agent/memory/extract.py` (Step 3) | `scripts/agent/memory/fts_query.py` | 7 | AC-04 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (Retrieval and injection); the permissive branch filter in `scripts/agent/memory/retriever.py` (Step 3) | `scripts/agent/memory/fts_query.py` | 7 | AC-04 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (Retrieval and injection); the permissive branch filter in `scripts/agent/memory/retriever.py` (Step 3) | `scripts/agent/memory/rrf.py` | 7 | AC-04 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (Retrieval and injection); the permissive branch filter in `scripts/agent/memory/retriever.py` (Step 3) | `scripts/agent/memory/scoring.py` | 7 | AC-04 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-009 | Required Changes (Retrieval and injection); the permissive branch filter in `scripts/agent/memory/retriever.py` (Step 3) | `scripts/agent/memory/retriever.py` | 7 | AC-04 | `tests/agent/memory/test_memory_retriever.py` | Confirmed by repository evidence |
| REQ-006 | Required Changes (Extraction); the Semantic keyword classification in `scripts/agent/memory/extract.py` (Step 3) | `scripts/agent/memory/snippet_filter.py` | 4, 8 | AC-03, AC-05 | `tests/agent/memory/test_snippet_filter.py` | Confirmed by repository evidence |
| REQ-010 | Required Changes (Retrieval and injection); `InjectionPolicy` in `scripts/agent/memory/injection.py` (Step 3) | `scripts/agent/memory/snippet_filter.py` | 4, 8 | AC-03, AC-05 | `tests/agent/memory/test_snippet_filter.py` | Confirmed by repository evidence |
| REQ-010 | Required Changes (Retrieval and injection); `InjectionPolicy` in `scripts/agent/memory/injection.py` (Step 3) | `scripts/agent/memory/injection.py` | 8 | AC-05 | `tests/agent/memory/test_memory_injection_security.py` | Confirmed by repository evidence |
| REQ-011 | Required Changes (Backup and recovery); `check_session_consistency()` (Step 3) | `scripts/db/session_consistency.py` | 9 | AC-06 | `tests/db/test_session_consistency.py` | Confirmed by repository evidence |
| REQ-012 | Required Changes (Backup and recovery); the Online Backup path in `scripts/db/recovery.py` (Step 2) | `scripts/db/recovery.py` | 9 | AC-06 | `tests/db/test_recovery_drill.py`, `tests/integration/test_session_recovery.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes (Schema) and Constraints; the drift refusal in `scripts/db/create_schema.py` (Step 2) | `scripts/db/rotation.py` | 1, 9 | AC-02 | `tests/db/test_db_maintenance.py` | Confirmed by repository evidence |
| REQ-012 | Required Changes (Backup and recovery); the Online Backup path in `scripts/db/recovery.py` (Step 2) | `scripts/db/recovery_verification.py` | 9 | AC-06 | `tests/db/test_recovery_drill.py` | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/db/test_create_schema.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/db/test_schema_validation_per_database.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/db/test_db_store_impl.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/db/test_session_consistency.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/db/test_recovery_drill.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/db/test_db_maintenance.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/integration/test_session_recovery.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/deploy/test_init_db_schema_gate.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-003 | Derived from confirmed evidence: `tools/check_db_separation.py` and `deploy/init_db.sh` read the DDL (Step 3) | `deploy/init_db.sh` | 2 | AC-03 | `tests/deploy/test_init_db_schema_gate.py` | Derived from confirmed evidence |
| REQ-013 | Testing Expectations | `tests/agent/test_config_dataclasses.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/test_config_builders.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/services/test_config_reload_parity.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/test_agent_factory.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/test_session_memory_boundary.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_mapper.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_memory_docs_examples.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_memory_extract.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_memory_layer.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_memory_store.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_memory_retriever.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_memory_injection_security.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
| REQ-013 | Testing Expectations | `tests/agent/memory/test_snippet_filter.py` | 10 | AC-07 | N/A | Confirmed by repository evidence |
