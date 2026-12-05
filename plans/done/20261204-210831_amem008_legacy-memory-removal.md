## Goal
- Remove the legacy Memory surface (JSONL store, Semantic Memory, pin/unpin, manual CRUD,
  `/memory`, retired configuration keys) in one controlled cutover so that Repository Context
  and Episodic Memory are the only active long-term information paths.

## Priority
Medium

## Scope
- **In-Scope**: the single atomic cutover — the legacy Session DDL items, the legacy-only Agent
  Memory modules, the remaining legacy usage in the shared Memory package modules, the `/memory`
  command definitions, handlers, help category and completion, the retired configuration keys and
  their validators and field-registry entries, the runtime call sites that still read the legacy
  path, the fence test deletion, the removed-name repository scan, and the test, configuration,
  manifest, deploy-inventory changes that the removal requires.
- **Out-of-Scope**: building any replacement capability; EventBus `events.jsonl` removal
  (adrr005); documentation synchronization and the generated-reference block refresh, which
  amem009 owns; the diagnostics move of the `/memory status` content, which amem007 owns; the
  RAG half of `rebuild_fts`; the history-compression message `pinned` flag.
- **Dependencies**: this Plan is sequenced after amem001, amem003, amem005, amem007 and amem002 by
  the closed amem001 cutover map, and after adrr010, whose remaining work is the removal inventory,
  the gate and the fence test. It blocks amem009. The cutover gate is recorded as a prerequisite,
  not as a permission: the issue's claim that no caller still depends on the legacy path is false
  at current source, so this Plan carries caller-rewiring rows instead of assuming the gate holds.
  - **Depends on**: `plans/done/20261201-211818_amem003_episodic-core-recovery.md` | phase all |
    the canonical Episodic shape must exist before the legacy shape is removed; amem003 keeps the
    legacy values until this cutover, so its overlapping rows are follow-up work, not duplicates.
  - **Depends on**: `plans/done/20261201-092430_amem001_memory-impact-cutover-map.md` | phase all |
    supplies the symbol inventory, the retained-utility classification and the test
    Remove/Rewrite/Retain classification used by this Plan.
  - **Depends on**: `issues/20261127-085930_amem002_repository-context-implementation.md` | phase all |
    the issue names Repository Context loading, selection, injection, reload and diagnostics as
    gate members that must pass integration tests before removal.
  - **Depends on**: `issues/20261127-085933_amem005_episodic-retention-policy.md` | phase all |
    retention must pass before the legacy retention path and the retired retention key are removed.
  - **Depends on**: `issues/20261127-085935_amem007_context-budget-diagnostics.md` | phase all |
    budgeting and diagnostics, including the `/memory status` diagnostics half, must pass before the
    command route is removed.
  - **Depends on**: `issues/20261125-103316_adrr010_agent-memory-schema.md` | phase all |
    its Decision Detail 27 gate and its fence test are the removal precondition; the 2026-11-29 owner
    decision assigns the code removal to this Plan and leaves adrr010 documentation, inventory, gate
    and fence test only.

## Background
Bundle item M-01. The legacy surface still exists at the evidence revision
`a61ea792c0d3140be89c808ce82d510701b29099`: `scripts/agent/memory/jsonl_store.py`, `import_ops.py`,
`pin_ops.py`, `rebuild_ops.py` and `config_path.py` are present; `scripts/db/schema_sql.py` still
declares `memories`, `memories_fts`, `memory_links` and `memories_vec`, the `semantic` alternative of
the `memory_type` CHECK (`scripts/db/schema_sql.py:102`) and `pinned` (`scripts/db/schema_sql.py:115`);
`config/agent.toml` still assigns `memory_jsonl_dir`, `memory_retention_days` and `memory_max_pinned`;
`scripts/agent/commands/command_defs_list.py:165` still registers `/memory`. ADR-008 no longer permits
the legacy model, and Decision Detail #27 gates the destructive removal.

## Problem
Removing legacy paths before their replacements are proven creates a broken intermediate state;
keeping them after the cutover creates dual sources of truth, stale APIs, configuration ambiguity and
generated-reference drift. At current source the removal is not yet safe: live callers still depend on
the legacy path (`scripts/agent/factory.py`, `scripts/agent/context.py`,
`scripts/agent/conversation_state_manager.py`, `scripts/agent/repl.py`,
`scripts/agent/startup_prompt_setup.py`, `scripts/agent/services/context_view.py`,
`scripts/agent/session_persister.py`), `scripts/agent/memory/retriever.py` reads `FROM memories`, and
`scripts/agent/memory/sql_constants.py` carries the legacy `memories_fts` counts. The fence test
`tests/tools/test_legacy_memory_surface_inventory.py` asserts the presence of the four layers, so a
partial removal fails CI, and it states that it cannot be ADR-008 INV-22 Agent-half evidence.

## Reason for Change
The gate members named by the issue are demonstrably present for the parts this cycle could verify:
the gate tests `tests/agent/memory`, `tests/db`, `tests/agent/repository_context`,
`tests/integration/test_session_sqlite.py` and `tests/integration/test_session_recovery.py` pass
(1329 passed) and the fence test passes. The removal must now be executed as one change set, because
every remaining legacy reference is either a retired layer or a caller that has to be rewired, and
because `docs/10_adr/adr_01_index.md:224-228` still records INV-20 `Not verified`, INV-21 `Partial`
and INV-22 `Partial` (Agent memory half), which only the cutover can close.

## Implementation Intent
Perform one controlled cutover: verify the gate evidence first, then remove every legacy code,
configuration, CLI, manifest and inventory path in the same change set, rewire the callers that
still read the legacy path to the canonical Repository Context and Episodic paths, delete the fence
test in the same commit as the four layers it enumerates, and replace it with a removed-name scan
that asserts absence instead of presence. Long-term write success must depend only on the SQLite
commit.

## Requirements
- `REQ-001`: the cutover gate is recorded as a prerequisite and its evidence is read back before any
  deletion: Repository Context loading, selection, injection, reload and diagnostics; Episodic
  extraction, save, retrieval, backup, restore, consistency and retention; budgeting and diagnostics;
  Session DB archive-and-recreate; and that no recovery path depends on Memory JSONL.
- `REQ-002`: remove `JsonlMemoryStore`, JSONL writes, the JSONL import path and the legacy index
  rebuild, and the retired configuration key `memory_jsonl_dir`.
- `REQ-003`: remove the Semantic and User Semantic paths, including the `semantic` alternative of the
  `memory_type` CHECK, the Semantic injection policy fields, the legacy importance/pin scoring and the
  `MemoryType` and `SourceType` usage that no longer has a canonical owner.
- `REQ-004`: remove pin and unpin and the manual-write APIs, including the `pinned` Session column and
  the retired keys `memory_max_pinned` and `memory_retention_days`.
- `REQ-005`: make `/memory` an unknown command: remove its `CommandDef`, its handlers, its help
  category, its completion entry and its command-kind enum member.
- `REQ-006`: remove the legacy persisted shape (`memories`, `memories_fts`, `memory_links`,
  `memories_vec`) with the table-ownership inventory, the deploy expected-table list and the
  shape-fingerprint consequence recorded.
- `REQ-007`: remove the legacy-only storage protocols and the dead age-purge path with the package
  exports, obsolete exceptions and unused imports.
- `REQ-008`: rewire the runtime call sites that still read the legacy path so that no startup,
  shutdown, session-end, budget or recovery path depends on removed code.
- `REQ-009`: classify every test against amem001's Remove/Rewrite/Retain decision and add the
  removed-name repository scan that the issue's Testing Expectations require; the fence test is deleted
  in the same commit as the four layers.
- `REQ-010`: prove startup and shutdown without a JSONL directory and that no import of a deleted
  module remains.
- `REQ-011`: keep the retained utilities: the RAG half of `rebuild_fts`, the history-compression
  message `pinned` flag, the shared SQLite, FTS, Vector, backup, recovery and diagnostics utilities.
- `REQ-012`: make long-term write success depend only on the SQLite commit.
- `REQ-013`: refresh the symbol manifest that lists the deleted modules; the documentation and
  generated-reference block sync is amem009's ownership.

## Implementation Target Files
**Freeze status**: Frozen — all 107 rows `Verified` at freeze (2026-12-04). Step 8's Implementation
Target Files Validation passes: `tools/finalize_plan.py` reports no finding, which covers
`tools/backtick_plan_related_tests.py`, `tools/check_workitem_structure.py` and
`tools/audit_plan_target_paths.py`; the rows are in implementation sequence and
`Implementation steps` cites them in 1-indexed row order, and the post-freeze overlap check reports one
overlap, `scripts/db/schema_sql.py` with `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`,
judged compatible under Step 8b (see Assumptions).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify | Remove the four legacy Session DDL items, the `semantic` CHECK alternative and `pinned` | `REQ-006` / AC-06 | Step 2: `memories`, `memories_fts`, `memory_links`, `memories_vec` are still declared; `:102` is the `semantic` alternative, `:115` is `pinned`; the comment at `:83` names `/memory` | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Verified |
| `tests/tools/test_legacy_memory_surface_inventory.py` | Delete | The fence test deletes itself in the same commit as the four layers it enumerates; its own docstring states this | `REQ-009` / AC-09 | Step 2: the four enumerations assert presence, not absence, and the file states it is not INV-22 Agent-half evidence | `tests/tools/test_legacy_memory_surface_inventory.py` | Verified |
| `scripts/db/store_protocols.py` | Modify | Remove `MemoryDeleteStore` and `MemoryDeleteResult` | `REQ-007` / AC-07 | Step 3: the protocol is the legacy cross-table deletion contract for `memories*` | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/db/store_impl.py` | Modify | Remove `SQLiteMemoryDeleteStore` and its `pinned` usage | `REQ-007`, `REQ-012` / AC-07, AC-12 | Step 3 consumer scan: `:188`, `:198`, `:225` carry the legacy `pinned` write and the `memories*` delete | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/db/maintenance.py` | Modify | Remove `prune_old_memories`, the legacy age-purge path | `REQ-004`, `REQ-007` / AC-04, AC-07 | Step 3 consumer scan: zero production callers — `scripts/db/maintenance.py:620` is defined but only `scripts/db/__init__.py:34` re-exports it and `tests/db/test_db_maintenance.py` imports it, so the deprecation rule in `rules/coding.md` is satisfied | `tests/db/test_db_maintenance.py` | Verified |
| `scripts/db/__init__.py` | Modify | Remove the package exports of the deleted protocol, result and purge function | `REQ-007` / AC-07 | Step 3: `:34`, `:63`, `:68`, `:69`, `:87`, `:88`, `:96`, `:110` re-export the legacy names | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/db/session_consistency.py` | Modify | Remove the legacy `memories`/`memory_links` counts from the consistency report | `REQ-006`, `REQ-011` / AC-06, AC-11 | Step 3: `:66`, `:85`, `:90`, `:196-198` read the legacy tables; the file states the legacy orphan count stays reported until the amem008 cutover | `tests/db/test_session_consistency.py` | Verified |
| `tools/check_db_separation.py` | Modify | Remove the four legacy tables from the table-ownership inventory and the `memories_vec` allowlist | `REQ-006` / AC-06 | Step 3: `:70-73` enumerate the legacy tables beside the canonical ones; `:126` holds the `memories_vec` allowlist | `tests/db/test_schema_validation_per_database.py` | Verified |
| `deploy/init_db.sh` | Modify | Remove the four legacy tables from the expected-table list of the shape gate | `REQ-006` / AC-06 | Step 3: `deploy/init_db.sh:48` lists `memories`, `memories_fts`, `memories_vec`, `memory_links` as expected | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `config/agent.toml` | Modify | Remove `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned` | `REQ-002`, `REQ-004` / AC-02, AC-04 | Step 2: the three retired keys are still assigned | `tests/test_production_isolation.py`, `tests/shared/test_config_field_types.py` | Verified |
| `scripts/agent/config_dataclasses.py` | Modify | Remove the `MemoryConfig` fields of the retired keys | `REQ-004` / AC-04 | Step 3: `:252` holds `memory_max_pinned` (`memory_jsonl_dir` at `:235`, `memory_retention_days` at `:250`); the dataclass is pinned by its test | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/config_section_builders.py` | Modify | Remove the reads of the retired keys | `REQ-002`, `REQ-004` / AC-02, AC-04 | Step 3: `:256` reads `memory_jsonl_dir`; `_build_memory_config` maps each retired key to a field | `tests/agent/test_config_builders.py` | Verified |
| `scripts/agent/services/config_validators.py` | Modify | Remove the validators for the retired keys | `REQ-004` / AC-04 | Step 3: `:332` validates `memory_retention_days`, `:399` validates `memory_max_pinned` | `tests/agent/test_config_dataclasses.py` | Verified |
| `scripts/agent/services/config_field_registry.py` | Modify | Remove the retired-key entries from `CONFIG_FIELD_REGISTRY` | `REQ-004` / AC-04 | Step 3: `:57`, `:58` import the retired-key validators; `:287-290` and `:294` are the two entries (`memory_retention_days`, `memory_max_pinned`); `memory_jsonl_dir` has no entry | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `tests/agent/_config_test_defaults.py` | Modify | Remove the retired-key defaults from the shared config test fixture | `REQ-004` / AC-04 | Step 3 consumer scan: amem001 classifies this fixture as Rewrite for the retired keys | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/test_config_dataclasses.py` | Modify | Drop the retired-key fields from the pinned `MemoryConfig` field set | `REQ-004` / AC-04 | Step 3 consumer scan: 17 retired-key and legacy references | `tests/agent/test_config_dataclasses.py` | Verified |
| `tests/agent/test_config_builders.py` | Modify | Drop the retired-key builder assertions | `REQ-002`, `REQ-004` / AC-02, AC-04 | Step 3 consumer scan: 26 references, including `memory_jsonl_dir` | `tests/agent/test_config_builders.py` | Verified |
| `tests/agent/test_removed_config_keys_rejected.py` | Modify | Assert the three retired keys are rejected instead of accepted | `REQ-002`, `REQ-004` / AC-02, AC-04 | Step 3 consumer scan: 15 references to the retired keys | `tests/agent/test_removed_config_keys_rejected.py` | Verified |
| `tests/agent/test_regression_jsonl_config.py` | Modify | Rewrite the JSONL-config regression, which pins `memory_jsonl_dir` | `REQ-002` / AC-02 | Step 3 consumer scan: 31 references; amem001 classifies it as Rewrite | `tests/agent/test_regression_jsonl_config.py` | Verified |
| `tests/shared/test_config_field_types.py` | Modify | Replace the `memory_max_pinned` `strict_int` case with a retained key | `REQ-004` / AC-04 | Step 3: `tests/shared/test_config_field_types.py:110` uses the retired key as a `strict_int` case | `tests/shared/test_config_field_types.py` | Verified |
| `tests/test_production_isolation.py` | Modify | Remove the `memory_jsonl_dir` production-path assertion | `REQ-002` / AC-02 | Step 3: `tests/test_production_isolation.py:52` asserts the retired key | `tests/test_production_isolation.py` | Verified |
| `scripts/agent/memory/jsonl_store.py` | Delete | Remove `JsonlMemoryStore` and all JSONL writes | `REQ-002` / AC-02 | Step 2: the file is an enumerated legacy module; 33 legacy references | `tests/agent/memory/test_jsonl_store.py`, `tests/agent/memory/test_memory_jsonl.py` | Verified |
| `scripts/agent/memory/import_ops.py` | Delete | Remove `import_from_jsonl` and the JSONL import path | `REQ-002` / AC-02 | Step 2: enumerated legacy module; radon grade C at baseline, the largest legacy hit set in the package (42) | `tests/agent/memory/test_import_ops.py` | Verified |
| `scripts/agent/memory/pin_ops.py` | Delete | Remove pin and unpin | `REQ-004` / AC-04 | Step 2: enumerated legacy module; 32 legacy references | `tests/agent/memory/test_import_ops.py` | Verified |
| `scripts/agent/memory/rebuild_ops.py` | Delete | Remove the legacy index rebuild path | `REQ-002` / AC-02 | Step 2: enumerated legacy module; the Memory half of `rebuild_fts` per amem001 | `tests/agent/commands/test_memory_rebuild_guard.py` | Verified |
| `scripts/agent/memory/config_path.py` | Delete | Remove the JSONL directory resolution | `REQ-002` / AC-02 | Step 2: enumerated legacy module; 6 legacy references | `tests/agent/memory/test_config_path.py` | Verified |
| `tests/agent/memory/test_jsonl_store.py` | Delete | The test targets a legacy-only module | `REQ-009` / AC-09 | Step 3 consumer scan: amem001 Remove classification, 35 measured occurrences | `tests/agent/memory/test_jsonl_store.py` | Verified |
| `tests/agent/memory/test_import_ops.py` | Delete | The test targets legacy-only modules | `REQ-009` / AC-09 | Step 3 consumer scan: amem001 Remove classification, 33 measured occurrences | `tests/agent/memory/test_import_ops.py` | Verified |
| `tests/agent/memory/test_memory_jsonl.py` | Delete | The test asserts JSONL write behavior during extraction, deletion and recovery | `REQ-009`, `REQ-010` / AC-09, AC-10 | Step 3 consumer scan: amem001 Remove classification, 31 measured occurrences | `tests/agent/memory/test_memory_jsonl.py` | Verified |
| `tests/agent/memory/test_config_path.py` | Delete | The test targets the retired JSONL directory | `REQ-009` / AC-09 | Step 3 consumer scan: amem001 Remove classification, 15 measured occurrences | `tests/agent/memory/test_config_path.py` | Verified |
| `scripts/agent/memory/exceptions.py` | Modify | Remove the obsolete exceptions that belong only to the retired surface | `REQ-007` / AC-07 | Step 3: `UnknownMemoryTypeError`, `JsonlFormatError` and `MemoryConsistencyError` are named in the module; the embedding and extraction exceptions are retained | `tests/agent/commands/test_memory_consistency.py` | Verified |
| `scripts/agent/memory/__init__.py` | Modify | Remove the package exports of the deleted and retired symbols | `REQ-007` / AC-07 | Step 3: 18 legacy references, including `MemoryType` and `SourceType` exports | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/memory/enums.py` | Modify | Remove `MemoryType` after amem003's canonical enums exist | `REQ-003` / AC-03 | Step 3: amem003 states this file keeps the legacy values until the amem008 cutover | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/types.py` | Modify | Remove the legacy DTOs `MemoryEntry`, `MemoryHit`, `MemoryQuery` and the entry `pinned` flag | `REQ-003`, `REQ-004` / AC-03, AC-04 | Step 3: amem003 states the legacy DTOs stay until the amem008 cutover; the importance-range check lives here | `tests/agent/memory/test_memory_types.py` | Verified |
| `scripts/agent/memory/models.py` | Modify | Remove `JsonlRecord` and `MemoryImportResult` | `REQ-002`, `REQ-007` / AC-02, AC-07 | Step 3: `:101` and `:150` are the JSONL and import DTOs | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `scripts/agent/memory/mapper.py` | Modify | Stop mapping rows to the legacy DTOs | `REQ-003`, `REQ-012` / AC-03, AC-12 | Step 3 consumer scan: shared row-to-`MemoryEntry` conversion used by the read path | `tests/agent/memory/test_mapper.py` | Verified |
| `scripts/agent/memory/extract.py` | Modify | Remove the retired Semantic/Q&A references; at HEAD that is the docstring only | `REQ-003` / AC-03 | Step 3: amem003 replaced classification here, so no code path remains and the row is the docstring at `:9` only (the earlier `:102` citation does not reproduce) | `tests/agent/memory/test_memory_extract.py` | Verified |
| `scripts/agent/memory/ingestion.py` | Modify | Remove JSONL persistence and the Semantic write path | `REQ-002`, `REQ-003` / AC-02, AC-03 | Step 3 consumer scan: 33 legacy references, including `write_semantic` | `tests/agent/memory/test_memory_layer.py` | Verified |
| `scripts/agent/memory/injection.py` | Modify | Remove the Semantic injection policy fields and the pinned top-retrieval path | `REQ-003` / AC-03 | Step 3: `:102`, `:105` hold `max_semantic` and `format_prefix_semantic`; `:131-142` retrieve pinned semantic entries | `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `scripts/agent/memory/scoring.py` | Modify | Remove the legacy importance and pin scoring | `REQ-003`, `REQ-004` / AC-03, AC-04 | Step 3: `:11` imports the legacy DTO and `:51` scores a `MemoryEntry` | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/sql_constants.py` | Modify | Remove the legacy `memories`/`memories_fts` statements | `REQ-003`, `REQ-006` / AC-03, AC-06 | Step 3 consumer scan: 11 legacy references beside the canonical statements | `tests/db/test_db_store_impl.py` | Verified |
| `scripts/agent/memory/retriever.py` | Modify | Remove the `FROM memories` read path | `REQ-003`, `REQ-006` / AC-03, AC-06 | Step 2 deviation: `scripts/agent/memory/retriever.py:332` still reads `FROM memories` | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `scripts/agent/memory/store.py` | Modify | Remove the legacy read path and the Memory half of `rebuild_fts` | `REQ-003`, `REQ-006`, `REQ-011` / AC-03, AC-06, AC-11 | Step 3: `:304` is the `rebuild_ops.rebuild_fts` call that amem001 recorded as `:239` (now the retired `pinned_count` docstring); 60 legacy references | `tests/agent/memory/test_memory_store.py` | Verified |
| `scripts/agent/memory/write_ops.py` | Modify | Remove the manual-write APIs | `REQ-004` / AC-04 | Step 3 consumer scan: 29 legacy references, including the retired-surface writes | `tests/agent/commands/test_memory_data_ops.py` | Verified |
| `scripts/agent/memory/count_ops.py` | Modify | Remove `count_pinned`, `count_prunable` and the per-type legacy counters | `REQ-004` / AC-04 | Step 3: `:24`, `:33`, `:61` count the retired shape; `scripts/agent/services/context_view.py:186` calls two of them | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `scripts/agent/memory/services.py` | Modify | Remove `MemoryServices` construction state, statistics and the retired shutdown behavior | `REQ-007`, `REQ-010`, `REQ-012` / AC-07, AC-10, AC-12 | Step 3: 19 legacy references; `on_session_stop` at `:88` is the only lifecycle method and no `close` or `shutdown` exists | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Drop the legacy-shape assertions and the semantic-group cases | `REQ-003`, `REQ-009` / AC-03, AC-09 | Step 3 consumer scan: 63 measured legacy references | `tests/agent/memory/test_memory_retriever.py` | Verified |
| `tests/agent/memory/test_memory_store.py` | Modify | Drop the legacy `memories*` fixtures | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3 consumer scan: 75 measured legacy references | `tests/agent/memory/test_memory_store.py` | Verified |
| `tests/agent/memory/test_memory_layer.py` | Modify | Drop `write_semantic` and the JSONL persistence assertions | `REQ-002`, `REQ-003`, `REQ-009` / AC-02, AC-03, AC-09 | Step 3 consumer scan: 75 measured legacy references | `tests/agent/memory/test_memory_layer.py` | Verified |
| `tests/agent/memory/test_memory_types.py` | Modify | Drop the retired-DTO and `pinned`-flag assertions | `REQ-003`, `REQ-004`, `REQ-009` / AC-03, AC-04, AC-09 | Step 3 consumer scan: 10 measured legacy references | `tests/agent/memory/test_memory_types.py` | Verified |
| `tests/agent/memory/test_regression_memory_branch.py` | Modify | Drop the legacy branch and semantic assertions | `REQ-003`, `REQ-009` / AC-03, AC-09 | Step 3 consumer scan: 22 measured legacy references | `tests/agent/memory/test_regression_memory_branch.py` | Verified |
| `tests/agent/memory/test_mapper.py` | Modify | Drop the legacy-DTO mapping assertions | `REQ-003`, `REQ-009` / AC-03, AC-09 | Step 3 consumer scan: 12 measured legacy references | `tests/agent/memory/test_mapper.py` | Verified |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Drop the `memories_vec` fixture assertions | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3 consumer scan: 4 measured legacy references | `tests/agent/memory/test_memory_vec_session.py` | Verified |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Drop the semantic-injection assertions | `REQ-003`, `REQ-009` / AC-03, AC-09 | Step 3 consumer scan: 20 measured legacy references | `tests/agent/memory/test_memory_injection_security.py` | Verified |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Replace the retired-DTO examples with the canonical shape | `REQ-003`, `REQ-009` / AC-03, AC-09 | Step 3 consumer scan: 8 measured legacy references | `tests/agent/memory/test_memory_docs_examples.py` | Verified |
| `tests/agent/memory/test_injection.py` | Modify | Remove the `MemoryType.SEMANTIC` grouping and semantic-group cases | `REQ-003`, `REQ-009` / AC-03, AC-09 | Step 3 consumer scan: `:16` imports `MemoryType`, `:160-182` assert the semantic group | `tests/agent/memory/test_injection.py` | Verified |
| `scripts/agent/factory.py` | Modify | Remove the `MemoryServices` and `JsonlMemoryStore` construction | `REQ-002`, `REQ-008` / AC-02, AC-08 | Step 2 deviation: `:45-49` and `:190-206` build the legacy services; the issue claims no caller remains, which is false at current source | `tests/agent/test_agent_factory.py` | Verified |
| `scripts/agent/context.py` | Modify | Remove the retired services slot and the memory-degraded state fields | `REQ-008` / AC-08 | Step 3 consumer scan: `:51` holds `MemoryServices`, `:116-117` hold `memory_disabled` and `memory_warning_shown` | `tests/agent/test_context.py` | Verified |
| `scripts/agent/conversation_state_manager.py` | Modify | Remove the memory-injection path and the degraded-warning behavior | `REQ-008` / AC-08 | Step 3 consumer scan: `:21` and `:137-175` read the retired services and state | `tests/agent/test_conversation_state_manager.py` | Verified |
| `scripts/agent/repl.py` | Modify | Remove the memory-disabled warning shown after startup | `REQ-008`, `REQ-010` / AC-08, AC-10 | Step 3 consumer scan: `:125` and `:180-187` read the retired state and the session-end persist path | `tests/agent/test_agent_repl_tool_exec.py` | Verified |
| `scripts/agent/startup_prompt_setup.py` | Modify | Remove the memory startup path and its failure classification | `REQ-008`, `REQ-010` / AC-08, AC-10 | Step 3 consumer scan: `:12`, `:37`, `:52`, `:72-78` — startup still injects the memory block and marks `memory_disabled` | `tests/agent/test_startup_prompt_setup.py` | Verified |
| `scripts/agent/startup_validation.py` | Modify | Remove the mirrored memory-failure classification comment and its severity case | `REQ-008`, `REQ-010` / AC-08, AC-10 | Step 3 consumer scan: `:44` mirrors `PromptSetup._classify_memory_failure()` | `tests/agent/test_startup_severity_classification.py` | Verified |
| `scripts/agent/session_persister.py` | Modify | Remove the session-end memory persist call so write success depends only on the SQLite commit | `REQ-008`, `REQ-012` / AC-08, AC-12 | Step 3 consumer scan: `:45` imports the retired model and `:448-456` route session-end persistence through the retired services | `tests/agent/test_session_memory_boundary.py` | Verified |
| `scripts/agent/services/context_view.py` | Modify | Remove the memory status formatting that calls the retired counters | `REQ-004`, `REQ-008` / AC-04, AC-08 | Step 3 consumer scan: `:184-190` and `:282` format the memory status line from `count_by_type` and `count_entries` | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `tests/agent/test_agent_factory.py` | Modify | Remove the legacy service construction assertions | `REQ-008`, `REQ-009` / AC-08, AC-09 | Step 3 consumer scan: 30 measured legacy references | `tests/agent/test_agent_factory.py` | Verified |
| `tests/agent/test_context.py` | Modify | Remove the retired services slot and memory-state defaults | `REQ-008`, `REQ-009` / AC-08, AC-09 | Step 3 consumer scan: the fixture builds `memory_disabled`; only prose otherwise | `tests/agent/test_context.py` | Verified |
| `tests/agent/test_conversation_state_manager.py` | Modify | Remove the `memory_disabled` assertion at `tests/agent/test_conversation_state_manager.py:236` | `REQ-008`, `REQ-009` / AC-08, AC-09 | Step 3 consumer scan: executable reference to the retired state field | `tests/agent/test_conversation_state_manager.py` | Verified |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify | Remove the memory-warning dispatch path covered by the REPL session flow | `REQ-008`, `REQ-010` / AC-08, AC-10 | Step 3 consumer scan: the session-start and session-end flow is exercised here | `tests/agent/test_agent_repl_tool_exec.py` | Verified |
| `tests/agent/test_startup.py` | Modify | Remove the pinned-notes injection regression that asserts the retired memory block | `REQ-003`, `REQ-009`, `REQ-010` / AC-03, AC-09, AC-10 | Step 3 consumer scan: `:67-78` assert that the pinned-notes block is not injected | `tests/agent/test_startup.py` | Verified |
| `tests/agent/test_startup_prompt_setup.py` | Modify | Remove the memory-setup fixture and the pinned-notes regression | `REQ-003`, `REQ-008`, `REQ-009` / AC-03, AC-08, AC-09 | Step 3 consumer scan: `:44`, `:48`, `:62` build the retired state, `:136` is the pinned-notes regression, and `:18` imports the retained `snippet_filter` constants and stays | `tests/agent/test_startup_prompt_setup.py` | Verified |
| `tests/agent/test_startup_severity_classification.py` | Modify | Remove the memory-failure severity case | `REQ-008`, `REQ-009`, `REQ-010` / AC-08, AC-09, AC-10 | Step 3 consumer scan: 2 measured references, the mirrored classification | `tests/agent/test_startup_severity_classification.py` | Verified |
| `tests/agent/test_session_memory_boundary.py` | Modify | Rebuild the boundary test on the canonical shape and remove the manual-write assertions | `REQ-004`, `REQ-008`, `REQ-009`, `REQ-012` / AC-04, AC-08, AC-09, AC-12 | Step 3 consumer scan: `:22-24` import the retired store, types and write functions; `:21` imports the canonical `RelationType` and stays | `tests/agent/test_session_memory_boundary.py` | Verified |
| `scripts/agent/commands/registry.py` | Modify | Remove the `/memory` dispatch so the name dispatches as an unknown command | `REQ-005` / AC-05 | Step 3 consumer scan: `:17`, `:36`, `:61` route `/memory` to `cmd_memory.py` | `tests/agent/commands/test_command_registry_dispatch.py` | Verified |
| `scripts/agent/commands/cmd_memory.py` | Delete | Remove the `/memory` handler and its help category contribution | `REQ-005` / AC-05 | Step 2: a named command file of the legacy route; 16 legacy references | `tests/agent/commands/test_cmd_memory.py` | Verified |
| `scripts/agent/commands/memory_status.py` | Delete | Remove the command half; the diagnostics content belongs to amem007 | `REQ-005` / AC-05 | Step 2: a named command file; amem001 classifies the embedding and circuit half as move-to-diagnostics owned by amem007 | `tests/agent/commands/test_memory_status.py` | Verified |
| `scripts/agent/commands/memory_data_ops.py` | Delete | Remove the manual CRUD handlers | `REQ-004`, `REQ-005` / AC-04, AC-05 | Step 2: a named command file; 43 legacy references | `tests/agent/commands/test_memory_data_ops.py` | Verified |
| `scripts/agent/commands/memory_rebuild_ops.py` | Delete | Remove the legacy rebuild handlers | `REQ-002`, `REQ-005` / AC-02, AC-05 | Step 2: a named command file; consumer of `rebuild_ops` | `tests/agent/commands/test_memory_rebuild_guard.py` | Verified |
| `scripts/agent/commands/command_defs_list.py` | Modify | Remove the `/memory` `CommandDef` block, which also removes its completion entry | `REQ-005` / AC-05 | Step 2: `:165` registers `name="/memory"`; completion is derived from this file per amem001 | `tests/agent/commands/test_command_def_sync.py` | Verified |
| `scripts/agent/commands/enums.py` | Modify | Remove `CommandKind.MEMORY` and `MemoryAction` | `REQ-005` / AC-05 | Step 2: `:14` declares `MEMORY = "memory"`, `:24` declares `MemoryAction` | `tests/agent/commands/test_command_defs.py` | Verified |
| `tests/agent/commands/test_cmd_memory.py` | Delete | The test targets the deleted route and handlers | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 consumer scan: amem001 Remove classification, 24 measured occurrences | `tests/agent/commands/test_cmd_memory.py` | Verified |
| `tests/agent/commands/test_agent_cmd_memory.py` | Delete | The test targets the deleted route and handlers | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 consumer scan: amem001 Remove classification, 41 measured occurrences | `tests/agent/commands/test_agent_cmd_memory.py` | Verified |
| `tests/agent/commands/test_memory_status.py` | Delete | The test targets the deleted status handler | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 consumer scan: amem001 Remove classification, 23 measured occurrences | `tests/agent/commands/test_memory_status.py` | Verified |
| `tests/agent/commands/test_memory_data_ops.py` | Delete | The test targets the deleted manual-CRUD handlers | `REQ-004`, `REQ-005`, `REQ-009` / AC-04, AC-05, AC-09 | Step 3 consumer scan: amem001 Remove classification, 39 measured occurrences | `tests/agent/commands/test_memory_data_ops.py` | Verified |
| `tests/agent/commands/test_memory_rebuild_guard.py` | Delete | The test targets the deleted rebuild handlers | `REQ-002`, `REQ-005`, `REQ-009` / AC-02, AC-05, AC-09 | Step 3 consumer scan: amem001 Remove classification, 11 measured occurrences | `tests/agent/commands/test_memory_rebuild_guard.py` | Verified |
| `tests/agent/commands/test_memory_consistency.py` | Delete | The test targets the retired consistency path through `MemoryConsistencyError` | `REQ-007`, `REQ-009` / AC-07, AC-09 | Step 3 consumer scan: amem001 Remove classification, 45 measured occurrences | `tests/agent/commands/test_memory_consistency.py` | Verified |
| `tests/agent/commands/test_removed_commands.py` | Modify | Add `/memory` to `_REMOVED_REJECTION_NAMES` so the removed name dispatches as unknown | `REQ-005` / AC-05 | Step 3 predictable fallout check: `:129-135` pins the removed-name tuple and does not list `/memory`, so the issue's unknown-`/memory` criterion has no test today | `tests/agent/commands/test_removed_commands.py` | Verified |
| `tests/agent/commands/test_cmd_registry_note_removal.py` | Modify | Replace the `len(memory_cmds) == 1` pin, which is the assertion that fails first | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 predictable fallout check: `tests/agent/commands/test_cmd_registry_note_removal.py:158` pins the old count | `tests/agent/commands/test_cmd_registry_note_removal.py` | Verified |
| `tests/agent/commands/test_command_def_sync.py` | Modify | Remove the `/memory` command-def sync assertion | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 3 measured occurrences | `tests/agent/commands/test_command_def_sync.py` | Verified |
| `tests/agent/commands/test_command_defs.py` | Modify | Remove the command-kind assertion for the retired category | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 consumer scan: amem001 Rewrite classification | `tests/agent/commands/test_command_defs.py` | Verified |
| `tests/agent/commands/test_command_arg_parsing.py` | Modify | Remove the retired action parsing cases | `REQ-004`, `REQ-005`, `REQ-009` / AC-04, AC-05, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 2 measured occurrences | `tests/agent/commands/test_command_arg_parsing.py` | Verified |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Remove the retired-key display assertion | `REQ-004`, `REQ-009` / AC-04, AC-09 | Step 3 consumer scan: 9 measured references, including the display of `memory_jsonl_dir` | `tests/agent/commands/test_agent_cmd_config.py` | Verified |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Remove the patched `agent.memory.count_ops` targets and the memory status line | `REQ-004`, `REQ-008`, `REQ-009` / AC-04, AC-08, AC-09 | Step 3 consumer scan: `:18` imports `_format_memory_status` and `:572-575`, `:724-725` patch the removed `agent.memory.count_ops` functions | `tests/agent/commands/test_agent_cmd_context.py` | Verified |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Remove the retired-key parity cases | `REQ-004`, `REQ-009` / AC-04, AC-09 | Step 3 consumer scan: 5 measured references through the field registry | `tests/agent/services/test_config_reload_parity.py` | Verified |
| `tests/db/test_db_store_impl.py` | Modify | Remove the `MemoryDeleteStore` and legacy-table fixture assertions | `REQ-006`, `REQ-007`, `REQ-009` / AC-06, AC-07, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 19 measured references | `tests/db/test_db_store_impl.py` | Verified |
| `tests/db/test_db_maintenance.py` | Modify | Remove the `prune_old_memories` cases | `REQ-004`, `REQ-007`, `REQ-009` / AC-04, AC-07, AC-09 | Step 3 consumer scan: `:32` imports the removed function; amem001 Rewrite classification | `tests/db/test_db_maintenance.py` | Verified |
| `tests/db/test_create_schema.py` | Modify | Assert the canonical shape without the four legacy tables | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 3 measured references | `tests/db/test_create_schema.py` | Verified |
| `tests/db/test_schema_validation_per_database.py` | Modify | Replace the pinned `CHECK(memory_type IN ('semantic','episodic'))` snippet | `REQ-003`, `REQ-006`, `REQ-009` / AC-03, AC-06, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, the drift matrix for the session database | `tests/db/test_schema_validation_per_database.py` | Verified |
| `tests/db/test_session_consistency.py` | Modify | Remove the orphan `memory_links` case | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3 consumer scan: `tests/db/test_session_consistency.py:280`, `:372` insert into `memory_links` | `tests/db/test_session_consistency.py` | Verified |
| `tests/db/test_recovery_drill.py` | Modify | Remove the `memories_vec` fixture assertion | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 1 measured reference | `tests/db/test_recovery_drill.py` | Verified |
| `tests/integration/test_session_sqlite.py` | Modify | Remove the legacy-table assertions from the integration fixtures | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 8 measured references | `tests/integration/test_session_sqlite.py` | Verified |
| `tests/integration/test_session_recovery.py` | Modify | Remove the orphan-relation and backup fixtures built on `memory_links`; this run is also the gate evidence that no recovery path depends on Memory JSONL (`REQ-001`) | `REQ-001`, `REQ-006`, `REQ-009`, `REQ-011` / AC-01, AC-06, AC-09, AC-11 | Step 3 consumer scan: amem001 Rewrite classification, 3 measured references | `tests/integration/test_session_recovery.py` | Verified |
| `tests/integration/test_standard_config_integration.py` | Modify | Remove the retired-key assertions | `REQ-002`, `REQ-004`, `REQ-009` / AC-02, AC-04, AC-09 | Step 3 consumer scan: amem001 Rewrite classification, 3 measured references | `tests/integration/test_standard_config_integration.py` | Verified |
| `tests/integration/test_rag_llm_integration.py` | Modify | Remove the semantic-scoring assertions while keeping the retained RAG half | `REQ-003`, `REQ-009`, `REQ-011` / AC-03, AC-09, AC-11 | Step 3 consumer scan: 8 measured references, of which the RAG usage is retained | `tests/integration/test_rag_llm_integration.py` | Verified |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Remove the legacy `memories` and `memory_links` fixture inserts; the expected-table names come from the DDL and the `deploy/init_db.sh` expectation comment, so this file has no literal legacy entry to remove | `REQ-006`, `REQ-009` / AC-06, AC-09 | Step 3: `:165-166` and `:184` insert into the legacy tables in the fixture; the expected-table assertion at `:344-346` reads the expectation comment through `:305-316` | `tests/deploy/test_init_db_schema_gate.py` | Verified |
| `tests/tools/test_check_command_contracts.py` | Modify | Keep the contract check active for the removed name instead of asserting the exemption table | `REQ-005`, `REQ-009` / AC-05, AC-09 | Step 3 predictable fallout check: `tests/tools/test_check_command_contracts.py:155` asserts `/memory` is not contract-exempt | `tests/tools/test_check_command_contracts.py` | Verified |
| `registry/manifests/memory_api.yaml` | Modify | Remove the manifest entries of the deleted modules | `REQ-013` / AC-13 | Step 3 predictable fallout check: the manifest lists 80 files, so a module deletion drifts `generate_reference_table.py --check`; amem009 owns the generated block itself | `tests/tools/test_generate_reference_table.py` | Verified |
| `tests/tools/test_removed_memory_surface_scan.py` | Create | New removed-name repository scan that asserts absence of the retired names outside historical records, replacing the fence test's presence assertion | `REQ-009`, `REQ-010` / AC-09, AC-10 | Step 3 deviation: the issue's Testing Expectations name a removed-name repository scan, and no such test exists in `tests/`; the fence test asserts presence only and cannot be INV-22 Agent-half evidence | `tests/tools/test_removed_memory_surface_scan.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file names, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/shared/schema_fingerprint.py` | `assert_matches` is the only mechanism that accepts or refuses a persisted database, so the DDL removal moves the shape fingerprint | `REQ-006`; `scripts/db/schema_sql.py` |
| `scripts/db/create_schema.py` | The existing-drift refusal implements archive-and-recreate for an old Session DB and must be read to state the operator consequence | `REQ-006`; `scripts/db/schema_sql.py` |
| `scripts/agent/memory/embedding_client.py` | Recorded as a legacy-token owner by the fence inventory but holds no retired symbol; it must be shown unaffected rather than deleted | `REQ-011` |
| `scripts/agent/memory/fts_query.py` | Consumer-scan candidate with zero retired-symbol references; recorded as `not affected` | `REQ-011` |
| `scripts/agent/memory/rrf.py` | Consumer-scan candidate with zero retired-symbol references; recorded as `not affected` | `REQ-011` |
| `scripts/agent/memory/snippet_filter.py` | Holds `build_memory_block`, called from `scripts/agent/startup_prompt_setup.py:12`, `scripts/agent/conversation_state_manager.py:21` and `scripts/agent/llm_turn_runner.py:31`; recorded as `not affected` and retained | `REQ-008`, `REQ-011` |
| `scripts/agent/llm_turn_runner.py` | Uses `MEMORY_BLOCK_HEADER` for budget attribution and is not a retired-path consumer; recorded as `not affected` | `REQ-008`, `REQ-011` |
| `scripts/agent/history_selection_policy.py` | The `pinned` hits there (`:68`, `:152`, `:214`) are the history-compression message flag, which amem001 retains as a feature outside Memory | `REQ-011` |
| `scripts/shared/types.py` | The message-level `pinned` flag at `:27` is retained; it must not be read as the retired column | `REQ-011` |
| `scripts/agent/message_schema.py` | Carries the retained message `pinned` flag at `:31-34` | `REQ-011` |
| `scripts/agent/services/rag_maintenance_service.py` | `:50` is the retained RAG half of `rebuild_fts` | `REQ-011` |
| `scripts/db/rag_consistency.py` | `:214`, `:232` are the retained RAG half of `rebuild_fts` | `REQ-011` |
| `scripts/agent/commands/cmd_session.py` | `:178`, `:184`, `:446` are the retained RAG half of `rebuild_fts` | `REQ-011` |
| `scripts/db/episodic_retention.py` | The canonical retention owner from amem005; it shows that `prune_old_memories` is not the retention path | `REQ-004`, `REQ-011` |
| `scripts/agent/repository_context/framing.py` | The canonical replacement for the retired injection path; the caller rewiring must not re-create a second framing owner | `REQ-008` |
| `scripts/agent/commands/cmd_config_display.py` | Records `memory_jsonl_dir` as a fence legacy-token owner; it prints only the fields it lists, so it is `not affected` once the key is removed | `REQ-002`, `REQ-011` |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Decision Detail #27 gates the destructive removal; INV-20 to INV-22 are the invariants this cutover closes | `REQ-001`, `REQ-006` |
| `docs/10_adr/adr_01_index.md` | Records INV-20 `Not verified`, INV-21 `Partial` and INV-22 `Partial` at `:224-228`, which only the cutover evidence can change | `REQ-001` |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `SHARED-003` is still `open` and is the governance record referenced by the fence test | `REQ-001`, `REQ-009` |
| `rules/persisted-schema-change.md` | The planning checklist applied to the DDL removal | `REQ-006` |

## Acceptance Criteria
- `AC-01`: the cutover gate evidence exists before any deletion is performed, and is read back from
  the gate test run rather than assumed (`REQ-001`).
- `AC-02`: JSONL storage, JSONL import, JSONL writes and `memory_jsonl_dir` do not exist in current
  code or configuration (`REQ-002`).
- `AC-03`: Semantic Memory, the `semantic` CHECK alternative and the `MemoryType` usage do not exist
  in current code (`REQ-003`).
- `AC-04`: pin and unpin, manual Memory CRUD, the `pinned` Session column and the retired keys
  `memory_max_pinned` and `memory_retention_days` do not exist (`REQ-004`).
- `AC-05`: `/memory` is an unknown command: no `CommandDef`, no handler, no help category, no
  completion entry, no command-kind member (`REQ-005`).
- `AC-06`: `memories`, `memories_fts`, `memory_links` and `memories_vec` are absent from the canonical
  DDL, the table-ownership inventory, the deploy expected-table list and the tests that pin them
  (`REQ-006`).
- `AC-07`: no retired protocol, exception, package export or unused import remains
  (`REQ-007`).
- `AC-08`: no startup, shutdown, session-end, budget, display or recovery path depends on removed
  code, and no module imports a deleted module (`REQ-008`, `REQ-010`).
- `AC-09`: every test is consistent with amem001's Remove/Rewrite/Retain classification, the fence test
  is deleted in the same commit as the four layers, and the removed-name scan passes
  (`REQ-009`).
- `AC-10`: startup and shutdown run without a JSONL directory (`REQ-010`).
- `AC-11`: the retained utilities are unchanged: the RAG half of `rebuild_fts`, the message-level
  `pinned` flag, and the shared SQLite, FTS, Vector, backup, recovery and diagnostics utilities
  (`REQ-011`).
- `AC-12`: long-term write success is reported only from the SQLite commit (`REQ-012`).
- `AC-13`: the symbol manifest no longer lists deleted modules; the documentation and generated-block
  sync is left to amem009 (`REQ-013`).

## Tests
- `REQ-009`: startup and shutdown without a JSONL directory; unknown `/memory` command; removed-name
  repository scan; no import of a deleted module; Session DB and Memory integration tests; no JSONL
  writes during extraction, deletion, retention or recovery.
- `REQ-005`: `tests/agent/commands/test_removed_commands.py` must reject `/memory` as a removed name,
  which is the only test today that pins a removed-name tuple.
- `REQ-009`, `REQ-006`: the pinned-count and pinned-snippet tests named in the target table
  (`tests/agent/commands/test_cmd_registry_note_removal.py:158`,
  `tests/db/test_schema_validation_per_database.py:242`, `tests/deploy/test_init_db_schema_gate.py:344-346`,
  `tests/test_production_isolation.py:52`, `tests/shared/test_config_field_types.py:110`) are the
  assertions that fail first, so each is a target row.
- `REQ-011`: the Retain classification is preserved unchanged:
  `tests/agent/services/test_rag_maintenance_persistence.py`, `tests/db/test_rag_consistency.py`,
  `tests/db/test_sqlite_helper.py`, `tests/shared/test_schema_fingerprint.py`, `tests/rag/test_fts_sync.py`,
  `tests/rag/test_fts_fallback.py`, `tests/agent/commands/test_agent_cmd_session.py`,
  `tests/agent/services/test_rag_index_integrity.py`.
- `REQ-003`, `REQ-004`, `REQ-006`, `REQ-008`, `REQ-012`: the Rewrite classification is carried by the
  test rows of the target table; the `not affected` homonyms are recorded in `Design` and are not
  modified.
- `REQ-001`, `REQ-009`: the gate run of this cycle is the baseline: `tests/agent/memory`, `tests/db`,
  `tests/agent/repository_context`, `tests/integration/test_session_sqlite.py` and
  `tests/integration/test_session_recovery.py` reported 1329 passed, and the fence test passed before
  its deletion. It also passes at the current revision: the planning aid
  `tools/scan_legacy_test_references.py` takes its retired names as arguments, so it is not itself an
  inventory owner.
- `REQ-009`: the counts quoted in the test rows are the summed literal occurrences of amem001's
  18-symbol set in each file, re-measured at the evidence revision with
  `rg -o -F <symbol> <file> | wc -l`. Nine of them differ from amem001 as written
  (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:423-430`) because those values did
  not reproduce; two of amem001's own values still do not reproduce at the current revision —
  `tests/agent/commands/test_cmd_memory.py` (23 as written, 24 measured) and
  `tests/agent/commands/test_memory_status.py` (18 as written, 23 measured) — which is documentation
  drift in amem001, not a change in this Plan's scope. The Remove/Rewrite/Retain classification itself
  is taken from amem001 verbatim. `tools/scan_legacy_test_references.py` measures per-line executable
  hits, a different measure used only to confirm a real executable dependency rather than path prose.

## Documentation Impact
- `N/A` for this Plan's own rows: amem009 owns the documentation sync. The removed contracts must
  disappear from the current specifications and from the generated reference block named by
  `docs/00_index.md`'s task mapping for the Memory module, and historical records stay accurate.
  This Plan changes no `docs/*.md` file, so `tools/run_validation_gates.py` has no docs row for it
  beyond the generated-block check recorded in `Validation plan`.
- `REQ-013`: the manifest row is this Plan's; the generated block it feeds is regenerated by amem009,
  which this Plan blocks.

## Assumptions
- The cutover gate is treated as a prerequisite: `docs/10_adr/adr_01_index.md` still records INV-20
  `Not verified`, INV-21 `Partial` and INV-22 `Partial` (Agent memory half), so the gate must be
  satisfied by the implementation cycle, not by this Plan.
- amem008 owns the single atomic cutover; adrr010 keeps only document corrections, the removal
  inventory, the gate and the fence test (issue Unresolved Questions, decision recorded 2026-11-29).
- amem003's overlapping target rows are follow-up work rather than duplicates, because amem003
  explicitly keeps the legacy values until the amem008 cutover (`scripts/db/schema_sql.py`,
  `scripts/agent/memory/enums.py`, `models.py`, `mapper.py`, `extract.py`, `sql_constants.py`,
  `scripts/agent/factory.py`, `config/agent.toml`, `scripts/agent/config_dataclasses.py`,
  `scripts/agent/config_section_builders.py`). This is judged compatible under Step 8b; the post-freeze overlap check
  (`uv run python tools/check_plan_target_overlaps.py --plan <this plan>`) reports no overlap, which is
  expected because that tool compares only active `plans/` documents and amem003 is under
  `plans/done/`, so the judgment rests on reading amem003's frozen rows.
- The post-freeze overlap check names `scripts/db/schema_sql.py` in this Plan and in
  `plans/20261203-094337_auditsql004_audit-intent-before-dispatch.md`. The overlap is compatible: that
  Plan's row is `Verify only` on the `tool_call_state.state` CHECK and changes no DDL item, while this
  Plan removes the four legacy Memory tables. The recorded sequencing is that this Plan moves the shape
  fingerprint, so auditsql004's statement that no persisted-schema change is triggered holds only for its
  own change; its schema-gate expectation is read against the post-cutover shape.
- `memory_links` is a legacy artifact, not the canonical relation table: `episodic_relations` is
  canonical from amem003 forward, so `memory_links` is removed here without a rename.
- `pinned` is retired only as the Session column and the memory-entry flag; the message-level flag used
  by history selection is a feature outside Memory and is retained (amem001).
- The RAG half of `rebuild_fts` is retained; only the Memory half is removed (amem001).
- Completion is derived from `scripts/agent/commands/command_defs_list.py`, so removing the `/memory`
  `CommandDef` removes the completion entry with no separate owner (amem001).
- The Session DB policy stays archive-and-recreate; no in-place migration is introduced, and the
  production Session DB holds zero rows in the four legacy tables, so no row disposition decision is
  required by `rules/persisted-schema-change.md` item 7.
- The fence test is designed to be deleted in the same commit as the four layers it enumerates, so its
  replacement scan test is the only removed-name evidence after the cutover.
- Companion coverage deviation recorded during the procedure pass: `tools/append_plan_work_items.py` allows at
  most one companion per document, so the second qualifying companion test row of an owner gets its own
  document. Rows 20 and 21 (named only by row 10) and rows 27 and 29 (named only by row 22) qualify under
  `plan-to-implementation-procedure` condition (2) but are generated as standalone documents, so the pass is
  84 documents rather than 80 and rows 10 and 22 carry no companion. This is the tool's cap, not a change to
  the frozen rows.
- `Blast Radius` values in `Affected areas` come from the dependency graphing recorded in `Design`.
- `Churn (30d)` and `Bus Factor` were measured over the last 30 days and over six months at the
  evidence revision; single-author files are reported as `High`.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Disposition of the persisted production JSONL file `/opt/llm/memory/memories.jsonl` (64 B, one `delete` line) at the cutover: archive, delete, or leave as an orphaned operator file | No policy names the disposition of a retired data file; `rules/persisted-schema-change.md` covers persisted schema, not a retired sidecar file | Owner decision before implementation; the Plan cannot choose because deletion of production data is not this Plan's action | False |
| UNK-02 | Operator action for existing Session DB files that will fail the shape fingerprint after the DDL removal moves it | The current production `/opt/llm/db/session.sqlite` holds zero rows in the four legacy tables, but its shape already contains them, so it will not match the post-cutover fingerprint | Operator archive-and-recreate per ADR-008 Decision Detail 22, with the `/session export` precondition of `rules/persisted-schema-change.md`; confirm before the deploy hand-off | False |
| UNK-03 | Whether the open dependency Plans are complete enough for the gate to be satisfied: amem002 is still in `issues/`; amem003 row 4, amem005 row 5, amem007 row 7 are not `Completed` | The gate members named by the issue (Repository Context, retention, budgeting, diagnostics) are not all `Completed` in their Plans | Read back the Execution Status rows at implementation time; `plan-to-implementation-procedure` re-checks the open rows before generating procedures | False |
| UNK-04 | Owner of the `/memory status` diagnostic content after the route is removed | amem007 names diagnostics as its scope but names no diagnostics owner for embedding and circuit state; amem001 recorded this as its own open question (`UNK-05`) | amem007's Plan decides; this Plan deletes the command half only | False |
| UNK-05 | Database-lock state of the production stores at planning time | `fuser` is not installed on this host, so the lock check required by `skills/issue-to-plan/workflow-path-b.md` could not be run; the event bus process is running | Run the check at implementation time with the tool available, or record it as not run per the rule | False |
| UNK-06 | Whether the removed-name scan test must be registered as a tool gate row | `rules/tool-gates.md` has no row for a repository-name scan test, and no `tools/` tool is added by this Plan | Confirm against `rules/tool-gates.md` during implementation; if a checker tool is created it also needs its `tools/TOOL_DESCRIPTIONS.md` row | False |

## Affected areas
`rules/skill-runtime.md` Change-impact table, extended with `Churn (30d)` and `Bus Factor`
columns. The `File` column here MUST be a subset of `Implementation Target Files`'
rows — this table analyzes change-impact risk for those same files; it is not a
separate scope-of-record.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/db/schema_sql.py` | Modify | High | 14 | High (96% single author) | not applicable (rsynced) |
| `tests/tools/test_legacy_memory_surface_inventory.py` | Delete | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/db/store_protocols.py` | Modify | High | 1 | High (86% single author) | not applicable (rsynced) |
| `scripts/db/store_impl.py` | Modify | High | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/db/maintenance.py` | Modify | High | 7 | High (96% single author) | not applicable (rsynced) |
| `scripts/db/__init__.py` | Modify | Low | 5 | High (88% single author) | not applicable (rsynced) |
| `scripts/db/session_consistency.py` | Modify | High | 4 | High (100% single author) | not applicable (rsynced) |
| `tools/check_db_separation.py` | Modify | Medium | 12 | High (100% single author) | not applicable (not rsynced) |
| `deploy/init_db.sh` | Modify | Medium | 10 | High (100% single author) | not applicable (not rsynced) |
| `config/agent.toml` | Modify | High | 24 | High (98% single author) | existing cp line at deploy/deploy.sh:152; no change needed |
| `scripts/agent/config_dataclasses.py` | Modify | High | 19 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/config_section_builders.py` | Modify | High | 14 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_validators.py` | Modify | High | 11 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/services/config_field_registry.py` | Modify | High | 14 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/_config_test_defaults.py` | Modify | Low | 8 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_dataclasses.py` | Modify | Low | 11 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_config_builders.py` | Modify | Low | 18 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_removed_config_keys_rejected.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_regression_jsonl_config.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/shared/test_config_field_types.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/test_production_isolation.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/jsonl_store.py` | Delete | High | 1 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/import_ops.py` | Delete | High | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/pin_ops.py` | Delete | Medium | 4 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/rebuild_ops.py` | Delete | High | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/config_path.py` | Delete | High | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_jsonl_store.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_import_ops.py` | Delete | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_jsonl.py` | Delete | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_config_path.py` | Delete | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/exceptions.py` | Modify | High | 0 | High (75% single author) | not applicable (rsynced) |
| `scripts/agent/memory/__init__.py` | Modify | Low | 0 | High (80% single author) | not applicable (rsynced) |
| `scripts/agent/memory/enums.py` | Modify | High | 1 | High (88% single author) | not applicable (rsynced) |
| `scripts/agent/memory/types.py` | Modify | High | 0 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/models.py` | Modify | High | 2 | High (86% single author) | not applicable (rsynced) |
| `scripts/agent/memory/mapper.py` | Modify | High | 1 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/extract.py` | Modify | High | 1 | High (89% single author) | not applicable (rsynced) |
| `scripts/agent/memory/ingestion.py` | Modify | High | 3 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/memory/injection.py` | Modify | High | 2 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/memory/scoring.py` | Modify | Medium | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/sql_constants.py` | Modify | High | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/retriever.py` | Modify | High | 2 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/memory/store.py` | Modify | High | 4 | High (94% single author) | not applicable (rsynced) |
| `scripts/agent/memory/write_ops.py` | Modify | High | 6 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/count_ops.py` | Modify | High | 2 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/memory/services.py` | Modify | High | 3 | High (93% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_retriever.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_store.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_layer.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_types.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_regression_memory_branch.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_mapper.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_vec_session.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_injection_security.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_memory_docs_examples.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/memory/test_injection.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/factory.py` | Modify | Medium | 6 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/context.py` | Modify | High | 8 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/conversation_state_manager.py` | Modify | High | 5 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/repl.py` | Modify | Medium | 6 | High (92% single author) | not applicable (rsynced) |
| `scripts/agent/startup_prompt_setup.py` | Modify | Medium | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/startup_validation.py` | Modify | Medium | 13 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/session_persister.py` | Modify | High | 7 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/services/context_view.py` | Modify | High | 4 | High (89% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_factory.py` | Modify | Low | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_context.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_conversation_state_manager.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_agent_repl_tool_exec.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_prompt_setup.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_startup_severity_classification.py` | Modify | Low | 5 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/test_session_memory_boundary.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `scripts/agent/commands/registry.py` | Modify | High | 2 | High (96% single author) | not applicable (rsynced) |
| `scripts/agent/commands/cmd_memory.py` | Delete | High | 2 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/memory_status.py` | Delete | High | 3 | High (91% single author) | not applicable (rsynced) |
| `scripts/agent/commands/memory_data_ops.py` | Delete | Medium | 6 | High (95% single author) | not applicable (rsynced) |
| `scripts/agent/commands/memory_rebuild_ops.py` | Delete | Medium | 6 | High (93% single author) | not applicable (rsynced) |
| `scripts/agent/commands/command_defs_list.py` | Modify | High | 6 | High (97% single author) | not applicable (rsynced) |
| `scripts/agent/commands/enums.py` | Modify | Medium | 1 | High (86% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_memory.py` | Delete | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_memory.py` | Delete | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_memory_status.py` | Delete | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_memory_data_ops.py` | Delete | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_memory_rebuild_guard.py` | Delete | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_memory_consistency.py` | Delete | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_removed_commands.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_cmd_registry_note_removal.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_def_sync.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_defs.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_command_arg_parsing.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_config.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/commands/test_agent_cmd_context.py` | Modify | Low | 4 | High (100% single author) | not applicable (rsynced) |
| `tests/agent/services/test_config_reload_parity.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_store_impl.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_db_maintenance.py` | Modify | Low | 10 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_create_schema.py` | Modify | Low | 16 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_schema_validation_per_database.py` | Modify | Low | 6 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_session_consistency.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/db/test_recovery_drill.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_session_sqlite.py` | Modify | Low | 0 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_session_recovery.py` | Modify | Low | 3 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_standard_config_integration.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/integration/test_rag_llm_integration.py` | Modify | Low | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/deploy/test_init_db_schema_gate.py` | Modify | Low | 12 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_check_command_contracts.py` | Modify | Low | 1 | High (100% single author) | not applicable (rsynced) |
| `registry/manifests/memory_api.yaml` | Modify | Medium | 7 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_removed_memory_surface_scan.py` | Create | Low | N/A (new) | N/A (new) | not applicable (rsynced) |

## Design
Path B classification (more than three target files, symbol removal across callers, tests,
configuration and inventory). All four analyses were run against the target set at the evidence
revision.

### Architecture analysis

```bash
rg "^from|^import" scripts/agent/memory/*.py | sort -u
uv run lint-imports
cat .importlinter
```

- Import-linter: 10 contracts KEPT, 0 broken (575 files, 3919 dependencies). No contract names
  `agent.memory` as a source module, so deleting the package cannot break a declared boundary; the
  `shared-is-leaf`, `db-only-uses-shared` and `agent-no-mdq` contracts are unaffected.
- `grimp` via `tools/scan_import_graph.py agent.memory`: fan-in 0 on the package node, fan-out 13, no
  cycles. Fan-in 0 is not evidence of no callers: callers import submodules directly, so consumers must
  be enumerated by submodule, not by the package node. This is the reason the caller-rewiring rows exist.

### Dependency graphing

- `scripts/agent/memory/` package node consumers by submodule: `count_ops`
  (`scripts/agent/services/context_view.py:186`, `tests/agent/commands/test_agent_cmd_context.py`),
  `models` (`scripts/agent/session_persister.py:45`), `services` (`scripts/agent/context.py:51`,
  `scripts/agent/factory.py:45-49`), `snippet_filter` (retained, three call sites), `exceptions`
  (`scripts/db/session_consistency.py`, `scripts/agent/shared/exceptions.py` docstring), `enums`
  (`scripts/agent/shared/enums.py` docstring).
- Runtime call sites outside the legacy files, which are the deviation from the issue's claim that no
  caller still depends on the legacy path: `scripts/agent/startup_prompt_setup.py:12`,
  `scripts/agent/llm_turn_runner.py:31`, `scripts/agent/conversation_state_manager.py:21`,
  `scripts/agent/context.py:51`, `scripts/agent/services/context_view.py:186`,
  `scripts/agent/session_persister.py:45`, `scripts/agent/factory.py:45-49` and `:190-206`.
- Read paths that still name the legacy shape: `scripts/agent/memory/retriever.py:332` (`FROM memories`)
  and `scripts/agent/memory/sql_constants.py` (`memories_fts` counts).
- `Blast Radius` rule, applied to every target row by `tools/fill_blast_radius.py`: High when
  `grimp` direct fan-in names more than one owner module, Medium when it names exactly one, Low
  when fan-in is 0 or the row is a test, since no production module imports a test. A target the
  graph cannot name (`tools/check_db_separation.py`, `deploy/init_db.sh`,
  `registry/manifests/memory_api.yaml`) is a single-owner inventory, configuration or gate file,
  so Medium, except `config/agent.toml`, which more than one owner module reads
  (`scripts/shared/config_loader.py`, `scripts/agent/services/config_validators.py`).
  The 36 High rows are `scripts/db/schema_sql.py`, `scripts/db/store_protocols.py`,
  `scripts/db/store_impl.py`, `scripts/db/maintenance.py`, `scripts/db/session_consistency.py`,
  `config/agent.toml`, `scripts/agent/config_dataclasses.py`,
  `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`,
  `scripts/agent/services/config_field_registry.py`, `scripts/agent/memory/jsonl_store.py`,
  `scripts/agent/memory/import_ops.py`, `scripts/agent/memory/rebuild_ops.py`,
  `scripts/agent/memory/config_path.py`, `scripts/agent/memory/exceptions.py`,
  `scripts/agent/memory/enums.py`, `scripts/agent/memory/types.py`, `scripts/agent/memory/models.py`,
  `scripts/agent/memory/mapper.py`, `scripts/agent/memory/extract.py`,
  `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/injection.py`,
  `scripts/agent/memory/sql_constants.py`, `scripts/agent/memory/retriever.py`,
  `scripts/agent/memory/store.py`, `scripts/agent/memory/write_ops.py`,
  `scripts/agent/memory/count_ops.py`, `scripts/agent/memory/services.py`, `scripts/agent/context.py`,
  `scripts/agent/conversation_state_manager.py`, `scripts/agent/session_persister.py`,
  `scripts/agent/services/context_view.py`, `scripts/agent/commands/registry.py`,
  `scripts/agent/commands/cmd_memory.py`, `scripts/agent/commands/memory_status.py`,
  `scripts/agent/commands/command_defs_list.py`. `scripts/agent/memory/__init__.py` and
  `scripts/db/__init__.py` are Low because the package node has fan-in 0, which is the same
  graph limitation recorded above: callers import submodules directly.

### Consumer scan (Step 3, candidates only)

Run with `uv run python tools/scan_change_consumers.py --seed <seed>` once per changed symbol; the testmon
state was used (`.testmondata` 0.4 days old at the time of the scan, 1.4 days old at the amem001 pass).
A missing consumer is not evidence of absence. Direct and testmon candidates were grouped as target
rows, reference rows or `not affected`. The per-test-file counts quoted in the target rows are
amem001's 18-symbol literal sums re-measured at the evidence revision; `uv run python
tools/scan_legacy_test_references.py` was used alongside them to separate executable references (import
statements, `patch("...")` targets, name literals) from docstring or comment path prose, so a prose-only
homonym is not recorded as a dependency. The tool takes its names as arguments, so it carries no retired
name itself and is not an inventory owner.

| Seed | Candidates | Recorded as |
|---|---|---|
| `JsonlMemoryStore` | 162 `scripts/`, 275 `tests/` across the whole surface at the cycle pass; 16 `scripts/`, 98 `tests/`, 8 testmon for this seed | Target rows: `scripts/agent/memory/jsonl_store.py`, `import_ops.py`, `factory.py`, `__init__.py` |
| `import_from_jsonl` | 3 `scripts/`, 6 `tests/` | Target rows: `scripts/agent/memory/import_ops.py`, `tests/agent/memory/test_import_ops.py` |
| `count_pinned` | 5 `scripts/`, 4 `tests/` | Target row: `scripts/agent/memory/count_ops.py` |
| `memory_links` | 59 candidates across 26 files; no defining Python module, so patch/import and testmon categories skipped | Target rows: `scripts/db/schema_sql.py`, `scripts/db/session_consistency.py`, `tools/check_db_separation.py`, `deploy/init_db.sh`, `tests/db/test_session_consistency.py:280` and `tests/db/test_session_consistency.py:372`, `tests/deploy/test_init_db_schema_gate.py:184` |
| `pinned` | 111-plus candidates; no defining Python module | Target rows: the retired column and entry flag; `not affected`: `scripts/shared/types.py:27`, `scripts/agent/message_schema.py:31-34`, `scripts/agent/history_selection_policy.py:68`, the connection pinning in `scripts/mcp_servers/bounded_fetch.py` and `scripts/mcp_servers/web_search/search_provider.py`, `scripts/rag/ingestion/crawler_utils.py`, `scripts/agent/workflow/state_store.py:271` |
| `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned` | no defining Python module, patch/import and testmon skipped | Target rows: `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `tests/test_production_isolation.py:52`, `tests/shared/test_config_field_types.py:110` |
| `prune_old_memories` | 6 `scripts/`, 16 `tests/`, 46 testmon | Target row: `scripts/db/maintenance.py` — zero production callers, only the re-export and the test import |
| `build_memory_block` | 5 `scripts/`, 12 `tests/`, 10 testmon | `not affected`: `scripts/agent/memory/snippet_filter.py` is retained, so `scripts/agent/startup_prompt_setup.py:12` and `scripts/agent/conversation_state_manager.py:21` keep the import; the retired group is the Semantic grouping in `scripts/agent/memory/injection.py`, not the framing |
| `MemoryServices` | 36 `scripts/`, 12 `tests/`, 2 testmon | Target rows: `scripts/agent/memory/services.py`, `scripts/agent/context.py`, `scripts/agent/factory.py` |
| testmon candidates | 12 files | Recorded as `not affected`: `scripts/agent/orchestrator.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/llm_turn_runner.py`, `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/rrf.py`, `scripts/agent/memory/embedding_client.py`, `scripts/agent/memory/snippet_filter.py`, `scripts/db/__init__.py` (export only), `tests/agent/commands/test_command_modules_import.py`, `tests/agent/commands/test_command_registry_consistency.py`, `tests/agent/commands/test_command_registry_dispatch.py`, `tests/db/test_write_gate.py` — path prose only or export-only, except the rows already listed |

### Predictable fallout check (Step 3)

- Module size: no `scripts/` or `tools/` target gains code — every change is a deletion or a reduction —
  so the 32768 B gate is `not affected`; the largest existing test files are already above it as test
  files, which the gate does not cover (`tests/agent/memory/test_memory_store.py` 54204 B,
  `tests/agent/memory/test_memory_layer.py` 50343 B, `tests/agent/memory/test_memory_retriever.py` 44071 B).
- Skill size: `not affected`: this Plan writes no covered instruction file.
- Pinned counts: `tests/agent/commands/test_cmd_registry_note_removal.py:158` pins
  `len(memory_cmds) == 1` and is the first failing assertion; `tests/agent/commands/test_removed_commands.py:129-135`
  pins the removed-name tuple and lacks `/memory`; `tests/deploy/test_init_db_schema_gate.py:184`,
  `tests/test_production_isolation.py:52`, `tests/shared/test_config_field_types.py:110`,
  `tests/tools/test_check_command_contracts.py:155` and the fence test's four enumerations each pin the
  old inventory. Every one is a target row.
- Tool inventory: `not affected`: no `tools/*.py` is added or removed, so `tools/TOOL_DESCRIPTIONS.md`
  has no row for this Plan.
- Generated blocks: `registry/manifests/memory_api.yaml` is a target row; the generated block
  `docs/23_agent/agent_11_04_memory-module-reference-generated.md` is regenerated only by
  `uv run python tools/generate_reference_table.py --manifests` and is amem009's row, never hand-edited.

### Persisted schema check (`rules/persisted-schema-change.md`)

- Item 1: no version store exists for the Session database (the migration runner, registry and marker
  tables were removed by compatrm004 and adrrev005), so the item is historical context and does not apply.
- Item 2: the DDL removal changes tables and constraints, so it moves the shape fingerprint. Existing
  Session databases that still contain the four legacy tables will fail `assert_matches` and are refused;
  the operator archives and recreates them per ADR-008 Decision Detail 22. Recorded as UNK-02.
- Items 3, 4, 5, 6: no rebuild, no `NOT NULL` addition, no registered migration text, no registry pin
  — `not affected`, except the pin tests listed in the predictable fallout check.
- Item 7: production data was inspected: `/opt/llm/db/session.sqlite` holds 0 rows in `memories`,
  `memories_fts`, `memory_links`, `episodic_events` and `episodic_relations`, so no row disposition
  decision is required; the only persisted artifact needing a decision is the JSONL file, recorded as
  UNK-01.
- The scratch-database recipe is run at implementation time only, never against a database under
  `/opt/llm/`.

### Operational dependency inspection

- `ss -tnp` and `ss -ltnpH 'sport = :<PORT>'` are available; `fuser` is not installed, so the
  required database-file lock check could not be run and is recorded as not run (UNK-05). The event bus
  process is running, so the DB files must be checked before the archive-and-recreate hand-off.
- `pip-audit` is not installed, so no dependency upgrade is planned and the vulnerability scan is
  `not affected`. `pyan3`, `universal-ctags` and `git-fame` are not installed; `grimp`, `networkx`,
  `pydeps`, `ast-grep`, `radon`, `vulture`, `bandit`, `diff-cover` and `uv run lint-imports` are.

### Validation quality baseline

- `radon cc -s` over the Python targets: maximum grade C at `scripts/agent/memory/import_ops.py` and
  `scripts/agent/commands/memory_data_ops.py`; grade B at `store_impl.py`, `maintenance.py`, `write_ops.py`,
  `store.py`, `pin_ops.py`, `mapper.py`, `jsonl_store.py`, `injection.py`, `extract.py`. Deletion lowers
  complexity, so no split row is required.
- `vulture scripts/ --min-confidence 80`: 11 findings, none inside the Memory files; the Memory dead-code
  findings are the removal itself, which the issue already names.
- `bandit -r scripts/ -c pyproject.toml`: 45 low, 4 medium, 45 `nosec` suppressions; no target file gains
  a new suppression.
- `diff-cover` baseline: "No lines with coverage information in this diff" at the evidence revision
  because nothing has been changed yet; `coverage.xml` is present and diff-cover 10.3.0 is installed. The
  Plan must raise coverage of the changed lines to the `rules/toolchain.md` section 7 threshold, recorded
  in the Validation plan.

### Design decisions

- Fence test disposition (issue Test-Design item `test_legacy_memory_inventory_gate` does not exist
  anywhere in the repository): the fence test asserts presence and states that it cannot be INV-22
  Agent-half evidence, so deleting it leaves no removed-name evidence. Decision: add
  `tests/tools/test_removed_memory_surface_scan.py`, a scan test that asserts absence of the retired
  names outside historical records over the same scan roots as the fence test (`scripts`, `config`,
  `deploy`, `tools`) and excludes `docs/`, which amem009 owns. Alternative rejected: keep the fence test
  and invert its assertions, because the fence test is adrr010's frozen row and its docstring states it is
  deleted in the same commit as the four layers.
- Caller rewiring boundary: the callers keep the canonical owners. `scripts/agent/memory/snippet_filter.py`
  (redaction and framing) is retained, so the three `snippet_filter` call sites are not rewired; only the
  retired services, the degraded state fields and the retired counters are removed. The budget attribution
  in `scripts/agent/llm_turn_runner.py` already separates Repository Context from Episodic Memory and is
  not affected.
- Command-kind enum disposition: `CommandKind.MEMORY` and `MemoryAction` have no runtime consumer found by
  the scan, so they are removed with the route rather than re-pointed at the canonical taxonomy.
- Retained half recorded as `not affected`: `scripts/db/__init__.py` keeps the canonical exports; only the
  retired names are removed.

## Implementation steps
Each step description MUST cite the exact file path(s) it touches by referencing rows
of `Implementation Target Files` above — do not restate file-level detail
independently of that frozen table. Write each cited path in backticks. A step is a top-level numbered item (a Phase); its
checklist items are sub-tasks, and the Execution Status table has one row per step.
Cite rows of `Implementation Target Files` in 1-indexed row order; the step sequence MUST
match the table's row order.

1. **Phase 1: Gate evidence and the persisted DDL layer**
   - [ ] `REQ-001`: read back the cutover gate evidence before any deletion (gate test run, ADR-008
     Decision Detail #27, `docs/10_adr/adr_01_index.md:224-228` statuses); no file is modified by this
     step, so no target row is cited. Stop if the gate does not hold.
   - [ ] `REQ-006`: remove the four legacy DDL items, the `semantic` CHECK alternative and `pinned` from
     `scripts/db/schema_sql.py` (row 1), including the comment that names `/memory`.
   - [ ] `REQ-009`: delete `tests/tools/test_legacy_memory_surface_inventory.py` (row 2) in the same commit
     as rows 1, 15-19, 30 and 33, as its docstring requires.
2. **Phase 2: Shared storage access and table-ownership inventory**
   - [ ] `REQ-007`: remove `MemoryDeleteStore` and `MemoryDeleteResult` from
     `scripts/db/store_protocols.py` (row 3).
   - [ ] `REQ-007`, `REQ-012`: remove `SQLiteMemoryDeleteStore` and its `pinned` usage from
     `scripts/db/store_impl.py` (row 4).
   - [ ] `REQ-004`, `REQ-007`: remove `prune_old_memories` from `scripts/db/maintenance.py` (row 5), after
     the zero-caller `rg` re-check required by `rules/coding.md`.
   - [ ] `REQ-007`: remove the retired names from `scripts/db/__init__.py` (row 6).
   - [ ] `REQ-006`, `REQ-011`: remove the legacy `memories` and `memory_links` counts from
     `scripts/db/session_consistency.py` (row 7).
   - [ ] `REQ-006`: remove the four legacy tables and the `memories_vec` allowlist from
     `tools/check_db_separation.py` (row 8).
   - [ ] `REQ-006`: remove the four legacy tables from the expected-table list of `deploy/init_db.sh`
     (row 9).
3. **Phase 3: Retired configuration keys**
   - [ ] `REQ-002`, `REQ-004`: remove the three retired keys from `config/agent.toml` (row 10).
   - [ ] `REQ-004`: remove the `MemoryConfig` fields from `scripts/agent/config_dataclasses.py` (row 11).
   - [ ] `REQ-002`, `REQ-004`: remove the retired key reads from `scripts/agent/config_section_builders.py`
     (row 12).
   - [ ] `REQ-004`: remove the retired validators from `scripts/agent/services/config_validators.py`
     (row 13).
   - [ ] `REQ-004`: remove the retired entries from `scripts/agent/services/config_field_registry.py`
     (row 14).
   - [ ] `REQ-004`: update `tests/agent/_config_test_defaults.py` (row 15),
     `tests/agent/test_config_dataclasses.py` (row 16), `tests/agent/test_config_builders.py` (row 17),
     `tests/agent/test_removed_config_keys_rejected.py` (row 18),
     `tests/agent/test_regression_jsonl_config.py` (row 19),
     `tests/shared/test_config_field_types.py` (row 20) and `tests/test_production_isolation.py` (row 21).
4. **Phase 4: Legacy-only Agent Memory modules and their tests**
   - [ ] `REQ-002`: delete `scripts/agent/memory/jsonl_store.py` (row 22).
   - [ ] `REQ-002`: delete `scripts/agent/memory/import_ops.py` (row 23).
   - [ ] `REQ-004`: delete `scripts/agent/memory/pin_ops.py` (row 24).
   - [ ] `REQ-002`: delete `scripts/agent/memory/rebuild_ops.py` (row 25).
   - [ ] `REQ-002`: delete `scripts/agent/memory/config_path.py` (row 26).
   - [ ] `REQ-009`: delete the Remove-classified tests `tests/agent/memory/test_jsonl_store.py` (row 27),
     `tests/agent/memory/test_import_ops.py` (row 28), `tests/agent/memory/test_memory_jsonl.py` (row 29),
     `tests/agent/memory/test_config_path.py` (row 30).
   - [ ] `REQ-007`: remove the obsolete exceptions from `scripts/agent/memory/exceptions.py` (row 31) and
     the retired exports from `scripts/agent/memory/__init__.py` (row 32).
5. **Phase 5: Remaining legacy usage in the shared Memory package**
   - [ ] `REQ-003`: remove `MemoryType` from `scripts/agent/memory/enums.py` (row 33) and the legacy DTOs
     and entry flag from `scripts/agent/memory/types.py` (row 34) and `scripts/agent/memory/models.py`
     (row 35).
   - [ ] `REQ-003`, `REQ-012`: stop mapping rows to the legacy DTOs in `scripts/agent/memory/mapper.py`
     (row 36).
   - [ ] `REQ-003`: remove the Semantic classification remnants from `scripts/agent/memory/extract.py`
     (row 37), `scripts/agent/memory/ingestion.py` (row 38), `scripts/agent/memory/injection.py` (row 39)
     and `scripts/agent/memory/scoring.py` (row 40).
   - [ ] `REQ-003`, `REQ-006`: remove the legacy statements from `scripts/agent/memory/sql_constants.py`
     (row 41) and the `FROM memories` read path from `scripts/agent/memory/retriever.py` (row 42).
   - [ ] `REQ-003`, `REQ-006`, `REQ-011`: remove the legacy read path and the Memory half of
     `rebuild_fts` from `scripts/agent/memory/store.py` (row 43).
   - [ ] `REQ-004`: remove the manual-write APIs from `scripts/agent/memory/write_ops.py` (row 44) and the
     retired counters from `scripts/agent/memory/count_ops.py` (row 45).
   - [ ] `REQ-007`, `REQ-010`, `REQ-012`: remove `MemoryServices`, its statistics and its retired shutdown
     behavior from `scripts/agent/memory/services.py` (row 46).
   - [ ] `REQ-009`: rewrite the Rewrite-classified tests `tests/agent/memory/test_memory_retriever.py`
     (row 47), `tests/agent/memory/test_memory_store.py` (row 48), `tests/agent/memory/test_memory_layer.py`
     (row 49), `tests/agent/memory/test_memory_types.py` (row 50),
     `tests/agent/memory/test_regression_memory_branch.py` (row 51), `tests/agent/memory/test_mapper.py`
     (row 52), `tests/agent/memory/test_memory_vec_session.py` (row 53),
     `tests/agent/memory/test_memory_injection_security.py` (row 54),
     `tests/agent/memory/test_memory_docs_examples.py` (row 55) and `tests/agent/memory/test_injection.py`
     (row 56).
6. **Phase 6: Runtime call sites**
   - [ ] `REQ-002`, `REQ-008`: remove the `MemoryServices` and `JsonlMemoryStore` construction from
     `scripts/agent/factory.py` (row 57).
   - [ ] `REQ-008`: remove the retired services slot and the memory-degraded state fields from
     `scripts/agent/context.py` (row 58).
   - [ ] `REQ-008`: remove the memory-injection path from
     `scripts/agent/conversation_state_manager.py` (row 59).
   - [ ] `REQ-008`, `REQ-010`: remove the memory-disabled warning from `scripts/agent/repl.py` (row 60).
   - [ ] `REQ-008`, `REQ-010`: remove the memory startup path and its failure classification from
     `scripts/agent/startup_prompt_setup.py` (row 61).
   - [ ] `REQ-008`, `REQ-010`: remove the mirrored classification from
     `scripts/agent/startup_validation.py` (row 62).
   - [ ] `REQ-008`, `REQ-012`: remove the session-end memory persist call from
     `scripts/agent/session_persister.py` (row 63).
   - [ ] `REQ-004`, `REQ-008`: remove the memory status formatting from
     `scripts/agent/services/context_view.py` (row 64).
   - [ ] `REQ-008`, `REQ-009`: rewrite the caller tests `tests/agent/test_agent_factory.py` (row 65),
     `tests/agent/test_context.py` (row 66), `tests/agent/test_conversation_state_manager.py` (row 67),
     `tests/agent/test_agent_repl_tool_exec.py` (row 68), `tests/agent/test_startup.py` (row 69),
     `tests/agent/test_startup_prompt_setup.py` (row 70),
     `tests/agent/test_startup_severity_classification.py` (row 71) and
     `tests/agent/test_session_memory_boundary.py` (row 72).
7. **Phase 7: Command layer**
   - [ ] `REQ-005`: remove the `/memory` dispatch from `scripts/agent/commands/registry.py` (row 73) so the
     name dispatches as an unknown command.
   - [ ] `REQ-005`: delete `scripts/agent/commands/cmd_memory.py` (row 74), `scripts/agent/commands/memory_status.py`
     (row 75), `scripts/agent/commands/memory_data_ops.py` (row 76) and
     `scripts/agent/commands/memory_rebuild_ops.py` (row 77).
   - [ ] `REQ-005`: remove the `/memory` `CommandDef` block from
     `scripts/agent/commands/command_defs_list.py` (row 78) and the retired enum members from
     `scripts/agent/commands/enums.py` (row 79).
   - [ ] `REQ-005`, `REQ-009`: delete the Remove-classified command tests `tests/agent/commands/test_cmd_memory.py`
     (row 80), `tests/agent/commands/test_agent_cmd_memory.py` (row 81),
     `tests/agent/commands/test_memory_status.py` (row 82), `tests/agent/commands/test_memory_data_ops.py`
     (row 83), `tests/agent/commands/test_memory_rebuild_guard.py` (row 84) and
     `tests/agent/commands/test_memory_consistency.py` (row 85).
   - [ ] `REQ-005`, `REQ-009`: rewrite `tests/agent/commands/test_removed_commands.py` (row 86),
     `tests/agent/commands/test_cmd_registry_note_removal.py` (row 87),
     `tests/agent/commands/test_command_def_sync.py` (row 88), `tests/agent/commands/test_command_defs.py`
     (row 89), `tests/agent/commands/test_command_arg_parsing.py` (row 90),
     `tests/agent/commands/test_agent_cmd_config.py` (row 91),
     `tests/agent/commands/test_agent_cmd_context.py` (row 92) and
     `tests/agent/services/test_config_reload_parity.py` (row 93).
8. **Phase 8: Schema, deploy and inventory tests**
   - [ ] `REQ-006`, `REQ-007`, `REQ-009`: rewrite `tests/db/test_db_store_impl.py` (row 94),
     `tests/db/test_db_maintenance.py` (row 95), `tests/db/test_create_schema.py` (row 96),
     `tests/db/test_schema_validation_per_database.py` (row 97), `tests/db/test_session_consistency.py`
     (row 98), `tests/db/test_recovery_drill.py` (row 99), `tests/integration/test_session_sqlite.py`
     (row 100), `tests/integration/test_session_recovery.py` (row 101),
     `tests/integration/test_standard_config_integration.py` (row 102) and
     `tests/integration/test_rag_llm_integration.py` (row 103).
   - [ ] `REQ-005`, `REQ-006`, `REQ-009`: rewrite `tests/deploy/test_init_db_schema_gate.py` (row 104),
     `tests/tools/test_check_command_contracts.py` (row 105) and `registry/manifests/memory_api.yaml`
     (row 106).
9. **Phase 9: Removed-name scan**
   - [ ] `REQ-009`, `REQ-010`: create `tests/tools/test_removed_memory_surface_scan.py` (row 107) over the
     fence test's scan roots, asserting absence of the retired names outside historical records; run it
     after the deletions of rows 1 and 15-19, 22-26, 30, 73-79 land.
10. **Phase 10: Deployment & Verification**
    - [ ] `REQ-001`, `REQ-006`, `REQ-013`: run the full validation sequence of `rules/toolchain.md` in the
      order recorded in the Validation plan, including import-linter and the generated-block check.
    - [ ] `REQ-006`, `REQ-011`, `UNK-02`: hand off to `skills/deploy/SKILL.md` for the existing Session DB
      archive-and-recreate. Prerequisite: the change is committed and pushed first, and deploying is the
      user's decision (the deploy step has an approval gate). The operator action for the JSONL file
      (UNK-01) must be confirmed before the hand-off.

### Release units
**Unit**: DDL fence commit | **Phases**: 1 | **Reason**: `scripts/db/schema_sql.py` cannot be validated alone while the fence test asserts the presence of the enumerated layers, and the fence test cannot be validated alone once the layers it enumerates are gone; rows 1 and 2 land in the same commit, as the fence test's own docstring states.
**Unit**: single atomic cutover | **Phases**: 2, 3, 4, 5, 6, 7, 8, 9 | **Reason**: the issue requires one change set, and each phase breaks callers or tests that another phase repairs: removing the package modules (rows 22-26, 30, 46) breaks `scripts/agent/factory.py`, `scripts/agent/context.py` and `scripts/agent/services/context_view.py` until rows 45, 57, 58, 64 land; removing `MemoryType` and the legacy DTOs (rows 33-35) breaks the module tests until rows 47-56 land; the scan test (row 107) asserts absence and cannot pass before the deletion phases land.
**Unit**: generated-reference boundary | **Phases**: 8, 10 | **Reason**: `registry/manifests/memory_api.yaml` is this Plan's row but the guarded block it feeds lives in a `docs/` file that amem009 owns, so `generate_reference_table.py --check` reports drift until amem009's regeneration lands; the two cycles must be adjacent, and the docs command-contract check also reports the removed `/memory` route until the documentation sync lands.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `scripts/db/schema_sql.py` | Unit: canonical shape plus the drift refusal against a scratch database of the previous shape | `uv run pytest tests/db/test_create_schema.py tests/db/test_schema_validation_per_database.py`, `uv run python tools/check_db_separation.py`, `uv run python tools/check_evidence_freshness.py check` | The four legacy tables are absent, the canonical `episodic_*` shape is present, the ownership inventory passes |
| `tests/tools/test_removed_memory_surface_scan.py` | Unit: repository-text scan over `scripts`, `config`, `deploy`, `tools` asserting absence | `uv run pytest tests/tools/test_removed_memory_surface_scan.py` | Passes with no retired name found outside historical records |
| `scripts/db/store_impl.py`, `scripts/db/maintenance.py`, `scripts/db/__init__.py`, `scripts/db/session_consistency.py` | Unit plus the recovery drill | `uv run pytest tests/db/test_db_store_impl.py tests/db/test_db_maintenance.py tests/db/test_session_consistency.py tests/db/test_recovery_drill.py tests/integration/test_session_sqlite.py tests/integration/test_session_recovery.py` | No import of a deleted symbol; no JSONL write during extraction, deletion, retention or recovery |
| `config/agent.toml` and the config-plumbing files | Unit: rejected-key and field-type tests | `uv run pytest tests/agent/test_config_dataclasses.py tests/agent/test_config_builders.py tests/agent/test_removed_config_keys_rejected.py tests/agent/test_regression_jsonl_config.py tests/shared/test_config_field_types.py tests/test_production_isolation.py tests/agent/commands/test_agent_cmd_config.py` | The three retired keys are rejected; the production-path assertion no longer reads a retired key |
| `scripts/agent/memory/` package | Unit plus import-linter | `uv run pytest tests/agent/memory tests/agent/repository_context tests/agent/services`, `uv run lint-imports` | 10 contracts KEPT, 0 broken; no test imports a deleted module |
| `scripts/agent/commands/` | Unit: dispatch, def-sync, pinned-count, removed-name tests | `uv run pytest tests/agent/commands` | `/memory` dispatches as an unknown command; `len(memory_cmds) == 1` no longer pins the retired route |
| Runtime call sites | Unit: startup and shutdown without a JSONL directory | `uv run pytest tests/agent/test_startup.py tests/agent/test_startup_prompt_setup.py tests/agent/test_startup_severity_classification.py tests/agent/test_agent_repl_tool_exec.py tests/agent/test_agent_factory.py tests/agent/test_context.py tests/agent/test_conversation_state_manager.py` | Startup and shutdown complete without a JSONL directory; no memory-degraded state |
| `deploy/init_db.sh` | Unit gate | `uv run pytest tests/deploy/test_init_db_schema_gate.py` | The expected-table list matches the post-cutover shape |
| `registry/manifests/memory_api.yaml` | Generated-block gate | `uv run python tools/generate_reference_table.py --manifests` then `uv run python tools/generate_reference_table.py --check` | Manifest has no deleted module; the block drift is resolved only after amem009's regeneration |
| All Python targets | Static analysis | `uv run ruff check .`, `uv run mypy .`, `uv run python tools/check_module_size.py`, `uv run python tools/ast-grep` equivalent scan for the retired names, `uv run bandit -r scripts/ -c pyproject.toml` | No findings introduced; vulture reports the retired symbols as removed rather than unused |
| Changed lines | Coverage gate | `uv run pytest --cov` then `uv run diff-cover coverage.xml --fail-under=90` | Raised from the recorded baseline "No lines with coverage information in this diff" to the `rules/toolchain.md` section 7 threshold |
| Instruction and gate files | Pre-commit gates | `uv run pre-commit run --all-files`, `uv run python tools/run_validation_gates.py` after `git add -N tests/tools/test_removed_memory_surface_scan.py` | Pass; the tool-gates table has no docs row for this Plan because no `docs/` file is modified |

## Risks
- **Risk**: the issue's constraint "do not remove anything before the cutover gate passes" cannot be
  satisfied by this Plan alone, because INV-20 is `Not verified`, INV-21 and INV-22 (Agent half) are
  `Partial`, and live callers still depend on the legacy path → **Mitigation**: the gate is recorded as a
  prerequisite in Phase 1 with a stop condition, and the caller-rewiring rows are carried by this Plan
  instead of assuming the gate holds.
- **Risk**: deleting the fence test removes the only inventory gate, and no removed-name scan exists in
  `tests/`, so a later partial reintroduction would pass CI → **Mitigation**: `tests/tools/test_removed_memory_surface_scan.py`
  replaces the presence assertion with an absence assertion over the same scan roots, and it is the row
  that carries the issue's removed-name repository scan criterion.
- **Risk**: the DDL removal moves the shape fingerprint, so existing Session databases are refused at
  startup → **Mitigation**: the production store holds zero legacy rows; the operator archives and
  recreates per ADR-008 Decision Detail 22 with the `/session export` precondition, recorded as UNK-02
  and handed off to `skills/deploy/SKILL.md` with the commit-and-push prerequisite and the approval gate.
- **Risk**: the manifest row lands without the generated-block regeneration, so
  `generate_reference_table.py --check` and the docs command-contract check fail in the same commit
  → **Mitigation**: declare the generated-reference release unit, sequence amem009 as the adjacent cycle,
  and record the boundary as `not affected` for this Plan's own `docs/` scope.
- **Risk**: pinned-count tests fail at the first deletion, and the first failure is not in the Memory
  test directory → **Mitigation**: every pinning assertion is a target row before the freeze, so no
  fallout amendment is needed during implementation.
- **Risk**: removing the `pinned` name collides with the retained history-compression message flag and
  the connection-pinning homonyms → **Mitigation**: the Design section separates the retired column and
  entry flag from the retained message flag and lists the homonyms as `not affected`;
  `tests/agent/test_history_selection_policy.py`, `tests/shared/test_types.py` and the message schema are
  reference-only rows.
- **Risk**: the retained RAG half of `rebuild_fts` is removed by mistake because the Memory half is named
  in the same files → **Mitigation**: amem001's classification names the retained owners
  (`scripts/agent/services/rag_maintenance_service.py:50`, `scripts/db/rag_consistency.py:214,232`,
  `scripts/agent/commands/cmd_session.py:178,184,441`) as reference rows, and the validation plan runs the
  RAG tests unchanged.
- **Risk**: the `/memory status` diagnostic content is lost when the handler is deleted, because amem007
  has not decided its diagnostics owner → **Mitigation**: recorded as UNK-04; this Plan deletes the command
  half only, and the diagnostics move is amem007's row.
- **Risk**: the single-commit requirement makes an independent revert of one phase impossible, which
  conflicts with the requirement that steps be independently revertable → **Mitigation**: the release-unit
  block names the member phases, and each unit is reverted as a unit; no unit mixes the deploy hand-off.
- **Risk**: the database-file lock check could not be run because `fuser` is not installed while the event
  bus process is running → **Mitigation**: recorded as not run (UNK-05); the lock check is repeated at
  implementation time before the archive-and-recreate hand-off.
- **Risk**: cross-plan overlap with amem003's frozen rows on ten files could be read as duplicate scope
  → **Mitigation**: amem003 explicitly keeps the legacy values until this cutover, so the overlap is
  recorded as compatible in Assumptions and confirmed by the post-freeze overlap check before the freeze is
  relied on downstream.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Gate evidence read-back and the persisted DDL layer | In Progress | — | — | Rows 1, 2; the fence test lands in the same commit as rows 1, 15-19, 30 |
| 2 | Shared storage access and table-ownership inventory | In Progress | — | — | Rows 3-9 |
| 3 | Retired configuration keys | In Progress | — | — | Rows 10-21 |
| 4 | Legacy-only Agent Memory modules and their tests | In Progress | — | — | Rows 22-32 |
| 5 | Remaining legacy usage in the shared Memory package | In Progress | — | — | Rows 33-56. Rows without procedure docs verified at HEAD: 17 (no retired references), 30 (deleted with its module), 48 (rewritten in row 43's cycle), 52 (no retired references), 54 (single canonical retrieval after row 39), 55 (green) |
| 6 | Runtime call sites | In Progress | — | — | Rows 57-72 |
| 7 | Command layer | In Progress | — | — | Rows 73-93 |
| 8 | Schema, deploy and inventory tests and the manifest | In Progress | — | — | Rows 94-106 |
| 9 | Removed-name scan test | In Progress | — | — | Row 107 |
| 10 | Deployment & Verification hand-off | Pending | — | — | Approval gate; requires the commit and push first |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261204-233016_01_scripts_db_schema_sql.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-233016_02_tests_tools_test_legacy_memory_surface_inventory.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261204-233016_03_scripts_db_store_protocols.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_04_scripts_db_store_impl.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_05_scripts_db_maintenance.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_06_scripts_db___init__.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_07_scripts_db_session_consistency.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_08_tools_check_db_separation.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_09_deploy_init_db.sh.md | 2 | Procedure | Completed | — | — |
| implementations/20261204-233016_10_config_agent.toml.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_11_scripts_agent_config_dataclasses.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_12_scripts_agent_config_section_builders.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_13_scripts_agent_services_config_validators.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_14_scripts_agent_services_config_field_registry.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_15_tests_agent__config_test_defaults.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_16_tests_agent_test_config_dataclasses.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_18_tests_agent_test_removed_config_keys_rejected.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_19_tests_agent_test_regression_jsonl_config.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_20_tests_shared_test_config_field_types.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_21_tests_test_production_isolation.py.md | 3 | Procedure | Completed | — | — |
| implementations/20261204-233016_22_scripts_agent_memory_jsonl_store.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_23_scripts_agent_memory_import_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_24_scripts_agent_memory_pin_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_25_scripts_agent_memory_rebuild_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_26_scripts_agent_memory_config_path.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_27_tests_agent_memory_test_jsonl_store.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_28_tests_agent_memory_test_import_ops.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_29_tests_agent_memory_test_memory_jsonl.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_31_scripts_agent_memory_exceptions.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_32_scripts_agent_memory___init__.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261204-233016_33_scripts_agent_memory_enums.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_34_scripts_agent_memory_types.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_35_scripts_agent_memory_models.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_36_scripts_agent_memory_mapper.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_37_scripts_agent_memory_extract.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_38_scripts_agent_memory_ingestion.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_39_scripts_agent_memory_injection.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_40_scripts_agent_memory_scoring.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_41_scripts_agent_memory_sql_constants.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_42_scripts_agent_memory_retriever.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_43_scripts_agent_memory_store.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_44_scripts_agent_memory_write_ops.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_45_scripts_agent_memory_count_ops.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_46_scripts_agent_memory_services.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_47_tests_agent_memory_test_memory_retriever.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_49_tests_agent_memory_test_memory_layer.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_50_tests_agent_memory_test_memory_types.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_51_tests_agent_memory_test_regression_memory_branch.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_53_tests_agent_memory_test_memory_vec_session.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_56_tests_agent_memory_test_injection.py.md | 5 | Procedure | Completed | — | — |
| implementations/20261204-233016_57_scripts_agent_factory.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_58_scripts_agent_context.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_59_scripts_agent_conversation_state_manager.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_60_scripts_agent_repl.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_61_scripts_agent_startup_prompt_setup.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_62_scripts_agent_startup_validation.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_63_scripts_agent_session_persister.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_64_scripts_agent_services_context_view.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_69_tests_agent_test_startup.py.md | 6 | Procedure | Completed | — | — |
| implementations/20261204-233016_73_scripts_agent_commands_registry.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_74_scripts_agent_commands_cmd_memory.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_75_scripts_agent_commands_memory_status.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_76_scripts_agent_commands_memory_data_ops.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_77_scripts_agent_commands_memory_rebuild_ops.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_78_scripts_agent_commands_command_defs_list.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_79_scripts_agent_commands_enums.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_81_tests_agent_commands_test_agent_cmd_memory.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_83_tests_agent_commands_test_memory_data_ops.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_84_tests_agent_commands_test_memory_rebuild_guard.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_86_tests_agent_commands_test_removed_commands.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_87_tests_agent_commands_test_cmd_registry_note_removal.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_90_tests_agent_commands_test_command_arg_parsing.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_91_tests_agent_commands_test_agent_cmd_config.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_92_tests_agent_commands_test_agent_cmd_context.py.md | 7 | Procedure | Completed | — | — |
| implementations/20261204-233016_94_tests_db_test_db_store_impl.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_97_tests_db_test_schema_validation_per_database.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_99_tests_db_test_recovery_drill.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_100_tests_integration_test_session_sqlite.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_101_tests_integration_test_session_recovery.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_102_tests_integration_test_standard_config_integration.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_103_tests_integration_test_rag_llm_integration.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_105_tests_tools_test_check_command_contracts.py.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_106_registry_manifests_memory_api.yaml.md | 8 | Procedure | Completed | — | — |
| implementations/20261204-233016_107_tests_tools_test_removed_memory_surface_scan.py.md | 9 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085936_amem008_legacy-memory-removal.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261204-210831
- **Evidence revision**: a61ea792c0d3140be89c808ce82d510701b29099 — the 40-hex HEAD at which the evidence was verified; print it with tools/check_evidence_freshness.py record
- **Related target files**: `scripts/db/schema_sql.py`, `tests/tools/test_legacy_memory_surface_inventory.py`, `scripts/db/store_protocols.py`, `scripts/db/store_impl.py`, `scripts/db/maintenance.py`, `scripts/db/__init__.py`, `scripts/db/session_consistency.py`, `tools/check_db_separation.py`, `deploy/init_db.sh`, `config/agent.toml`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/services/config_validators.py`, `scripts/agent/services/config_field_registry.py`, `tests/agent/_config_test_defaults.py`, `tests/agent/test_config_dataclasses.py`, `tests/agent/test_config_builders.py`, `tests/agent/test_removed_config_keys_rejected.py`, `tests/agent/test_regression_jsonl_config.py`, `tests/shared/test_config_field_types.py`, `tests/test_production_isolation.py`, `scripts/agent/memory/jsonl_store.py`, `scripts/agent/memory/import_ops.py`, `scripts/agent/memory/pin_ops.py`, `scripts/agent/memory/rebuild_ops.py`, `scripts/agent/memory/config_path.py`, `tests/agent/memory/test_jsonl_store.py`, `tests/agent/memory/test_import_ops.py`, `tests/agent/memory/test_memory_jsonl.py`, `tests/agent/memory/test_config_path.py`, `scripts/agent/memory/exceptions.py`, `scripts/agent/memory/__init__.py`, `scripts/agent/memory/enums.py`, `scripts/agent/memory/types.py`, `scripts/agent/memory/models.py`, `scripts/agent/memory/mapper.py`, `scripts/agent/memory/extract.py`, `scripts/agent/memory/ingestion.py`, `scripts/agent/memory/injection.py`, `scripts/agent/memory/scoring.py`, `scripts/agent/memory/sql_constants.py`, `scripts/agent/memory/retriever.py`, `scripts/agent/memory/store.py`, `scripts/agent/memory/write_ops.py`, `scripts/agent/memory/count_ops.py`, `scripts/agent/memory/services.py`, `tests/agent/memory/test_memory_retriever.py`, `tests/agent/memory/test_memory_store.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_memory_types.py`, `tests/agent/memory/test_regression_memory_branch.py`, `tests/agent/memory/test_mapper.py`, `tests/agent/memory/test_memory_vec_session.py`, `tests/agent/memory/test_memory_injection_security.py`, `tests/agent/memory/test_memory_docs_examples.py`, `tests/agent/memory/test_injection.py`, `scripts/agent/factory.py`, `scripts/agent/context.py`, `scripts/agent/conversation_state_manager.py`, `scripts/agent/repl.py`, `scripts/agent/startup_prompt_setup.py`, `scripts/agent/startup_validation.py`, `scripts/agent/session_persister.py`, `scripts/agent/services/context_view.py`, `tests/agent/test_agent_factory.py`, `tests/agent/test_context.py`, `tests/agent/test_conversation_state_manager.py`, `tests/agent/test_agent_repl_tool_exec.py`, `tests/agent/test_startup.py`, `tests/agent/test_startup_prompt_setup.py`, `tests/agent/test_startup_severity_classification.py`, `tests/agent/test_session_memory_boundary.py`, `scripts/agent/commands/registry.py`, `scripts/agent/commands/cmd_memory.py`, `scripts/agent/commands/memory_status.py`, `scripts/agent/commands/memory_data_ops.py`, `scripts/agent/commands/memory_rebuild_ops.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/enums.py`, `tests/agent/commands/test_cmd_memory.py`, `tests/agent/commands/test_agent_cmd_memory.py`, `tests/agent/commands/test_memory_status.py`, `tests/agent/commands/test_memory_data_ops.py`, `tests/agent/commands/test_memory_rebuild_guard.py`, `tests/agent/commands/test_memory_consistency.py`, `tests/agent/commands/test_removed_commands.py`, `tests/agent/commands/test_cmd_registry_note_removal.py`, `tests/agent/commands/test_command_def_sync.py`, `tests/agent/commands/test_command_defs.py`, `tests/agent/commands/test_command_arg_parsing.py`, `tests/agent/commands/test_agent_cmd_config.py`, `tests/agent/commands/test_agent_cmd_context.py`, `tests/agent/services/test_config_reload_parity.py`, `tests/db/test_db_store_impl.py`, `tests/db/test_db_maintenance.py`, `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py`, `tests/db/test_session_consistency.py`, `tests/db/test_recovery_drill.py`, `tests/integration/test_session_sqlite.py`, `tests/integration/test_session_recovery.py`, `tests/integration/test_standard_config_integration.py`, `tests/integration/test_rag_llm_integration.py`, `tests/deploy/test_init_db_schema_gate.py`, `tests/tools/test_check_command_contracts.py`, `registry/manifests/memory_api.yaml`, `tests/tools/test_removed_memory_surface_scan.py`

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `scripts/db/schema_sql.py` | 1 | AC-06 | `tests/db/test_create_schema.py`, `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/tools/test_legacy_memory_surface_inventory.py` | 1 | AC-09 | `tests/tools/test_legacy_memory_surface_inventory.py` | Derived from confirmed evidence |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/db/store_protocols.py` | 2 | AC-07 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/db/store_impl.py` | 2 | AC-07, AC-12 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-012 | Issue `Required Changes` (issue:30) | `scripts/db/store_impl.py` | 2 | AC-07, AC-12 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/db/maintenance.py` | 2 | AC-04, AC-07 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/db/maintenance.py` | 2 | AC-04, AC-07 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/db/__init__.py` | 2 | AC-07 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `scripts/db/session_consistency.py` | 2 | AC-06, AC-11 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-011 | Issue `Constraints` (issue:35), `不明` at issue:59, settled by the amem001 inventory | `scripts/db/session_consistency.py` | 2 | AC-06, AC-11 | `tests/db/test_session_consistency.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tools/check_db_separation.py` | 2 | AC-06 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `deploy/init_db.sh` | 2 | AC-06 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `config/agent.toml` | 3 | AC-02, AC-04 | `tests/test_production_isolation.py`, `tests/shared/test_config_field_types.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `config/agent.toml` | 3 | AC-02, AC-04 | `tests/test_production_isolation.py`, `tests/shared/test_config_field_types.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/config_dataclasses.py` | 3 | AC-04 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/config_section_builders.py` | 3 | AC-02, AC-04 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/config_section_builders.py` | 3 | AC-02, AC-04 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/services/config_validators.py` | 3 | AC-04 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/services/config_field_registry.py` | 3 | AC-04 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/_config_test_defaults.py` | 3 | AC-04 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/test_config_dataclasses.py` | 3 | AC-04 | `tests/agent/test_config_dataclasses.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/agent/test_config_builders.py` | 3 | AC-02, AC-04 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/test_config_builders.py` | 3 | AC-02, AC-04 | `tests/agent/test_config_builders.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/agent/test_removed_config_keys_rejected.py` | 3 | AC-02, AC-04 | `tests/agent/test_removed_config_keys_rejected.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/test_removed_config_keys_rejected.py` | 3 | AC-02, AC-04 | `tests/agent/test_removed_config_keys_rejected.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/agent/test_regression_jsonl_config.py` | 3 | AC-02 | `tests/agent/test_regression_jsonl_config.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/shared/test_config_field_types.py` | 3 | AC-04 | `tests/shared/test_config_field_types.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/test_production_isolation.py` | 3 | AC-02 | `tests/test_production_isolation.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/memory/jsonl_store.py` | 4 | AC-02 | `tests/agent/memory/test_jsonl_store.py`, `tests/agent/memory/test_memory_jsonl.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/memory/import_ops.py` | 4 | AC-02 | `tests/agent/memory/test_import_ops.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/memory/pin_ops.py` | 4 | AC-04 | `tests/agent/memory/test_import_ops.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/memory/rebuild_ops.py` | 4 | AC-02 | `tests/agent/commands/test_memory_rebuild_guard.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/memory/config_path.py` | 4 | AC-02 | `tests/agent/memory/test_config_path.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_jsonl_store.py` | 4 | AC-09 | `tests/agent/memory/test_jsonl_store.py` | Derived from confirmed evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_import_ops.py` | 4 | AC-09 | `tests/agent/memory/test_import_ops.py` | Derived from confirmed evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_jsonl.py` | 4 | AC-09, AC-10 | `tests/agent/memory/test_memory_jsonl.py` | Derived from confirmed evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `tests/agent/memory/test_memory_jsonl.py` | 4 | AC-09, AC-10 | `tests/agent/memory/test_memory_jsonl.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_config_path.py` | 4 | AC-09 | `tests/agent/memory/test_config_path.py` | Derived from confirmed evidence |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/agent/memory/exceptions.py` | 4 | AC-07 | `tests/agent/commands/test_memory_consistency.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/agent/memory/__init__.py` | 4 | AC-07 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/enums.py` | 5 | AC-03 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/types.py` | 5 | AC-03, AC-04 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/memory/types.py` | 5 | AC-03, AC-04 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/memory/models.py` | 5 | AC-02, AC-07 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/agent/memory/models.py` | 5 | AC-02, AC-07 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/mapper.py` | 5 | AC-03, AC-12 | `tests/agent/memory/test_mapper.py` | Explicit in issue |
| REQ-012 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/mapper.py` | 5 | AC-03, AC-12 | `tests/agent/memory/test_mapper.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/extract.py` | 5 | AC-03 | `tests/agent/memory/test_memory_extract.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/memory/ingestion.py` | 5 | AC-02, AC-03 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/ingestion.py` | 5 | AC-02, AC-03 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/injection.py` | 5 | AC-03 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/scoring.py` | 5 | AC-03, AC-04 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/memory/scoring.py` | 5 | AC-03, AC-04 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/sql_constants.py` | 5 | AC-03, AC-06 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `scripts/agent/memory/sql_constants.py` | 5 | AC-03, AC-06 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/retriever.py` | 5 | AC-03, AC-06 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `scripts/agent/memory/retriever.py` | 5 | AC-03, AC-06 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/store.py` | 5 | AC-03, AC-06, AC-11 | `tests/agent/memory/test_memory_store.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `scripts/agent/memory/store.py` | 5 | AC-03, AC-06, AC-11 | `tests/agent/memory/test_memory_store.py` | Explicit in issue |
| REQ-011 | Issue `Constraints` (issue:35), `不明` at issue:59, settled by the amem001 inventory | `scripts/agent/memory/store.py` | 5 | AC-03, AC-06, AC-11 | `tests/agent/memory/test_memory_store.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/memory/write_ops.py` | 5 | AC-04 | `tests/agent/commands/test_memory_data_ops.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/memory/count_ops.py` | 5 | AC-04 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `scripts/agent/memory/services.py` | 5 | AC-07, AC-10, AC-12 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `scripts/agent/memory/services.py` | 5 | AC-07, AC-10, AC-12 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-012 | Issue `Required Changes` (issue:30) | `scripts/agent/memory/services.py` | 5 | AC-07, AC-10, AC-12 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_memory_retriever.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_memory_retriever.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_retriever.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_memory_retriever.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/agent/memory/test_memory_store.py` | 5 | AC-06, AC-09 | `tests/agent/memory/test_memory_store.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_store.py` | 5 | AC-06, AC-09 | `tests/agent/memory/test_memory_store.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/agent/memory/test_memory_layer.py` | 5 | AC-02, AC-03, AC-09 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_memory_layer.py` | 5 | AC-02, AC-03, AC-09 | `tests/agent/memory/test_memory_layer.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_layer.py` | 5 | AC-02, AC-03, AC-09 | `tests/agent/memory/test_memory_layer.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_memory_types.py` | 5 | AC-03, AC-04, AC-09 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/memory/test_memory_types.py` | 5 | AC-03, AC-04, AC-09 | `tests/agent/memory/test_memory_types.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_types.py` | 5 | AC-03, AC-04, AC-09 | `tests/agent/memory/test_memory_types.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_regression_memory_branch.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_regression_memory_branch.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_regression_memory_branch.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_regression_memory_branch.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_mapper.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_mapper.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_mapper.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_mapper.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/agent/memory/test_memory_vec_session.py` | 5 | AC-06, AC-09 | `tests/agent/memory/test_memory_vec_session.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_vec_session.py` | 5 | AC-06, AC-09 | `tests/agent/memory/test_memory_vec_session.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_memory_injection_security.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_memory_injection_security.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_injection_security.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_memory_injection_security.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_memory_docs_examples.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_memory_docs_examples.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_memory_docs_examples.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_memory_docs_examples.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/memory/test_injection.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_injection.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/memory/test_injection.py` | 5 | AC-03, AC-09 | `tests/agent/memory/test_injection.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/factory.py` | 6 | AC-02, AC-08 | `tests/agent/test_agent_factory.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/factory.py` | 6 | AC-02, AC-08 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/context.py` | 6 | AC-08 | `tests/agent/test_context.py` | Confirmed by repository evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/conversation_state_manager.py` | 6 | AC-08 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/repl.py` | 6 | AC-08, AC-10 | `tests/agent/test_agent_repl_tool_exec.py` | Confirmed by repository evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `scripts/agent/repl.py` | 6 | AC-08, AC-10 | `tests/agent/test_agent_repl_tool_exec.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/startup_prompt_setup.py` | 6 | AC-08, AC-10 | `tests/agent/test_startup_prompt_setup.py` | Confirmed by repository evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `scripts/agent/startup_prompt_setup.py` | 6 | AC-08, AC-10 | `tests/agent/test_startup_prompt_setup.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/startup_validation.py` | 6 | AC-08, AC-10 | `tests/agent/test_startup_severity_classification.py` | Confirmed by repository evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `scripts/agent/startup_validation.py` | 6 | AC-08, AC-10 | `tests/agent/test_startup_severity_classification.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/session_persister.py` | 6 | AC-08, AC-12 | `tests/agent/test_session_memory_boundary.py` | Confirmed by repository evidence |
| REQ-012 | Issue `Required Changes` (issue:30) | `scripts/agent/session_persister.py` | 6 | AC-08, AC-12 | `tests/agent/test_session_memory_boundary.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/services/context_view.py` | 6 | AC-04, AC-08 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `scripts/agent/services/context_view.py` | 6 | AC-04, AC-08 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_agent_factory.py` | 6 | AC-08, AC-09 | `tests/agent/test_agent_factory.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_agent_factory.py` | 6 | AC-08, AC-09 | `tests/agent/test_agent_factory.py` | Derived from confirmed evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_context.py` | 6 | AC-08, AC-09 | `tests/agent/test_context.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_context.py` | 6 | AC-08, AC-09 | `tests/agent/test_context.py` | Derived from confirmed evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_conversation_state_manager.py` | 6 | AC-08, AC-09 | `tests/agent/test_conversation_state_manager.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_conversation_state_manager.py` | 6 | AC-08, AC-09 | `tests/agent/test_conversation_state_manager.py` | Derived from confirmed evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_agent_repl_tool_exec.py` | 6 | AC-08, AC-10 | `tests/agent/test_agent_repl_tool_exec.py` | Confirmed by repository evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `tests/agent/test_agent_repl_tool_exec.py` | 6 | AC-08, AC-10 | `tests/agent/test_agent_repl_tool_exec.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/test_startup.py` | 6 | AC-03, AC-09, AC-10 | `tests/agent/test_startup.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_startup.py` | 6 | AC-03, AC-09, AC-10 | `tests/agent/test_startup.py` | Derived from confirmed evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `tests/agent/test_startup.py` | 6 | AC-03, AC-09, AC-10 | `tests/agent/test_startup.py` | Explicit in issue |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/agent/test_startup_prompt_setup.py` | 6 | AC-03, AC-08, AC-09 | `tests/agent/test_startup_prompt_setup.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_startup_prompt_setup.py` | 6 | AC-03, AC-08, AC-09 | `tests/agent/test_startup_prompt_setup.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_startup_prompt_setup.py` | 6 | AC-03, AC-08, AC-09 | `tests/agent/test_startup_prompt_setup.py` | Derived from confirmed evidence |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_startup_severity_classification.py` | 6 | AC-08, AC-09, AC-10 | `tests/agent/test_startup_severity_classification.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_startup_severity_classification.py` | 6 | AC-08, AC-09, AC-10 | `tests/agent/test_startup_severity_classification.py` | Derived from confirmed evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `tests/agent/test_startup_severity_classification.py` | 6 | AC-08, AC-09, AC-10 | `tests/agent/test_startup_severity_classification.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/test_session_memory_boundary.py` | 6 | AC-04, AC-08, AC-09, AC-12 | `tests/agent/test_session_memory_boundary.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/test_session_memory_boundary.py` | 6 | AC-04, AC-08, AC-09, AC-12 | `tests/agent/test_session_memory_boundary.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/test_session_memory_boundary.py` | 6 | AC-04, AC-08, AC-09, AC-12 | `tests/agent/test_session_memory_boundary.py` | Derived from confirmed evidence |
| REQ-012 | Issue `Required Changes` (issue:30) | `tests/agent/test_session_memory_boundary.py` | 6 | AC-04, AC-08, AC-09, AC-12 | `tests/agent/test_session_memory_boundary.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/registry.py` | 7 | AC-05 | `tests/agent/commands/test_command_registry_dispatch.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/cmd_memory.py` | 7 | AC-05 | `tests/agent/commands/test_cmd_memory.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/memory_status.py` | 7 | AC-05 | `tests/agent/commands/test_memory_status.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `scripts/agent/commands/memory_data_ops.py` | 7 | AC-04, AC-05 | `tests/agent/commands/test_memory_data_ops.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/memory_data_ops.py` | 7 | AC-04, AC-05 | `tests/agent/commands/test_memory_data_ops.py` | Explicit in issue |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `scripts/agent/commands/memory_rebuild_ops.py` | 7 | AC-02, AC-05 | `tests/agent/commands/test_memory_rebuild_guard.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/memory_rebuild_ops.py` | 7 | AC-02, AC-05 | `tests/agent/commands/test_memory_rebuild_guard.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/command_defs_list.py` | 7 | AC-05 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `scripts/agent/commands/enums.py` | 7 | AC-05 | `tests/agent/commands/test_command_defs.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_cmd_memory.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_cmd_memory.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_cmd_memory.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_cmd_memory.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_agent_cmd_memory.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_agent_cmd_memory.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_agent_cmd_memory.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_agent_cmd_memory.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_memory_status.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_memory_status.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_memory_status.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_memory_status.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/commands/test_memory_data_ops.py` | 7 | AC-04, AC-05, AC-09 | `tests/agent/commands/test_memory_data_ops.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_memory_data_ops.py` | 7 | AC-04, AC-05, AC-09 | `tests/agent/commands/test_memory_data_ops.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_memory_data_ops.py` | 7 | AC-04, AC-05, AC-09 | `tests/agent/commands/test_memory_data_ops.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/agent/commands/test_memory_rebuild_guard.py` | 7 | AC-02, AC-05, AC-09 | `tests/agent/commands/test_memory_rebuild_guard.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_memory_rebuild_guard.py` | 7 | AC-02, AC-05, AC-09 | `tests/agent/commands/test_memory_rebuild_guard.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_memory_rebuild_guard.py` | 7 | AC-02, AC-05, AC-09 | `tests/agent/commands/test_memory_rebuild_guard.py` | Derived from confirmed evidence |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `tests/agent/commands/test_memory_consistency.py` | 7 | AC-07, AC-09 | `tests/agent/commands/test_memory_consistency.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_memory_consistency.py` | 7 | AC-07, AC-09 | `tests/agent/commands/test_memory_consistency.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_removed_commands.py` | 7 | AC-05 | `tests/agent/commands/test_removed_commands.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_cmd_registry_note_removal.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_cmd_registry_note_removal.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_cmd_registry_note_removal.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_cmd_registry_note_removal.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_command_def_sync.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_command_def_sync.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_command_def_sync.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_command_def_sync.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_command_defs.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_command_defs.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_command_defs.py` | 7 | AC-05, AC-09 | `tests/agent/commands/test_command_defs.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/commands/test_command_arg_parsing.py` | 7 | AC-04, AC-05, AC-09 | `tests/agent/commands/test_command_arg_parsing.py` | Explicit in issue |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/agent/commands/test_command_arg_parsing.py` | 7 | AC-04, AC-05, AC-09 | `tests/agent/commands/test_command_arg_parsing.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_command_arg_parsing.py` | 7 | AC-04, AC-05, AC-09 | `tests/agent/commands/test_command_arg_parsing.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/commands/test_agent_cmd_config.py` | 7 | AC-04, AC-09 | `tests/agent/commands/test_agent_cmd_config.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_agent_cmd_config.py` | 7 | AC-04, AC-09 | `tests/agent/commands/test_agent_cmd_config.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/commands/test_agent_cmd_context.py` | 7 | AC-04, AC-08, AC-09 | `tests/agent/commands/test_agent_cmd_context.py` | Explicit in issue |
| REQ-008 | Issue claim that no caller still depends on the legacy path is false at the evidence revision; caller sites in Design (Dependency graphing) | `tests/agent/commands/test_agent_cmd_context.py` | 7 | AC-04, AC-08, AC-09 | `tests/agent/commands/test_agent_cmd_context.py` | Confirmed by repository evidence |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/commands/test_agent_cmd_context.py` | 7 | AC-04, AC-08, AC-09 | `tests/agent/commands/test_agent_cmd_context.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/agent/services/test_config_reload_parity.py` | 7 | AC-04, AC-09 | `tests/agent/services/test_config_reload_parity.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/agent/services/test_config_reload_parity.py` | 7 | AC-04, AC-09 | `tests/agent/services/test_config_reload_parity.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/db/test_db_store_impl.py` | 8 | AC-06, AC-07, AC-09 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `tests/db/test_db_store_impl.py` | 8 | AC-06, AC-07, AC-09 | `tests/db/test_db_store_impl.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/db/test_db_store_impl.py` | 8 | AC-06, AC-07, AC-09 | `tests/db/test_db_store_impl.py` | Derived from confirmed evidence |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/db/test_db_maintenance.py` | 8 | AC-04, AC-07, AC-09 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-007 | Issue `Required Changes` (issue:30); `rules/coding.md` zero-caller `rg` re-check | `tests/db/test_db_maintenance.py` | 8 | AC-04, AC-07, AC-09 | `tests/db/test_db_maintenance.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/db/test_db_maintenance.py` | 8 | AC-04, AC-07, AC-09 | `tests/db/test_db_maintenance.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/db/test_create_schema.py` | 8 | AC-06, AC-09 | `tests/db/test_create_schema.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/db/test_create_schema.py` | 8 | AC-06, AC-09 | `tests/db/test_create_schema.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/db/test_schema_validation_per_database.py` | 8 | AC-03, AC-06, AC-09 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/db/test_schema_validation_per_database.py` | 8 | AC-03, AC-06, AC-09 | `tests/db/test_schema_validation_per_database.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/db/test_schema_validation_per_database.py` | 8 | AC-03, AC-06, AC-09 | `tests/db/test_schema_validation_per_database.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/db/test_session_consistency.py` | 8 | AC-06, AC-09 | `tests/db/test_session_consistency.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/db/test_session_consistency.py` | 8 | AC-06, AC-09 | `tests/db/test_session_consistency.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/db/test_recovery_drill.py` | 8 | AC-06, AC-09 | `tests/db/test_recovery_drill.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/db/test_recovery_drill.py` | 8 | AC-06, AC-09 | `tests/db/test_recovery_drill.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/integration/test_session_sqlite.py` | 8 | AC-06, AC-09 | `tests/integration/test_session_sqlite.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/integration/test_session_sqlite.py` | 8 | AC-06, AC-09 | `tests/integration/test_session_sqlite.py` | Derived from confirmed evidence |
| REQ-001 | Issue `Required Changes` (issue:29) and `Constraints` (issue:33); gate read back at the evidence revision (1329 tests passed), INV-20 `Not verified` (`docs/10_adr/adr_01_index.md:224-228`) | `tests/integration/test_session_recovery.py` | 8 | AC-01, AC-06, AC-09, AC-11 | `tests/integration/test_session_recovery.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/integration/test_session_recovery.py` | 8 | AC-01, AC-06, AC-09, AC-11 | `tests/integration/test_session_recovery.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/integration/test_session_recovery.py` | 8 | AC-01, AC-06, AC-09, AC-11 | `tests/integration/test_session_recovery.py` | Derived from confirmed evidence |
| REQ-011 | Issue `Constraints` (issue:35), `不明` at issue:59, settled by the amem001 inventory | `tests/integration/test_session_recovery.py` | 8 | AC-01, AC-06, AC-09, AC-11 | `tests/integration/test_session_recovery.py` | Derived from confirmed evidence |
| REQ-002 | Issue `Required Changes` (issue:30); `Background` (issue:11) | `tests/integration/test_standard_config_integration.py` | 8 | AC-02, AC-04, AC-09 | `tests/integration/test_standard_config_integration.py` | Explicit in issue |
| REQ-004 | Issue `Required Changes` (issue:30); `Target Files or Areas` (issue:25) | `tests/integration/test_standard_config_integration.py` | 8 | AC-02, AC-04, AC-09 | `tests/integration/test_standard_config_integration.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/integration/test_standard_config_integration.py` | 8 | AC-02, AC-04, AC-09 | `tests/integration/test_standard_config_integration.py` | Derived from confirmed evidence |
| REQ-003 | Issue `Required Changes` (issue:30) | `tests/integration/test_rag_llm_integration.py` | 8 | AC-03, AC-09, AC-11 | `tests/integration/test_rag_llm_integration.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/integration/test_rag_llm_integration.py` | 8 | AC-03, AC-09, AC-11 | `tests/integration/test_rag_llm_integration.py` | Derived from confirmed evidence |
| REQ-011 | Issue `Constraints` (issue:35), `不明` at issue:59, settled by the amem001 inventory | `tests/integration/test_rag_llm_integration.py` | 8 | AC-03, AC-09, AC-11 | `tests/integration/test_rag_llm_integration.py` | Derived from confirmed evidence |
| REQ-006 | Issue `Required Changes` (issue:30); the four legacy tables and the `semantic` and `pinned` alternatives still declared at the evidence revision | `tests/deploy/test_init_db_schema_gate.py` | 8 | AC-06, AC-09 | `tests/deploy/test_init_db_schema_gate.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/deploy/test_init_db_schema_gate.py` | 8 | AC-06, AC-09 | `tests/deploy/test_init_db_schema_gate.py` | Derived from confirmed evidence |
| REQ-005 | Issue `Required Changes` (issue:30); `scripts/agent/commands/command_defs_list.py:165` | `tests/tools/test_check_command_contracts.py` | 8 | AC-05, AC-09 | `tests/tools/test_check_command_contracts.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/tools/test_check_command_contracts.py` | 8 | AC-05, AC-09 | `tests/tools/test_check_command_contracts.py` | Derived from confirmed evidence |
| REQ-013 | Issue `Documentation Impact` (issue:47) | `registry/manifests/memory_api.yaml` | 8 | AC-13 | `tests/tools/test_generate_reference_table.py` | Explicit in issue |
| REQ-009 | Issue `Testing Expectations` (issue:44); amem001 Remove/Rewrite/Retain classification (`plans/done/20261201-092430_amem001_memory-impact-cutover-map.md:411-474`) | `tests/tools/test_removed_memory_surface_scan.py` | 9 | AC-09, AC-10 | `tests/tools/test_removed_memory_surface_scan.py` | Derived from confirmed evidence |
| REQ-010 | Issue `Testing Expectations` (issue:44) | `tests/tools/test_removed_memory_surface_scan.py` | 9 | AC-09, AC-10 | `tests/tools/test_removed_memory_surface_scan.py` | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261204-233016 -->
