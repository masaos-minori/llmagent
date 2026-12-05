## Goal
- Make the governance record, the canonical documentation, and the generated reference blocks describe the system as it is implemented at HEAD, and make the documentation-consistency gates pass, without changing implementation code.

## Priority
Medium

## Scope
- **In-Scope**:
  - Governance Part 1 memory items `SHARED-003`, `SHARED-004`, `SHARED-005`, `SHARED-006`, `SHARED-008`, `SHARED-009`: correct the stale Title, Summary, and Observed Implementation statements, and keep open only the sub-claims that are still unimplemented.
  - Stale governance citations in the documentation that cites a closed item (`SHARED-007`).
  - Documentation statements that present the retired memory surface as current state; reword them into historical phrasing that the documentation checkers recognize as historical.
  - The stale `/memory` row in the Built-in Command Index.
  - The three drifted `AUTO-GENERATED` blocks, regenerated with the official generator.
  - `docs/00_index.md`'s task-scope mapping entry that names a retired module.
  - The `docs/` scan-root decision recorded by `tests/tools/test_removed_memory_surface_scan.py`.
- **Out-of-Scope**:
  - Implementation code under `scripts/`, including the `ConsistencyReport` docstring in `scripts/agent/memory/models.py` that names the retired tables; the generator reads docstrings, so a regenerated block reprints that claim.
  - ADR invariant evidence rows in `docs/10_adr/adr_01_index.md`, which the final validation gate issue owns.
  - The stale assertion in `tests/docs/test_command_docs_sync.py` that requires `/memory` to be registered.
  - Implementation-code scan roots (`scripts/`, `config/`, `deploy`); `docs/` is this Plan's row per the scan test's docstring.
  - The full validation run.
- **Dependencies**: `N/A: none` for ordering against this Plan's own rows. Recorded as ordering dependencies below.
  - **Depends on**: issues/20261127-085938_amem010_final-validation-gate.md | all | amem010 runs the full validation and owns the ADR invariant evidence rows; this Plan's documentation corrections must be in place before that run so the evidence rows describe the corrected documentation.
  - **Depends on**: plans/done/20261204-210831_amem008_legacy-memory-removal.md | all | amem008's `Execution Status` rows 1-10 are not `Completed`; its fence test and schema cleanup land in the same commit. This Plan documents the state that commit produces, so its claims must be re-verified against HEAD after amem008's rows complete.

## Background
- Documentation is the record of the implemented contract, and `rules/coding.md` plus `docs/00_index.md` make the documentation set the readable source for it. `check_docs_consistency.py` compares documentation claims against `config/agent.toml` and `scripts/`, `check_compat_shims.py --check-doc-symbols` compares documented symbols against `scripts/`, and `generate_reference_table.py --check` compares each guarded block with its manifest. ADR-015 INV-01 makes the guarded blocks generator-owned.
- The retired Agent memory surface was decided by ADR-008 (Decision Details 24, 27; INV-20 to INV-22) and removed by amem008. Documentation still describes parts of that surface as current state, and `governance_03` Part 1 still records items whose sub-claims are implemented or closed.

## Problem
- Three gates fail at HEAD:
  - `uv run python tools/generate_reference_table.py --check`: 3 drifted guarded blocks (`agent_13`, `agent_14`, `agent_11_04`).
  - `uv run python tools/check_docs_consistency.py --domain agent`: 1 ERROR (`agent_07_03:58`, `/memory` is not in `_COMMANDS`) and 15 warnings.
  - `uv run python tools/check_compat_shims.py --check-doc-symbols`: 7 issues, which cause the 2 failing tests in `tests/tools/test_check_compat_shims.py`.
- `tests/docs/test_command_docs_sync.py` has 2 failing tests that assert `/memory` is still registered, which contradicts the retired command contract.
- `governance_03` `SHARED-003` Title and Observed Implementation name files, config keys, and DDL that no longer exist at HEAD (`scripts/db/schema_sql.py` declares no memory table; `scripts/agent/memory/` has no `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py`). `SHARED-004` states retention is not implemented while `scripts/db/episodic_retention.py` exists and is tested. Three documents cite `SHARED-007`, which closed with commit `510951768`.

## Reason for Change
- The Issue asks for the documentation and generated references to be synced with the implementation so that the documentation gates pass and the governance record stops asserting work that is done. Without the sync, the failing gates cannot be read as evidence of implementation drift, and the documentation set keeps presenting a retired surface as available to operators.

## Implementation Intent
- Fix the record, not the code: every change is a wording correction in documentation plus a generator run. Documentation that must name a retired identifier keeps it as a historical record using one of the markers `check_docs_consistency.py` recognizes, so the checker's historical-line exemption applies. Hand-written documentation is edited; guarded blocks are regenerated only.
- The `docs/` scan-root question is answered by the existing mechanism: `check_docs_consistency.py` already covers `docs/` with the `removedfiles` check and the `is_historical_line` exemption, which is the documentation-side equivalent of the scan. The scan test's roots stay as they are, and its docstring records that decision.

## Requirements
- `REQ-001`: The governance record states the implemented state: each Part 1 memory item describes only the sub-claims that are still unimplemented, and no documentation cites a closed item as open.
- `REQ-002`: Every documentation statement that names a retired memory identifier is historical phrasing, and every current-state claim matches `scripts/` at HEAD.
- `REQ-003`: The three guarded blocks match their manifests and are produced by the generator.
- `REQ-004`: The `docs/` scan-root decision is recorded, and the documentation-side check that enforces it is named.
- `REQ-005`: The documentation gates and the affected tests pass after the change.

## Implementation Target Files
**Freeze status**: Frozen (Step 8b: all 20 rows `Verified`; existence, concrete change, checkable evidence, and requirement links confirmed; no path appears in both `Implementation Target Files` and `Reference Files`).

This table is the canonical, frozen source of implementation scope for this Plan. Once
`Frozen`, `Implementation steps`, `Acceptance criteria`, and every downstream
`plan-to-implementation-procedure` document MUST reference file paths only from this
table — no other file may be treated as a modification target.

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Correct `SHARED-003` Title, Summary, and Observed Implementation; correct `SHARED-004` Title; keep `SHARED-005`, `SHARED-006`, `SHARED-008`, `SHARED-009` open with accurate wording; remove the reference to a deleted test file | `REQ-001` / `REQ-002` / `AC-001`, `AC-002` | `governance_03:177` Title asserts the code implements the retired model; `:187` and `:189` name `scripts/db/schema_sql.py` memory DDL, `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, and `config/agent.toml` keys that are absent at HEAD; `:191` names `tests/tools/test_legacy_memory_surface_inventory.py`, which does not exist; `:197` states retention is not implemented while `scripts/db/episodic_retention.py` exists | `tests/tools/test_check_needs_confirmation_inventory.py` | Verified |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Replace the stale `SHARED-007` citation with the closed state; reword the current-implementation claim for the retired memory model; state the `session` vector enablement as implemented | `REQ-001` / `REQ-002` / `AC-001`, `AC-002` | `adr_02_05_008:379` cites `SHARED-007` as a Known Issue while the item is closed (`git log -S "SHARED-007"` commit `510951768`); `:375` states the code still implements the dual memory model and the JSONL archive; `:331` states the `session` enablement condition is not implemented while `scripts/db/helper.py:137` loads `vec0` for `rag` and `session`; `:78` references `rebuild_vec()`, which is not defined under `scripts/` | `tests/tools/test_check_adr_reference.py` | Verified |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Replace the stale `SHARED-007` citation; record the retention periods as configured rather than undecided | `REQ-001` / `REQ-002` / `AC-001`, `AC-002` | `agent_11_01:61` cites `SHARED-007`; `:119` states the retention period per event type is undecided while `config/agent.toml:138` defines `memory_episodic_retention_periods` and `scripts/db/episodic_retention.py` implements it | `tests/tools/test_check_agent_docs_consistency.py` | Verified |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Reword the line that states the JSONL store and `/memory` are implemented today | `REQ-002` / `AC-002` | `agent_09_01:48` "the JSONL store and the `/memory` command are still implemented today and are tracked as removal-pending (SHARED-003)"; `scripts/agent/memory/` has no `jsonl_store.py` and `/memory` is not in `scripts/agent/commands/command_defs_list.py` | `tests/tools/test_check_agent_docs_consistency.py` | Verified |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | State the memory tables as retired rather than as tables `session.sqlite` holds | `REQ-002` / `AC-002` | `db_02:36` lists `memories`, `memories_fts`, `memories_vec`, `memory_links` as held by `session.sqlite`; `scripts/db/schema_sql.py` declares no such table (its session group is `sessions`, `messages`, `session_diagnostics`, `episodic_events`, `episodic_relations`); `:38` and `:40` describe `memories.session_id` and its retained value | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Remove the claim that `session.sqlite` owns a `memories_vec` vec0 table | `REQ-002` / `AC-002` | `db_03:66` names `memories_vec` (`session.sqlite`) as a table defined in `db/schema_sql.py`; the session vec table is `episodic_events_vec` (`scripts/db/schema_sql.py:158`) | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Remove the `upsert()` and `count_vec()` references and the present-tense write path for the retired tables | `REQ-002` / `AC-002` | `db_05:34` produces 3 `funcrefs` warnings (`upsert()`, `count_vec()` twice) and describes `add()`, `upsert()`, and `count_vec()` as current behavior; `scripts/agent/memory/store.py` exposes `get_event` and `search_events` only | `tests/tools/test_check_compat_shims.py` | Verified |
| `docs/41_db/db_08_active_databases.md` | Modify | State the session vector table as `episodic_events_vec` rather than `memories_vec` | `REQ-002` / `AC-002` | `db_08:56` states the vector schema is `memories_vec` with an L2 distance metric; `scripts/db/schema_sql.py:158` defines `episodic_events_vec` | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/01_overview/overview_01_03-arch-features.md` | Modify | Correct the vec0 table named for the `session` store | `REQ-002` / `AC-002` | `overview_01_03:61` names `session` (`memories_vec`) as the store that owns a vec0 table; `scripts/db/schema_sql.py:158` defines `episodic_events_vec`, and `scripts/db/helper.py:137` loads `vec0` for `rag` and `session` | `tests/tools/test_check_docs_consistency_checks.py` | Verified |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Remove the `prune_old_memories()` reference and the present-tense memory-layer description | `REQ-002` / `AC-002` | `agent_04_03:60` references `prune_old_memories()`, which is not defined under `scripts/`; `:64` describes `MemoryStore` persisting memory in the retired shape | `tests/tools/test_check_compat_shims.py` | Verified |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Remove the `_link_duplicates()` reference, remove the rows for configuration keys that no longer exist, and correct the rows that describe live keys as retired | `REQ-002` / `AC-002` | `agent_08_01:204` references `_link_duplicates()`, not defined under `scripts/`; `:200`, `:210`, `:211` list `memory_jsonl_dir`, `memory_retention_days`, `memory_max_pinned` as keys, while `config/agent.toml` defines none of them; `:201` and `:203` describe `memory_max_inject_semantic` and `memory_min_importance` as retired with removal pending, while `config/agent.toml:128` and `:130` define both; `:60` names `memory_retention_days` and `memory_max_pinned` among the current Memory keys | `tests/tools/test_check_compat_shims.py` | Verified |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Remove the `on_session_start()` entry | `REQ-002` / `AC-002` | `agent_12:210` references `on_session_start()`, not defined under `scripts/`; `scripts/agent/memory/services.py` exposes `__init__`, `get_activation_mode`, `on_session_stop`, `on_user_prompt` | `tests/tools/test_check_compat_shims.py` | Verified |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify | Remove the `/memory` row from the Built-in Command Index | `REQ-002` / `AC-003` | `agent_07_03:58` ERROR: the index lists `/memory`, which is not in `_COMMANDS` in `scripts/agent/commands/command_defs_list.py`; `tests/docs/test_command_docs_sync.py` compares the index with the registry | `tests/docs/test_command_docs_sync.py` | Verified |
| `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` | Modify | Replace the stale `SHARED-007` citation in the context-budget description | `REQ-001` / `AC-001` | `agent_07_08:43` cites `SHARED-007` as an open item; the failure contract is implemented in `scripts/agent/context_budget.py` (`FAIL_CLOSED_REASONS`, `REASON_IRREDUCIBLE_OVERFLOW`) | `tests/tools/test_check_agent_docs_consistency.py` | Verified |
| `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` | Modify | Reword the `/memory` mention so it uses the historical marker the command test recognizes | `REQ-002` / `AC-003` | `agent_07_01:40` names the retired `/memory` notice with the word `retired`, while `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_active_docs_match_registered_commands` exempts only lines containing `旧` or `legacy`, so the file is the source of that test's failure; `check_docs_consistency.py --domain agent` does not flag the line | `tests/docs/test_command_docs_sync.py` | Verified |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Regenerate the guarded `AUTO-GENERATED` block from `registry/manifests/memory_api.yaml` | `REQ-003` / `AC-004` | `tools/generate_reference_table.py --check` reports DRIFT for this file (`--type memory`); the block names `config_path.py`, `count_ops.py`, `import_ops.py`, `jsonl_store.py`, `pin_ops.py`, `rebuild_ops.py`, none of which exists | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Regenerate the guarded block from `registry/manifests/agent_api.yaml` | `REQ-003` / `AC-004` | `tools/generate_reference_table.py --check` reports DRIFT for this file (`--type agent`) | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Regenerate the guarded block from `registry/manifests/agent_api.yaml` | `REQ-003` / `AC-004` | `tools/generate_reference_table.py --check` reports DRIFT for this file (`--type agent_subpackages`); the block names `scripts/agent/commands/cmd_memory.py`, `memory_data_ops.py`, `memory_rebuild_ops.py`, `memory_status.py`, none of which exists | `tests/tools/test_generate_reference_table.py` | Verified |
| `docs/00_index.md` | Modify | Correct the task-scope mapping entry that names a retired module | `REQ-002` / `AC-002` | `docs/00_index.md:145` maps the memory layer by naming `jsonl_store` | `tests/tools/test_docs_index.py` | Verified |
| `tests/tools/test_removed_memory_surface_scan.py` | Modify | Record the `docs/` scan-root decision in the module docstring | `REQ-004` / `AC-005` | The docstring states that historical records outside the scan roots are not scanned and that `docs/` is amem009's row. `SCAN_ROOTS` is `scripts`, `config`, `deploy`, `tools`; extending it to `docs/` cannot pass because documentation must name retired identifiers as historical record: a feasibility run of the same name set over `docs/` reports 40 lines in 8 files (`agent_11_04` 22, `agent_14` 9, `agent_08_01` 4, `governance_03` 1, `agent_04_03` 1, `agent_08_03` 1, `agent_11_02` 1, `db_05` 1). The docs-side equivalent already exists in `tools/check_docs_consistency.py` (`removedfiles` with the `is_historical_line` exemption in `tools/_docs_consistency_lib.py`) | `tests/tools/test_removed_memory_surface_scan.py` | Verified |

## Reference Files
Files that must be read to implement the targets above, but MUST NOT be modified. Same
one-file-per-row discipline as `Implementation Target Files` above — no directories,
glob patterns, components, file groups, or vague phrases.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/db/schema_sql.py` | Establishes which tables the persisted schema declares at HEAD; the memory tables are absent | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` / `REQ-002` |
| `scripts/db/helper.py` | Establishes the stores that load `vec0` (`:137`), which the overview sentence must match | `docs/01_overview/overview_01_03-arch-features.md` / `REQ-002` |
| `scripts/agent/memory/services.py` | Establishes the surviving `MemoryServices` contract (`:48 get_activation_mode`, `on_session_stop`, `on_user_prompt`) | `docs/23_agent/agent_12_reference-api.md` / `REQ-002` |
| `scripts/agent/memory/store.py` | Establishes the surviving `MemoryStore` contract (`get_event`, `search_events`) | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` / `REQ-002` |
| `scripts/agent/commands/command_defs_list.py` | `_COMMANDS` is the command-registry source the command index must match | `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` / `REQ-002` |
| `scripts/agent/context_budget.py` | `FAIL_CLOSED_REASONS` and `REASON_IRREDUCIBLE_OVERFLOW` are the implemented failure contract that closes `SHARED-007` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` / `REQ-001` |
| `scripts/db/episodic_retention.py` | `EpisodicRetentionPolicy` and `run_retention` are the implemented retention evidence for `SHARED-004` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` / `REQ-001` |
| `config/agent.toml` | The current configuration keys; the retired memory keys are absent, `memory_episodic_retention_periods` is present at `:138` | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` / `REQ-002` |
| `config/documentation_canonical_sources.toml` | The Canonical Source Registry the documentation prose checks compare against | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` / `REQ-002` |
| `tools/check_docs_consistency.py` | Defines the domain checks and the historical-line exemption that documentation phrasing must satisfy | `REQ-002`, `REQ-005` |
| `tools/_docs_consistency_lib.py` | `is_historical_line` and `_HISTORICAL_MARKERS` define the markers that make a retired-name mention acceptable | `REQ-002`, `REQ-004` |
| `tools/generate_reference_table.py` | The generator that owns the three guarded blocks; the only permitted way to change them | `REQ-003` |
| `registry/manifests/memory_api.yaml` | The manifest the memory module reference block is generated from; confirmed clean at HEAD | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` / `REQ-003` |
| `registry/manifests/agent_api.yaml` | The manifest the agent reference blocks are generated from; confirmed clean at HEAD | `docs/23_agent/agent_13_reference-api-generated.md` / `REQ-003` |
| `scripts/agent/memory/models.py` | The `ConsistencyReport` docstring at `:102` names the retired tables and is read by the generator; out of scope, so the regenerated block can still reprint that claim | `REQ-003` / Risk |
| `docs/10_adr/adr_01_index.md` | The ADR index rows that record invariant evidence; `:226` and `:228` cite `SHARED-003` as Not verified. Its rows are the validation-gate issue's scope | `REQ-001` / Out-of-Scope |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | `:365` records `AAL-042` as approved; no Part 5 row is required, so the file needs no change | `REQ-001` |
| `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md` | `:240` was flagged by the stale-claim scan only because `Restart semantics` contains the substring `semantic`; the statement is correct, so the file needs no change | `REQ-002` |
| `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md` | `:200-202` states a bounded-growth rule as required but not implemented; genuinely open under `SHARED-006`, so it stays as written | `REQ-001` |
| `docs/24_eventbus/eventbus_07_configuration-and-operations.md` | `:183` and `:201` distinguish implemented retention from the unimplemented archive bounded-growth rule; correct as written | `REQ-001` |
| `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md` | `:24` names `prune_old_memories` with a `retired` marker, so the historical exemption applies and no change is needed | `REQ-002` |
| `docs/23_agent/agent_08_03_configuration-tools-memory.md` | `:70` names the retired keys with a `retired` marker; correct as written | `REQ-002` |
| `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` | `:52` mentions `MemoryEntry` as a historical contrast; correct as written | `REQ-002` |

## Acceptance Criteria
- `AC-001`: Each Part 1 memory item in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` describes only sub-claims that are unimplemented at HEAD, and no documentation cites a closed governance item as open. `REQ-001`
- `AC-002`: Every documentation line that names a retired memory identifier carries one of the markers `tools/_docs_consistency_lib.py` recognizes (`legacy`, `historical`, `archive only`, `resolved`, `was:`, `removed`, `deprecated`, `no separate`, `削除済み`, `旧`), and every current-state claim matches `scripts/` and `config/agent.toml` at HEAD. `REQ-002`
- `AC-003`: `uv run python tools/check_docs_consistency.py --domain agent` reports 0 errors and 0 warnings, and the domains `db`, `eventbus`, `overview`, `shared` report no issues. `REQ-002`
- `AC-004`: `uv run python tools/generate_reference_table.py --check` exits 0, and the three blocks differ from their HEAD state only by generator output. `REQ-003`
- `AC-005`: `tests/tools/test_removed_memory_surface_scan.py` keeps `SCAN_ROOTS` without `docs/` and its docstring names `tools/check_docs_consistency.py` as the docs-side enforcement. `REQ-004`
- `AC-006`: `uv run python tools/check_compat_shims.py --check-doc-symbols` reports 0 issues, so `tests/tools/test_check_compat_shims.py::TestProductionCategoryZero::test_real_repo_manifest_passes` and the live-manifest test pass. `REQ-005`
- `AC-007`: `uv run python tools/run_validation_gates.py` reports no failure for the changed files, including `check_docs_quality`, `check_docs_structure`, `check_docs_content_policy`, `check_needs_confirmation_inventory`, `check_canonical_source_registry`, `check_canonical_source_conflicts`, and `check_tool_descriptions_sync`. `REQ-005`

## Tests
- `REQ-001`: `tests/tools/test_check_needs_confirmation_inventory.py` must pass after the governance rewording; the governance items are the inventory source, so removing a `Needs-Confirmation` marker without resolving the item is not allowed.
- `REQ-002`: `tests/tools/test_check_agent_docs_consistency.py` and `tests/tools/test_check_docs_consistency_checks.py` are the enforcing tests; they read `docs/` and `scripts/`, so they fail again if a retired-name mention loses its historical marker.
- `REQ-003`: `tests/tools/test_generate_reference_table.py` guards the generator contract; the regenerated blocks are verified by `--check`, not by an assertion on the prose.
- `REQ-004`: `tests/tools/test_removed_memory_surface_scan.py` verifies the scan roots and the name set; the docstring change is verified by reading, not by execution.
- `REQ-005`: `tests/tools/test_check_compat_shims.py` (2 failing tests at HEAD), `tests/docs/test_command_docs_sync.py` (2 failing tests at HEAD), `tests/docs/test_db_ownership_boundaries.py`, `tests/db/test_episodic_retention.py`, `tests/agent/memory/test_memory_store.py`, `tests/agent/test_context_budget.py` are run after the change. Three of the 4 currently failing tests are expected to change state; `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` is expected to keep failing because its assertion contradicts the retired command contract and is not this Plan's row (UNK-01). No other test may change state.
- Deterministic execution: the affected tests read committed repository text and import nothing from runtime services. `tests/tools/test_check_compat_shims.py::TestProductionCategoryZero::test_real_repo_manifest_passes` runs the checker against the repository at HEAD, so it changes state only through this Plan's documentation edits. No wall-clock, random, network, or filesystem-order dependence.
- Coverage gap: the symbol checks are best-effort (each message says "verify manually") and read only backticked names, so prose that describes a retired table without a backtick is not caught; the documentation quality checks are structural, not semantic. Mitigation: the per-file stale-claim scan in this Plan is the semantic check, and AC-002 states the phrasing rule that a later phase can re-run.
- Flaky risk: `N/A` — the 4 failing tests reproduce on every run.

## Documentation Impact
- Yes: this Plan is a documentation change. Per `docs/00_index.md`'s "Document References by Task" mapping, the driven entries are the memory layer mapping (governance and Agent memory references) and the DB schema and API/operations mappings; the requirements that drive it are `REQ-001` and `REQ-002`. The files named in the Implementation Target Files table are the rows of those mappings.
- Chat language is Japanese; `docs/` content is written in English per `rules/skill-runtime.md` Output language.

## Assumptions
- A1: The Issue's documentation filenames are stale. `docs/41_db/db_05_architecture_and_schema-semantic-memory-storage.md` and `docs/41_db/db_08_api_and_operations-semantic-memory-api.md` do not exist; the current files are `db_05_api_and_operations-protocol-and-backend.md` and `db_08_active_databases.md`. `agent_11_02` is `agent_11_02_memory-gate-data-model-search.md` and `agent_11_03` is `agent_11_03_memory-module-reference.md`. Status: Verified.
- A2: Part 1 lists only open items, so the absence of `EVENTBUS-002` and `SHARED-007` is correct behavior and no item is re-added. Status: Verified (Part 5 ledger, `git log -S "SHARED-007"` commit `510951768`).
- A3: `pinned` is not a retired name: `scripts/shared/types.py:27` defines it and the allowlists in `scripts/agent/history_selection_policy.py` and `scripts/agent/message_schema.py` use it. Documentation that calls it pending removal is stale; naming it is not a violation. Status: Verified.
- A4: Activation-mode claims recorded as pending are implemented (`scripts/agent/memory/services.py:48`, the FTS-only fallback in `scripts/agent/memory/retriever.py`, the optional vector write in `scripts/agent/memory/write_ops.py`), so they are recorded as implemented. Status: Verified.
- A5: `SHARED-004` to `SHARED-006`, `SHARED-008`, `SHARED-009` remain open; this Plan changes wording only and closes no item. Status: Verified against `scripts/db/episodic_retention.py`, `scripts/shared/tool_catalog.py`, `scripts/audit_store/`.
- A6: `AAL-042` and `AAL-011` need no Part 5 row because both are recorded as approved in their ADR Approval Records (`adr_02_04_006:365`, `adr_02_05_008:417`). Status: Verified.
- A7: The generator reads `scripts/` docstrings, so a regenerated block can still print the stale table claim from `scripts/agent/memory/models.py:102`. AC-004 requires the block to match the manifest, not to be semantically current. Status: Needs confirmation.
- A8: `docs/` stays out of `SCAN_ROOTS`; the decision is recorded, not assumed. Status: Decision (see `Design`).
- A9: The overlap on `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with the `AUDITSQL-004` plan (Audit intent before dispatch) is compatible. That plan adds Needs Confirmation entries in Part 2 for the MCP reconciliation details; this Plan changes the wording of Part 1 items only, and `SHARED-009` stays open in both, so neither design changes the other's rows. Its evidence citation of the `SHARED-009` Observed Implementation line becomes stale after this Plan rewords that line, which is a citation-freshness consequence, not a contradiction. Status: Decision (overlap judgment, Step 8b post-freeze check).
- A10: The overlap on `docs/41_db/db_02_architecture_and_schema-schema-reference.md` with the `AUDITSQL-004` plan is compatible. That plan's row verifies only that the `tool_call_state.state` CHECK vocabulary is unchanged; this Plan's row rewords the memory-table statements in the same file, which is a different part of the content. Status: Decision (overlap judgment, Step 8b post-freeze check).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether `tests/docs/test_command_docs_sync.py`'s assertion that `/memory` is registered is this Plan's row or the validation-gate issue's. The test contradicts ADR-008 and `_COMMANDS` at HEAD | The validation-gate issue's scope statement does not name test files | Ask the issue owner, or run the test after the index row is removed and record that it still fails; the assertion itself is not this Plan's row | False |
| UNK-02 | Whether `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md:40` had to be reworded, because `tests/docs/test_command_docs_sync.py` exempts only `旧` and `legacy` and the line used `retired` | The test's marker rule | Resolved: the test's rule was read at HEAD and it does not accept `retired`, so the file is recorded as target row 15 and the line is reworded to `legacy` | False |
| UNK-03 | Whether `_HISTORICAL_MARKERS` may be extended so the docs-side check accepts the retired names that must survive as historical record | No maintainer decision on the checker contract; extending it changes behavior for every domain | Approval decision; not needed if the existing markers cover the reworded lines, which the current scan shows they do | False |
| UNK-04 | Whether the regenerated memory block is acceptable while `scripts/agent/memory/models.py:102` still names the retired tables in its docstring | Whether the documentation policy treats a generator-printed docstring line as a documentation claim | Confirm with the docstring's owner; if it must change, that change belongs to the implementation-code scope, not this Plan | False |
| UNK-05 | Whether `SHARED-009` covers the Audit Writer process only or also the audit query interface, which `docs/41_db/db_10_audit_store.md:27` splits from `NC-004` | No ledger row that scopes the item | Read the item's Target field with the governance owner before rewording | False |

## Affected areas
Dependency graphing (Path B): no runtime consumer reads `docs/`. Each row's consumers are
the documentation checkers in `tools/` and their tests, plus the citation count inside `docs/`.
Operational dependency inspection: `N/A` — a documentation-only change touches no service,
socket, lock file, or database. Verified with `ss` at HEAD: the only listening ports are the
Agent HTTP and MCP services, and none of them reads `docs/`.

| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Documentation only; read by `tools/check_needs_confirmation_inventory.py`; cited by 40 files in `docs/` | 49 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | Modify | Documentation only; read by `tools/check_adr_reference.py`; cited by 21 files in `docs/` | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent`; cited by 9 files in `docs/` | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_09_01_data-layer-session-db.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent`; cited by 17 files in `docs/` | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain db`; cited by 14 files in `docs/` | 11 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain db`; cited by 12 files in `docs/` | 18 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain db` and `tools/check_compat_shims.py --check-doc-symbols`; cited by 6 files in `docs/` | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/41_db/db_08_active_databases.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain db`; cited by 16 files in `docs/` | 14 | High (100% single author) | not applicable (rsynced) |
| `docs/01_overview/overview_01_03-arch-features.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain overview`; cited by 4 files in `docs/` | 1 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent` and `tools/check_compat_shims.py --check-doc-symbols`; cited by 6 files in `docs/` | 10 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent` and `tools/check_compat_shims.py --check-doc-symbols`; cited by 11 files in `docs/` | 8 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_12_reference-api.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent` and `tools/check_compat_shims.py --check-doc-symbols`; cited by 7 files in `docs/` | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent` (ERROR level) and `tests/docs/test_command_docs_sync.py`; cited by 13 files in `docs/` | 4 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` | Modify | Documentation only; read by `tools/check_docs_consistency.py --domain agent`; cited by 10 files in `docs/` | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` | Modify | Documentation only; read by `tests/docs/test_command_docs_sync.py`, which lists the file explicitly; cited by 11 files in `docs/` | 2 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | Modify | Generator-owned block; written only by `tools/generate_reference_table.py --type memory`; cited by 3 files in `docs/` | 7 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_13_reference-api-generated.md` | Modify | Generator-owned block; written only by `tools/generate_reference_table.py --type agent`; cited by 4 files in `docs/` | 28 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | Modify | Generator-owned block; written only by `tools/generate_reference_table.py --type agent_subpackages`; cited by 4 files in `docs/` | 21 | High (100% single author) | not applicable (rsynced) |
| `docs/00_index.md` | Modify | Documentation only; read by `tools/check_docs_structure.py` and `tests/tools/test_docs_index.py`; cited by 9 files in `docs/` | 2 | High (100% single author) | not applicable (rsynced) |
| `tests/tools/test_removed_memory_surface_scan.py` | Modify | Test only; no runtime consumer; the docstring is read by no tool | 1 | High (100% single author) | not applicable (rsynced) |

## Design
- Phrasing rule instead of symbol removal. A retired identifier may stay in documentation
  only as a historical record; the row's line must contain a marker from
  `tools/_docs_consistency_lib.py` (`retired`, `legacy`, `historical`, `was:`, `removed`,
  `deprecated`, `resolved`). Lines that already carry one are not touched, which is why
  `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`,
  `docs/23_agent/agent_08_03_configuration-tools-memory.md`, and
  `docs/23_agent/agent_11_02_memory-gate-data-model-search.md` are reference rows.
- Governance records state facts about HEAD. A Part 1 item keeps its Title only when the Title
  still describes HEAD; otherwise the Title is rewritten to the surviving sub-claim and the
  resolved state is recorded in Part 5. `SHARED-007` is not re-added to Part 1.
- Generator ownership (ADR-015 INV-01): the three drifted blocks are changed only by running
  `uv run python tools/generate_reference_table.py --type agent|agent_subpackages|memory`. No
  hand edit inside an `AUTO-GENERATED` block, and no allowance entry is added to
  `check_compat_shims.py`, because the manifest is already clean and the drift is in the committed
  block copy.
- Scan-root decision (row 20): `docs/` stays out of `SCAN_ROOTS`. A scan asserts absence, while
  documentation is required to name retired identifiers as historical record, so the two cannot
  share a root. The alternative (adding `docs/` to `SCAN_ROOTS`) was rejected: it fails on 40 lines
  in 8 files, and the docs-side enforcement already exists as the `removedfiles` check with the
  `is_historical_line` exemption. The row records that boundary in the docstring, which is the only
  place the decision is written down.
- Predictable fallout check: `docs/` gates (`check_docs_quality`, `check_docs_structure`,
  `check_docs_content_policy`), the citation and inventory checks (`check_needs_confirmation_inventory`,
  `check_canonical_source_registry`, `check_canonical_source_conflicts`,
  `check_glossary_term_classification`), and the generator check. `check_tool_descriptions_sync` is
  unaffected because no `tools/` behavior changes.
- Consumer scan (`tools/scan_change_consumers.py`): no symbol is removed or renamed, so no consumer
  row is created; the only consumers are the checkers listed in `Affected areas`.

## Implementation steps
1. **Phase 1: Governance record**
   - [ ] Rewrite `SHARED-003` Title, Summary, Observed Implementation, and Recommended Action so each named path is either present at HEAD or marked as historical, and replace the reference to the deleted test file (row 1, `REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
   - [ ] Rewrite `SHARED-004` Title to the surviving open sub-claim; keep `SHARED-005`, `SHARED-006`, `SHARED-008`, `SHARED-009` open and confirm each statement against `scripts/` (row 1, `REQ-001`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
2. **Phase 2: ADR citation**
   - [ ] Replace the `SHARED-007` Known Issue citation with the closed state, reword the current-implementation claim for the retired memory model, state the `session` vector enablement as implemented, and remove the `rebuild_vec()` reference (row 2, `REQ-001`, `REQ-002`; `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`).
3. **Phase 3: Agent memory documentation**
   - [ ] Replace the `SHARED-007` citation and record the configured retention periods in the memory overview (row 3, `REQ-001`, `REQ-002`; `docs/23_agent/agent_11_01_memory-overview-and-modes.md`).
   - [ ] Reword the line that states the JSONL store and `/memory` are implemented today (row 4, `REQ-002`; `docs/23_agent/agent_09_01_data-layer-session-db.md`).
4. **Phase 4: DB documentation**
   - [ ] Mark the memory tables as retired in the schema reference and remove the `memories.session_id` current-state description (row 5, `REQ-002`; `docs/41_db/db_02_architecture_and_schema-schema-reference.md`).
   - [ ] Correct the session vector table name in the migration and scaling document (row 6, `REQ-002`; `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`).
   - [ ] Remove the `upsert()` and `count_vec()` references and the present-tense write path for the retired tables (row 7, `REQ-002`; `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`).
   - [ ] Correct the session vector table name in the active databases document (row 8, `REQ-002`; `docs/41_db/db_08_active_databases.md`).
5. **Phase 5: Overview documentation**
   - [ ] Correct the vec0 table named for the `session` store so it matches `scripts/db/schema_sql.py` (row 9, `REQ-002`; `docs/01_overview/overview_01_03-arch-features.md`).
6. **Phase 6: Remaining Agent documentation and the command index**
   - [ ] Remove the `prune_old_memories()` reference and the present-tense memory-layer description (row 10, `REQ-002`; `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`).
   - [ ] Remove the `_link_duplicates()` reference and the rows for configuration keys that no longer exist (row 11, `REQ-002`; `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`).
   - [ ] Remove the `on_session_start()` entry (row 12, `REQ-002`; `docs/23_agent/agent_12_reference-api.md`).
   - [ ] Remove the `/memory` row from the Built-in Command Index (row 13, `REQ-002`; `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`).
   - [ ] Replace the `SHARED-007` citation in the context-budget description (row 14, `REQ-001`; `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`).
   - [ ] Reword the `/memory` mention to use the `legacy` marker that `tests/docs/test_command_docs_sync.py` recognizes (row 15, `REQ-002`; `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`).
7. **Phase 7: Generated references**
   - [ ] Run `uv run python tools/generate_reference_table.py --type memory` and commit the regenerated block (row 16, `REQ-003`; `docs/23_agent/agent_11_04_memory-module-reference-generated.md`).
   - [ ] Run `uv run python tools/generate_reference_table.py --type agent` and commit the regenerated block (row 17, `REQ-003`; `docs/23_agent/agent_13_reference-api-generated.md`).
   - [ ] Run `uv run python tools/generate_reference_table.py --type agent_subpackages` and commit the regenerated block (row 18, `REQ-003`; `docs/23_agent/agent_14_reference-api-subpackages-generated.md`).
8. **Phase 8: Index mapping**
   - [ ] Correct the task-scope mapping entry that names a retired module (row 19, `REQ-002`; `docs/00_index.md`).
9. **Phase 9: Decision record and verification**
   - [ ] Record the `docs/` scan-root decision and the docs-side enforcement in the test docstring (row 20, `REQ-004`; `tests/tools/test_removed_memory_surface_scan.py`).
   - [ ] Deployment validation check: `deploy/` files are not touched; `rsync` copies `docs/` to the deployed documentation, so confirm the deployed copy is current after the commit (`REQ-005`; no `deploy.sh` change is required).

### Release units
**Unit**: documentation symbol references | **Phases**: 2, 6, 7 | **Reason**: `tests/tools/test_check_compat_shims.py::TestProductionCategoryZero::test_real_repo_manifest_passes` and `::test_live_manifest_is_clean` evaluate the whole `docs/` set at once, so they stay red until every stale symbol reference in phases 2, 6, and 7 is removed; `check_docs_consistency.py --domain agent` needs phases 6 and 7 together for the same reason.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| Rows 1, 2, 3, 14 (governance citations) | Integration (checker reads `docs/` and `scripts/`) | `uv run python tools/check_canonical_source_registry.py`, `uv run python tools/check_canonical_source_conflicts.py`, `uv run python tools/check_needs_confirmation_inventory.py`, `uv run python tools/check_glossary_term_classification.py` | 0 findings; no citation to a closed item |
| Rows 4-13, 15, 19 (current-state claims) | Integration (checker reads `docs/` against `scripts/` and `config/agent.toml`) | `uv run python tools/check_docs_consistency.py --domain agent`, `--domain db`, `--domain overview`, `--domain shared` | `agent`: 0 errors and 0 warnings; `db`, `eventbus`, `overview`, `shared`: no issues |
| Rows 16, 17, 18 (guarded blocks) | Unit (generator contract) | `uv run python tools/generate_reference_table.py --check` | exit 0, no DRIFT line |
| Row 20 (scan roots) | Unit (test policy) | `uv run pytest tests/tools/test_removed_memory_surface_scan.py -q` | passes with `SCAN_ROOTS` unchanged |
| Rows 13, 15 (command references) | Integration | `uv run pytest tests/docs/test_command_docs_sync.py -q` | `test_active_docs_match_registered_commands` passes (rows 13 and 15); `test_memory_commands_in_registry` is recorded as still failing (UNK-01) |
| Documentation gates for every changed row | Integration (gate tool) | `uv run python tools/run_validation_gates.py` | no failure |
| Affected tests | Regression | `uv run pytest tests/tools/test_check_compat_shims.py tests/tools/test_generate_reference_table.py tests/docs/ tests/tools/test_removed_memory_surface_scan.py -q` | 3 tests change from failing to passing; `tests/docs/test_command_docs_sync.py::TestCommandDocsSync::test_memory_commands_in_registry` stays failing (UNK-01); no other test changes state |
| Full suite | Regression | `uv run pytest` | no new failure |

## Risks
- **Risk**: the regenerated memory block still prints the stale table claim from `scripts/agent/memory/models.py:102`, which is out of this Plan's scope → **Mitigation**: AC-004 requires the block to match the manifest, not to be semantically current; the docstring is recorded as a reference row and handed to the implementation-code scope.
- **Risk**: rewording can remove a `Needs-Confirmation` marker for an item that is still open → **Mitigation**: run `check_needs_confirmation_inventory.py` in the validation plan; only statements verified against `scripts/` are changed.
- **Risk**: the phrasing rule relies on the checker's marker list, so a line that reads as historical to a human may still fail the check → **Mitigation**: keep the marker inside the same line as the retired name, which is the convention the check implements.
- **Risk**: amem008's `Execution Status` rows 1-10 are not `Completed`, so the state this Plan documents may change before its fence test lands → **Mitigation**: every row's evidence is verified at HEAD `f6dc204298bcf11457399d5f7f046e0436039203` and re-verified before commit.
- **Risk**: hand-editing inside a guarded block breaks ADR-015 INV-01 and re-introduces drift → **Mitigation**: rows 16-18 are changed only by the generator, and `--check` is the acceptance test.
- **Risk**: `Bus Factor` is High for every row, so the corrected wording depends on a single author's convention → **Mitigation**: the acceptance criteria are machine-checked by the documentation gates rather than by review.
- **Risk**: `tests/docs/test_command_docs_sync.py` may stay red after this Plan's change → **Mitigation**: recorded as UNK-01 and handed to the validation-gate issue; the Plan does not change tests outside row 20.

## Execution Status

Table structure, status/type vocabulary, and general guidance: see
`templates/execution-status.md`. Default rows for a freshly generated Plan (replace
with the Plan's actual steps once Implementation steps are broken down):

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Governance record | Pending | — | — | Rows 1 |
| 2 | ADR citation | Pending | — | — | Row 2; part of release unit "documentation symbol references" |
| 3 | Agent memory documentation | Pending | — | — | Rows 3, 4 |
| 4 | DB documentation | Pending | — | — | Rows 5-8 |
| 5 | Overview documentation | Pending | — | — | Row 9 |
| 6 | Remaining Agent documentation and command index | Pending | — | — | Rows 10-15; part of release unit "documentation symbol references" |
| 7 | Generated references | Pending | — | — | Rows 16-18; generator only; part of release unit "documentation symbol references" |
| 8 | Index mapping | Pending | — | — | Row 19 |
| 9 | Decision record and verification | Pending | — | — | Row 20; requires the validation gates and the full suite |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | Rows 1-8 document the state produced by the completed rows of amem008; if its unfinished rows land after this Plan's evidence was taken, the claims must be re-verified | No | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 2026-12-05
- **Evidence revision**: f6dc204298bcf11457399d5f7f046e0436039203
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md`, `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`, `docs/41_db/db_08_active_databases.md`, `docs/01_overview/overview_01_03-arch-features.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`, `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_12_reference-api.md`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`, `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md`, `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`, `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/23_agent/agent_13_reference-api-generated.md`, `docs/23_agent/agent_14_reference-api-subpackages-generated.md`, `docs/00_index.md`, `tests/tools/test_removed_memory_surface_scan.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Requirements 2 and the Part 1 Active Items rule (`governance_03:177`, `:189`, `:197`); `SHARED-007` closed by commit `510951768` | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-001, AC-002 | `tests/tools/test_check_needs_confirmation_inventory.py` | Confirmed by repository evidence |
| REQ-002 | `governance_03:177` Title asserts the code implements the retired model; `:187` and `:189` name `scripts/db/schema_sql.py` memory DDL, `jsonl_store.py`, `import_ops.py`, `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, and `config/agent.toml` keys that are absent at HEAD; `:191` names `tests/tools/test_legacy_memory_surface_inventory.py`, which does not exist; `:197` states retention is not implemented while `scripts/db/episodic_retention.py` exists | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-001, AC-002 | `tests/tools/test_check_needs_confirmation_inventory.py` | Confirmed by repository evidence |
| REQ-001 | Stale citation at `adr_02_05_008:379` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 2 | AC-001, AC-002 | `tests/tools/test_check_adr_reference.py` | Confirmed by repository evidence |
| REQ-002 | `adr_02_05_008:379` cites `SHARED-007` as a Known Issue while the item is closed (`git log -S "SHARED-007"` commit `510951768`); `:375` states the code still implements the dual memory model and the JSONL archive; `:331` states the `session` enablement condition is not implemented while `scripts/db/helper.py:137` loads `vec0` for `rag` and `session`; `:78` references `rebuild_vec()`, which is not defined under `scripts/` | `docs/10_adr/adr_02_05_008_db-seven-sqlite-store-separation.md` | 2 | AC-001, AC-002 | `tests/tools/test_check_adr_reference.py` | Confirmed by repository evidence |
| REQ-001 | Stale citation at `agent_11_01:61` | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-001, AC-002 | `tests/tools/test_check_agent_docs_consistency.py` | Confirmed by repository evidence |
| REQ-002 | `agent_11_01:61` cites `SHARED-007`; `:119` states the retention period per event type is undecided while `config/agent.toml:138` defines `memory_episodic_retention_periods` and `scripts/db/episodic_retention.py` implements it | `docs/23_agent/agent_11_01_memory-overview-and-modes.md` | 3 | AC-001, AC-002 | `tests/tools/test_check_agent_docs_consistency.py` | Confirmed by repository evidence |
| REQ-002 | Issue Requirements 3 and 4; historical-marker rule in `tools/_docs_consistency_lib.py` | `docs/23_agent/agent_09_01_data-layer-session-db.md` | 3 | AC-002 | `tests/tools/test_check_agent_docs_consistency.py` | Confirmed by repository evidence |
| REQ-002 | `db_02:36` against `scripts/db/schema_sql.py` | `docs/41_db/db_02_architecture_and_schema-schema-reference.md` | 4 | AC-002 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-002 | `db_03:66` against `scripts/db/schema_sql.py:158` | `docs/41_db/db_03_architecture_and_schema-migration-and-scaling.md` | 4 | AC-002 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-002 | `db_05:34` `funcrefs` warnings | `docs/41_db/db_05_api_and_operations-protocol-and-backend.md` | 4 | AC-002 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | `db_08:56` against `scripts/db/schema_sql.py:158` | `docs/41_db/db_08_active_databases.md` | 4 | AC-002 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-002 | `overview_01_03:61` against `scripts/db/helper.py:137` | `docs/01_overview/overview_01_03-arch-features.md` | 5 | AC-002 | `tests/tools/test_check_docs_consistency_checks.py` | Confirmed by repository evidence |
| REQ-002 | `agent_04_03:60` `prune_old_memories()` | `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md` | 6 | AC-002 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | `agent_08_01:204` and the key rows at `:200`, `:210`, `:211` (absent from `config/agent.toml`) and `:201`, `:203` (live keys described as retired) | `docs/23_agent/agent_08_01_configuration-loading-agent-config.md` | 6 | AC-002 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | `agent_12:210` `on_session_start()` | `docs/23_agent/agent_12_reference-api.md` | 6 | AC-002 | `tests/tools/test_check_compat_shims.py` | Confirmed by repository evidence |
| REQ-002 | `agent_07_03:58` ERROR against `_COMMANDS` | `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md` | 6 | AC-003 | `tests/docs/test_command_docs_sync.py` | Confirmed by repository evidence |
| REQ-001 | Stale citation at `agent_07_08:43` | `docs/23_agent/agent_07_08_cli-and-commands-slash-commands-context-plan.md` | 6 | AC-001 | `tests/tools/test_check_agent_docs_consistency.py` | Confirmed by repository evidence |
| REQ-002 | `agent_07_01:40` `/memory` mention without the marker `tests/docs/test_command_docs_sync.py` accepts (`旧` or `legacy`) | `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md` | 6 | AC-003 | `tests/docs/test_command_docs_sync.py` | Confirmed by repository evidence |
| REQ-003 | Issue Requirement 4; `generate_reference_table.py --check` DRIFT for `--type memory` | `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | 7 | AC-004 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-003 | DRIFT for `--type agent` | `docs/23_agent/agent_13_reference-api-generated.md` | 7 | AC-004 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-003 | DRIFT for `--type agent_subpackages` | `docs/23_agent/agent_14_reference-api-subpackages-generated.md` | 7 | AC-004 | `tests/tools/test_generate_reference_table.py` | Confirmed by repository evidence |
| REQ-002 | `docs/00_index.md:145` names `jsonl_store` in the task mapping | `docs/00_index.md` | 8 | AC-002 | `tests/tools/test_docs_index.py` | Confirmed by repository evidence |
| REQ-004 | Issue Requirement 11 and the scan test docstring; feasibility run over `docs/` (40 lines in 8 files) | `tests/tools/test_removed_memory_surface_scan.py` | 9 | AC-005 | `tests/tools/test_removed_memory_surface_scan.py` | Derived from confirmed evidence |
| REQ-005 | Issue Requirement 4 and the `rules/tool-gates.md` docs rows | N/A: validation-only requirement, no target file | 9 | AC-006, AC-007 | `uv run python tools/run_validation_gates.py, uv run pytest` | Confirmed by repository evidence |
