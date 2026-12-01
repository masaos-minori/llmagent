## Goal
- Record the verified impact map of the legacy Agent Memory surface and the replacement-first
  cutover sequence as this Plan's own deliverable, so the destructive removal that amem008
  carries runs on a verified call-site inventory and an order that builds and validates
  Repository Context and Episodic Memory before any legacy path is deleted. This Plan changes
  no production behavior and claims no removal row.

## Priority
High

## Scope
- **In-Scope**:
  - A symbol-and-setting inventory by real name (verified that `pin_memory` and `unpin_memory`
    have no match anywhere; the real names are `pin` / `unpin` in `scripts/agent/memory/pin_ops.py`).
  - A classification of every reference into one of the six categories the source issue names:
    delete, replace with Repository Context, replace with Episodic Memory, move to diagnostics,
    retain as shared SQLite infrastructure, preserve as historical documentation.
  - Memory service construction, dependency injection, startup, shutdown, configuration reload,
    and session-end extraction call sites.
  - Session DB schema creation, schema fingerprinting, archive-and-recreate, backup, restore,
    and consistency-check paths.
  - CLI registry, help, completion, `/stats`, `/context`, `/debug verbose`, and `/reload` owners.
  - The manifests and generators that produce the Memory API reference.
  - Test classification (remove, rewrite, retain) and documentation classification.
  - The replacement-first cutover sequence and the list of required paths that do not exist yet.
- **Out-of-Scope**:
  - Any production code, configuration, schema, test, or `docs/` change.
  - The Episodic Memory and Repository Context implementation (amem002, amem003).
  - Re-producing the per-file removal inventory that `SHARED-003` and
    `tests/tools/test_legacy_memory_surface_inventory.py` already carry; this Plan reconciles with
    them and adds only the dimensions they do not cover.
  - An in-place Session DB migration.
- **Dependencies**: `N/A: none` for this Plan itself — it blocks amem002 and amem003 rather than
  waiting for them. The overlap with adrr010 is a scope boundary, recorded in Assumptions.
  - **Depends on**: N/A: none

## Background
Source: bundle item H-01. Every claim below was re-verified against current source at
`83832ebdd2f8061727afe89ebb451b7c77dfbca3` (Step 2, Step 3):

- The legacy surface exists today: `scripts/agent/memory/jsonl_store.py`, `import_ops.py`,
  `pin_ops.py`, `config_path.py`, `rebuild_ops.py`, and the four `/memory` handler files in
  `scripts/agent/commands/`.
- `pin_memory` and `unpin_memory` have no match in the repository; pinning is `pin()` at
  `scripts/agent/memory/pin_ops.py:57` and the `pinned` column in `scripts/db/schema_sql.py`.
- `write_semantic` and `write_episodic` each match exactly one file under `scripts/` and one
  under `tests/` (issue claim confirmed).
- The `/memory` route is registered at `scripts/agent/commands/command_defs_list.py` and wired
  through `scripts/agent/commands/registry.py` to `cmd_memory.py`, `memory_data_ops.py`,
  `memory_rebuild_ops.py`, `memory_status.py`.
- `scripts/agent/history/` does not exist; the history code is `scripts/agent/history.py` and
  `scripts/agent/history_selection_policy.py`. `scripts/agent/repository_context/` does not
  exist (new work, amem002).
- New finding at verification time: `pinned` carries three distinct meanings in the repository.
  The legacy Memory column, a message-level flag used by history compression
  (`scripts/shared/types.py:27`, `scripts/agent/message_schema.py:31-34`,
  `scripts/agent/history_selection_policy.py:48-167`), and unrelated homonyms (connection
  pinning in `scripts/mcp_servers/bounded_fetch.py`, `scripts/mcp_servers/web_search/search_provider.py`,
  `scripts/rag/ingestion/crawler_utils.py`, compare-and-swap wording in `scripts/agent/workflow/state_store.py`).
  The inventory must classify by meaning, not by the word.
- New finding: `rebuild_fts` is split between the legacy Memory half
  (`scripts/agent/memory/rebuild_ops.py`, `scripts/agent/commands/memory_rebuild_ops.py`) and a
  shared RAG half (`scripts/agent/services/rag_maintenance_service.py:50`,
  `scripts/db/rag_consistency.py:214,232`, `scripts/agent/commands/cmd_session.py:178,184,441`)
  that is a feature outside Memory and must not be removed.
- New finding: `scripts/agent/orchestrator.py`, `scripts/agent/llm_turn_executor.py`, and
  `scripts/agent/llm_turn_runner.py` carry no Memory reference at all, although the source issue
  lists them as target areas.

Re-verified at `d8f066c09a33cbc334cb83c0f587b1f2939d6bbb` (2026-12-01, `plan-to-implementation-procedure`
Step 3a). `tools/check_evidence_freshness.py check` reports 63 cited files unchanged since the
evidence revision, so the claims below should reproduce; four did not and are corrected in place:

- `pinned` in `scripts/` is 32 files, not 15. The three-meaning rows must sum to 32: 21 files use
  the Memory column or the memory-entry flag, 4 carry the word inside the retired key name
  `memory_max_pinned`, 3 are the history-compression message flag, 4 are homonyms. `tests/` (61) and
  `docs/` (16) reproduce as stated.
- `/stats` is not Memory-free. `scripts/agent/commands/cmd_config_stats.py` reads the memory services
  (`:31-32`, `:43-44`) and prints the memory diagnostics counters (`:92-96`, `:130-136`). Only
  `/debug verbose` is a negative result. `/stats` is therefore a diagnostics consumer, not an owner
  with no Memory content.
- `deploy/init_db.sh` is a `memory_links` owner (`deploy/init_db.sh:48`), not a `memory_jsonl_dir`
  owner; the 8 `scripts/` files for `memory_jsonl_dir` are named in the corrected symbol row.
- The `rebuild_fts` Memory half is `scripts/agent/memory/rebuild_ops.py` and
  `scripts/agent/memory/store.py:239`. `scripts/agent/commands/memory_rebuild_ops.py` calls
  `rebuild_ops` but carries no `rebuild_fts` literal, so it is a consumer, not a count member.
- Test hit counts (REQ-007) do not reproduce with the measure stated in that section; 39 of the 63
  listed counts differed (for example `tests/agent/memory/test_memory_retriever.py` 98 against 42,
  `tests/agent/memory/test_memory_extract.py` 14 against 0). The section now states the measure as
  summed literal occurrences, reproducible with
  `uv run python tools/verify_plan_symbol_counts.py plans/done/20261201-092430_amem001_memory-impact-cutover-map.md`,
  and every listed count is replaced by the measured value.
- REQ-007 coverage is incomplete: 95 `tests/` files contain a REQ-001 symbol, of which 42 were not
  classified. 30 of them are homonym or path-prose hits only and are now recorded as `not affected`;
  12 carry a real reference and are added to the classification. Six files the section had classified as
  Rewrite are reclassified as `not affected` on meaning: `tests/agent/memory/test_snippet_filter.py` and
  `tests/agent/memory/test_embedding_client.py` (path prose in a docstring), `tests/agent/test_history_selection_policy.py`
  and `tests/agent/test_history_manager.py` (the compression message flag, not the Memory column), and
  `tests/agent/test_startup.py` and `tests/agent/test_startup_prompt_setup.py` ("pinned notes" in the
  prompt-setup docstrings). The section now names all 95: 59 with a real reference and 36 not affected.
- REQ-008 coverage is incomplete: `docs/` measures 37 files, 33 of which the section classified. The
  four unclassified files are RAG-half `rebuild_fts` references only and are recorded as not affected.
- REQ-001 `scripts/` coverage: the memory-package files are named in the symbol rows by basename inside
  `scripts/agent/memory/` or by aggregate count, so a full-path-only check reports them as unnamed. The
  tool now matches by basename and by the aggregate phrase, and the aggregate phrase itself reproduces:
  `pinned` measures 15 files under `scripts/agent/memory/`, matching the row. Running the tool at HEAD
  reports no unnamed file. Six memory-package files carry only the path-prose `/memory` hit in the module
  docstring and are `not affected`: `scripts/agent/memory/embedding_client.py`,
  `scripts/agent/memory/fts_query.py`, `scripts/agent/memory/rrf.py`, `scripts/agent/memory/snippet_filter.py`,
  `scripts/agent/services/config_section_reload.py`, `scripts/agent/shared/__init__.py`. The symbol section
  states the naming convention.
- `/memory` counts mix two things: the slash command and the package path in docstrings. Of the 40
  `scripts/` files, 33 have only path-prose hits; the command route itself is 7 files. `tests/` is
  28 with 16 prose-only, `docs/` is 21 with 9 prose-only. The route files are named in the corrected
  symbol row.
- Five citations were written as a bare file name with no directory — store.py line 240, store_impl.py
  line 188, maintenance.py lines 601-637, pin_ops.py line 57, rag_maintenance_service.py line 50 — and do not
  resolve as citations; each is now written as a full repository-relative path. The store call is at
  `scripts/agent/memory/store.py:239`, not line 240, and the `rebuild_ops` branch cited as line 118 is the
  `rebuild_vec` branch; the `rebuild_fts` branch is `scripts/agent/memory/rebuild_ops.py:116`.
  `scripts/db/store_impl.py` has three `pinned = 0` guards (`scripts/db/store_impl.py:188`, `:198`, `:225`) plus
  the docstring mention at `:216`; the two-row citation undercounted them.
- The fence test's cited ranges are `MEMORY_ROUTE_MARKERS` `:60`, `MEMORY_ROUTE_HANDLERS` `:61-66`,
  `LEGACY_TOKEN_OWNERS` `:67-89`; `:60-76` and `:77-97` as first written do not resolve.

## Problem
Removing legacy modules before every call site, startup and shutdown dependency, and generated
reference is known can leave unresolved imports, broken startup or shutdown, stale configuration,
invalid generated references, or an unrecoverable Session DB. The existing canonical inventory
(`SHARED-003` plus the fence test) enumerates the four coupled layers but does not cover runtime
call sites, CLI owners, generators, tests, or documentation, so an implementer working from it
alone still has unverified paths.

## Reason for Change
Every later issue in this bundle depends on a verified inventory and a safe order. The cost of a
wrong deletion order is a broken intermediate state; the inventory is cheap by comparison. The
cutover owner is amem008 (Decision Note 2026-11-29), which needs a single document that states
what is affected, in which order, and which paths do not exist yet.

## Implementation Intent
Analysis only. Produce one inventory and cutover document from verified repository paths and
symbols, classify each reference, and state the replacement-first order. The Session DB policy
stays archive-and-recreate from the canonical schema; no in-place migration is introduced. The
deliverable is this Plan itself (see Unknowns `UNK-01`), following the precedent of an
inventory-only Plan whose output is recorded in the Plan document rather than in a repository file.

## Requirements
- `REQ-001`: A per-symbol inventory of the legacy symbols and settings, searched by real name, with
  the file counts measured at the evidence revision and the zero-match result for `pin_memory` /
  `unpin_memory` recorded.
- `REQ-002`: Every reference classified into one of the six categories (delete, replace with
  Repository Context, replace with Episodic Memory, move to diagnostics, retain as shared SQLite
  infrastructure, preserve as historical documentation), with homonyms separated by meaning.
- `REQ-003`: Memory service construction, dependency injection, startup, shutdown, configuration
  reload, and session-end extraction call sites identified, including the finding that no shutdown
  dependency exists.
- `REQ-004`: Session DB schema creation, fingerprinting, archive-and-recreate, backup, restore, and
  consistency-check paths identified.
- `REQ-005`: The CLI registry, help, completion, `/stats`, `/context`, `/debug verbose`, and `/reload`
  owners identified.
- `REQ-006`: The manifest and generator that produce the Memory API reference identified.
- `REQ-007`: Every test file that references the legacy surface classified as remove, rewrite, or
  retain, with the classification basis stated.
- `REQ-008`: Every document that references the legacy surface classified as update-at-cutover or
  preserve as historical documentation.
- `REQ-009`: The replacement-first cutover sequence, with the Decision Detail 27 gate and the fence
  test as its precondition.
- `REQ-010`: The required paths that do not exist yet listed.

## Implementation Target Files
**Freeze status**: Frozen — this table intentionally has zero rows. Step 8's Implementation Target
Files Validation passes on this Plan: `tools/check_workitem_structure.py` reports no findings,
`uv run python tools/audit_plan_target_paths.py plans/20261201-092430_amem001_memory-impact-cutover-map.md`
reports 0 findings, and `uv run python tools/check_plan_target_overlaps.py --plan` reports no findings;
the zero-row criterion is satisfied by the explanation below, which is the Freeze content for this
section.

This table intentionally has zero rows: the source issue is analysis-only ("This issue changes no
production behavior", "Do not delete or rename production files in this issue", "No `docs/*.md`
change is required by this issue"). The inventory and cutover map are this Plan's own deliverable,
recorded in this document (see Design), not committed to a separate repository file. Precedent:
`plans/done/20260919-104214_plan.md` records the same shape for an inventory-only issue. No removal
row is claimed here: the removal rows belong to amem008 (Decision Note 2026-11-29).

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| — | — | N/A: no repository file requires modification — see Freeze status note above | — | — | — | N/A |

## Reference Files
Files read to build the map, none of them modified by this Plan.

| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | `SHARED-003` (`:174-198`) is the canonical per-file inventory of the four coupled layers and the three age-deletion sites; this Plan reconciles with it instead of duplicating it | REQ-001, REQ-002 |
| `tests/tools/test_legacy_memory_surface_inventory.py` | The fence test enumerations (`SCAN_ROOTS` `:29`, `LEGACY_TOKENS` `:33-38`, `SESSION_MEMORY_DDL_ITEMS` `:40-46`, `LEGACY_MEMORY_MODULES` `:48-54`, `RETIRED_CONFIG_KEYS` `:55-59`, `MEMORY_ROUTE_MARKERS` `tests/tools/test_legacy_memory_surface_inventory.py:60`, `MEMORY_ROUTE_HANDLERS` `tests/tools/test_legacy_memory_surface_inventory.py:61-66`, `LEGACY_TOKEN_OWNERS` `tests/tools/test_legacy_memory_surface_inventory.py:67-89`) define the recorded owner set; its scan roots exclude `tests/` and `docs/`. The ranges as first written (`:60-76`, `:77-97`) do not resolve at `d8f066c` and are corrected here | REQ-002, REQ-007, REQ-009 |
| `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md` | Decision Detail 23 (retention), 24 (Repository Context and Episodic Memory as the only memory model), 27 (the gate), INV-20 to INV-22 | REQ-002, REQ-009 |
| `scripts/db/schema_sql.py` | Session memory DDL: `memories` (`:100-118`), `memories_fts` (`:119-124`), `memory_links` (`:125-129`), `memories_vec` (`:142-146`), `semantic` CHECK alternative (`:102`), `pinned` column (`:115`) | REQ-004 |
| `scripts/db/create_schema.py` | Validate-first gate and fingerprint check (`:29`, `:54`, `:70`) | REQ-004 |
| `scripts/db/session_consistency.py` | Session schema fingerprint check (`:12`, `:79`) | REQ-004 |
| `scripts/db/recovery_drill.py` | Archive-and-recreate path and the fingerprint refusal (`:35`, `:81`, `:239`, `:261`) | REQ-004 |
| `scripts/db/store_impl.py` | `delete_memories_before` (`:177-213`), `pinned = 0` guards (`:188`, `:198`), deletions across the four memory tables (`:197-210`) | REQ-002, REQ-004 |
| `scripts/db/store_protocols.py` | `MemoryDeleteResult` and `MemoryDeleteStore` (`:144-154`, `:157-170`) | REQ-004 |
| `scripts/db/maintenance.py` | `prune_old_memories` (`:601-637`) | REQ-002, REQ-004 |
| `scripts/agent/factory.py` | Dependency injection: `_build_memory_services` (`:181-236`), `MemoryStore` build (`:211`), `_build_jsonl_store` (`:212`, `:275`), `EmbeddingClient` (`:190`), `DedupPolicy` (`:194`) | REQ-003 |
| `scripts/agent/session_persister.py` | Session-end extraction call site: `on_session_stop` (`:407-420`), `record_memory_finalized` (`:415`) | REQ-003 |
| `scripts/agent/memory/services.py` | `on_session_stop` (`:87`) — the only lifecycle method; no `close` or `shutdown` exists on the memory services | REQ-003 |
| `scripts/agent/startup_prompt_setup.py` | Startup memory path: `_classify_memory_failure` (`:37`), `_append_memory_block` (`:52`), `build_memory_block` import (`:12`) | REQ-003 |
| `scripts/agent/startup_validation.py` | Mirrors the startup memory failure classification (`:44`) | REQ-003 |
| `scripts/agent/services/config_reload.py` | `memory` is one of the reloadable section paths (`:105`) | REQ-003 |
| `scripts/agent/conversation_state_manager.py` | Uses `build_memory_block` (`:19`) for prompt injection | REQ-002, REQ-003 |
| `scripts/agent/context.py` | Memory-disabled state (`:115`, `:116`), diagnostics counters (`:288-290`) | REQ-002, REQ-005 |
| `scripts/agent/repl.py` | Memory-disabled session warning (`:180-187`) | REQ-002 |
| `scripts/agent/commands/registry.py` | Command dispatch wiring for `/memory` (`:17`, `:36`, `:61`) and `_cmd_help` (`:98`) | REQ-005 |
| `scripts/agent/commands/command_defs_list.py` | The `/memory` `CommandDef` block with its subcommands (`:163-206`), plus the `/help` (`:33`), `/stats` (`:47`), `/context` (`:54`), `/reload` (`:75`), `/debug` (`:225`) definitions | REQ-005 |
| `scripts/agent/cli_view.py` | Tab completion is built from the slash-command list passed at construction (`:73`, `:86`, `:104`) | REQ-005 |
| `scripts/agent/commands/cmd_context.py` | `/context` handler (`:51`) and the `Memory layer` status line (`:93`) | REQ-005 |
| `scripts/agent/commands/cmd_config_stats.py` | `/stats` handler (`scripts/agent/commands/cmd_config_stats.py:106`); reads the Memory services and prints the memory counters (`scripts/agent/commands/cmd_config_stats.py:31-32`, `:43-44`, `:92-96`, `:130-136`) — not a negative result | REQ-005 |
| `scripts/agent/commands/cmd_debug.py` | `/debug verbose` handler (`:35`); no Memory reference found in the file | REQ-005 |
| `scripts/agent/commands/cmd_config.py` | `/reload` handler (`:77`) | REQ-005 |
| `scripts/agent/commands/cmd_config_display.py` | `LEGACY_TOKEN_OWNERS` member (`:68`); prints `memory_jsonl_dir` (`:142-171`) | REQ-002, REQ-005 |
| `scripts/agent/commands/memory_status.py` | Embedding, circuit, and retrieval-mode diagnostics — the half that moves to diagnostics | REQ-002, REQ-005 |
| `scripts/agent/memory/count_ops.py` | `count_pinned`, `count_by_type`, `count_by_source_type`, `count_vec`, `count_prunable` — diagnostic surface | REQ-002 |
| `scripts/agent/memory/pin_ops.py` | `pin()` (`:57`); the real name inventory basis for REQ-001 | REQ-001, REQ-002 |
| `scripts/agent/memory/write_ops.py` | `write_episodic`, `pinned`, `memory_links` writes | REQ-001, REQ-002 |
| `scripts/agent/memory/jsonl_store.py` | Append-only JSONL store, retired surface | REQ-002 |
| `scripts/agent/memory/import_ops.py` | `import_from_jsonl`, retired surface | REQ-002 |
| `scripts/agent/memory/config_path.py` | `resolve_memory_jsonl_dir`, retired surface | REQ-002 |
| `scripts/agent/memory/rebuild_ops.py` | `rebuild_vec` (`scripts/agent/memory/rebuild_ops.py:56`), `rebuild_fts` branch (`scripts/agent/memory/rebuild_ops.py:116`), `rebuild_vec` branch (`scripts/agent/memory/rebuild_ops.py:118`); `scripts/agent/memory/store.py:239` calls it | REQ-002, REQ-004 |
| `scripts/agent/services/rag_maintenance_service.py` | The RAG `rebuild_fts` (`:50`) that is a feature outside Memory and must be preserved | REQ-002 |
| `scripts/shared/types.py` | Message-level `pinned` flag (`:27`) used by history compression, not the legacy memory column | REQ-002 |
| `scripts/agent/history_selection_policy.py` | `pinned` message handling (`:48`, `:52`, `:159`, `:167`) — history feature, not Memory | REQ-002 |
| `scripts/db/rag_consistency.py` | `rebuild_fts` repair actions (`:214`, `:232`) — shared SQLite infrastructure | REQ-002, REQ-004 |
| `config/agent.toml` | `memory_jsonl_dir` (`:90`), `memory_retention_days` (`:100`), `memory_max_pinned` (`:101`) | REQ-001, REQ-002 |
| `scripts/agent/config_dataclasses.py` | Retired-key imports (`:84`, `:90`), `MemoryConfig` fields (`:215`, `:230`, `:232`) | REQ-002 |
| `scripts/agent/services/config_field_registry.py` | `memory_max_pinned` and `memory_retention_days` registry entries (`:43`, `:44`, `:250`) | REQ-002 |
| `scripts/agent/services/config_validators.py` | `validate_memory_retention_days` (`:274`), `validate_memory_max_pinned` (`:283`) | REQ-002 |
| `registry/manifests/memory_api.yaml` | The manifest the Memory API reference is generated from | REQ-006 |
| `tools/generate_reference_table.py` | The generator and its domain mapping (`:355`, `:479`, `:529`, `:541`, `:562`, `:1056`) | REQ-006 |
| `docs/23_agent/agent_11_04_memory-module-reference-generated.md` | The guarded generated block (`:36-37`, `:109`) that must be regenerated at the cutover | REQ-006, REQ-008 |
| `tests/agent/commands/test_cmd_registry_note_removal.py` | Pins the `/memory` registration (`:158`) and would break at the cutover | REQ-007 |
| `plans/done/20261128-223708_adrr010_agent-memory-schema.md` | The scope boundary that keeps removal inventory, gate, and fence test in adrr010 | REQ-002, REQ-009 |
| `issues/20261127-085936_amem008_legacy-memory-removal.md` | The cutover owner that consumes this map | REQ-009 |

## Acceptance Criteria
- `REQ-001`: The Design section's symbol table states, for each of the ten symbols the source issue
  names plus `pin` / `unpin`, `pinned`, `write_semantic`, `write_episodic`, `/memory`, and
  `memory_links`, the number of `scripts/`, `tests/`, and `docs/` files that reference it at the
  evidence revision, and records the zero-match result for `pin_memory` / `unpin_memory`. Reproduce
  with `rg -l -F "<symbol>" scripts/ tests/ docs/ | wc -l`.
- `REQ-002`: Every row of that table carries one of the six classifications, and the three meanings
  of `pinned` and the split `rebuild_fts` are stated separately.
- `REQ-003`: The call-site table names each construction, startup, reload, and session-end site by
  path and line, and states explicitly that no shutdown call site was found.
- `REQ-004`: The Session DB lifecycle table names the schema, fingerprint, archive-and-recreate,
  backup/restore, and consistency files, and confirms archive-and-recreate is the policy.
- `REQ-005`: The CLI table names the registry, help, completion, `/stats`, `/context`,
  `/debug verbose`, and `/reload` owners, states that `/debug verbose` carries no Memory reference, and
  states that `/stats` does read the Memory services and print the memory counters.
- `REQ-006`: The manifest (`registry/manifests/memory_api.yaml`) and the generator
  (`tools/generate_reference_table.py`) are named, with the generated document identified.
- `REQ-007`: Every test file with a legacy-surface reference is classified, and every test that pins
  a count on the inventory (`tests/agent/commands/test_cmd_registry_note_removal.py:158`) is named.
- `REQ-008`: Every document with a legacy-surface reference is classified as update-at-cutover or
  preserve as historical documentation.
- `REQ-009`: The sequence places Repository Context and Episodic Memory validation before any
  deletion, and names Decision Detail 27 and the fence test as the gate.
- `REQ-010`: The missing paths are listed, and each is stated as absent from the current tree.
- Every cited path exists in the current tree at the evidence revision, verified by re-running the
  searches in the Validation plan.

## Tests
Not required (`REQ-001`-`REQ-010`) — analysis and documentation only, per the source issue's Testing
Expectations. Verification is the Validation plan: re-run the searches and check every cited path
exists.

## Documentation Impact
`N/A: no docs/*.md change is required by this Plan` (the source issue states this explicitly). The
documents that must be updated at the cutover are named in Design under `REQ-008`; they are owned by
amem009, not by this Plan.

## Assumptions
- The inventory is produced once: `SHARED-003` and the fence test are the canonical per-file record
  of the four coupled layers, and this Plan adds only the dimensions they do not cover, per the
  source issue's "Reconcile at plan time so the inventory is produced once".
- `pinned` in `scripts/shared/types.py`, `scripts/agent/message_schema.py`, and
  `scripts/agent/history_selection_policy.py` is the message-level history-compression flag, not the
  legacy Memory column, and is a feature outside Memory that must be preserved.
- `rebuild_fts` in `scripts/agent/services/rag_maintenance_service.py`, `scripts/db/rag_consistency.py`,
  and `scripts/agent/commands/cmd_session.py` is the RAG feature, not the legacy Memory path, and
  must be preserved.
- The classification of a test as remove, rewrite, or retain is based on which module the test
  targets and which symbols it asserts; it is a planning classification, not a per-line test audit.
- The Session DB policy stays archive-and-recreate; no in-place migration is planned.
- The deliverable location is this Plan (see `UNK-01`).

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (False unless stated) |
|---|---|---|---|---|
| UNK-01 | Where the inventory and cutover document is stored (the source issue marks the location `Needs confirmation`: plan, procedure, or `docs/`) | None — resolved by repository precedent: `plans/done/20260919-104214_plan.md` records an inventory-only deliverable in the Plan document itself with a zero-row target table | Resolved: the Plan is the deliverable. If the owner wants a separate `docs/` or `implementations/` document, it is generated from this Plan by amem008's procedure phase | False |
| UNK-02 | Whether the source bundle's existing task list deletes JSONL and `/memory` before the replacements exist | The claim is about the source bundle's own task list, not repository code; nothing in this repository records that task list | Resolve by the owner's statement; this Plan's cutover sequence states the replacement-first order independently of that claim | False |
| UNK-03 | Whether this inventory is absorbed into adrr010 | None — resolved by the Decision Note (2026-11-29): amem008 owns the cutover; adrr010 keeps its document corrections, removal inventory, gate, and fence test | Resolved: no absorption; this Plan claims no removal row | False |
| UNK-04 | Which files amem002 creates for Repository Context (`scripts/agent/repository_context/` does not exist) and which `docs/` section documents it | No mapping exists yet: `docs/00_index.md` and `routing.md` contain no Repository Context entry (checked in Step 3) | amem002's plan defines the package and its document mapping; this Plan lists the paths as required-but-absent | False |
| UNK-05 | Whether the `/memory status` diagnostic moves to `amem007`'s diagnostics or stays as a command route | amem007's issue names diagnostics as its scope but does not name a diagnostics owner for embedding/circuit state | amem007's plan decides; this Plan records the move-to-diagnostics classification for `memory_status.py` | False |
| UNK-06 | Open dependency state: amem002 and amem003 are still open issues | None — both are present in `issues/` (`rg -l -F` at Step 6 confirms); adrr010 is closed (`plans/done/`) | This Plan does not need them finished first; it blocks them. Recorded here for the dependency-order tool | False |

## Affected areas
`N/A: `Implementation Target Files` has zero rows (see the Freeze status note) — no change-impact
analysis applies to this Plan. The churn figures for the analyzed areas are recorded in Design;
`Blast Radius` and `Bus Factor` for the files amem008 will delete are judged there, not here.

## Design

### Boundary with the existing canonical inventory
`SHARED-003` (`docs/00_governance/governance_03_issue-and-uncertainty-management.md:174-198`) is the
canonical per-file inventory of the four coupled layers (session schema and storage services, Agent
memory modules, configuration keys and builders, the `/memory` command path), and
`tests/tools/test_legacy_memory_surface_inventory.py` pins that set as a CI fence. The fence's
`SCAN_ROOTS` (`:29`) are `scripts`, `config`, `deploy`, `tools` — it does not scan `tests/` or
`docs/`, so test and documentation drift is invisible to it. This Plan's scope is exactly what the
fence and `SHARED-003` do not cover: runtime call sites, CLI owners, manifests and generators, test
classification, documentation classification, and the cutover order. No removal row is claimed here.

### Symbol inventory (`REQ-001`, `REQ-002`)
Counts are the number of files containing the literal, measured with `rg -l -F <symbol> <root>` at
`83832ebdd2f8061727afe89ebb451b7c77dfbca3`, reproducible with
`uv run python tools/verify_plan_symbol_counts.py plans/done/20261201-092430_amem001_memory-impact-cutover-map.md`.
The Classification column names memory-package files by basename inside `scripts/agent/memory/` or by
aggregate count; the tool matches a measured file by full path, by basename, or by an aggregate count
phrase in the row that names the symbol, and it verifies the aggregate phrase itself. Meaning-split rows
(`rebuild_fts` halves, the four `pinned` meanings) are reported as skipped because the measure is per
symbol, not per meaning. Running the tool at HEAD reproduces every count in this table, verifies the
`15 files under scripts/agent/memory/` phrase for `pinned`, and reports no unnamed file.

| Symbol | scripts/ | tests/ | docs/ | Classification |
|---|---|---|---|---|
| `MemoryType` | 10 | 6 | 1 | delete — the `semantic` alternative is retired; `enums.py`, `types.py`, `extract.py`, `ingestion.py`, `injection.py`, `mapper.py`, `scoring.py`, `exceptions.py`, `__init__.py`, `jsonl_store.py` |
| `SourceType` | 5 | 8 | 1 | replace with Episodic Memory — provenance retained in `types.py`, `extract.py`, `ingestion.py`, `mapper.py`, `__init__.py` |
| `JsonlMemoryStore` | 6 | 9 | 3 | delete — `jsonl_store.py` plus its consumers `import_ops.py`, `ingestion.py`, `memory_data_ops.py`, `factory.py`, `__init__.py` |
| `import_from_jsonl` | 3 | 6 | 1 | delete |
| `memory_jsonl_dir` | 8 | 14 | 3 | delete — the 8 `scripts/` files are `scripts/agent/memory/config_path.py`, `scripts/agent/memory/jsonl_store.py`, `scripts/agent/factory.py`, `scripts/agent/config_dataclasses.py`, `scripts/agent/config_section_builders.py`, `scripts/agent/commands/cmd_config_display.py`, `scripts/agent/commands/memory_data_ops.py`, `scripts/agent/commands/memory_rebuild_ops.py`. `config/agent.toml:90` is outside the `scripts/` count. `config_validators.py` and `config_field_registry.py` hold `memory_max_pinned`, not this key; `deploy/init_db.sh:48` is a `memory_links` owner, not a `memory_jsonl_dir` owner |
| `rebuild_fts` — Memory half | 2 | 3 | 1 | delete — `scripts/agent/memory/rebuild_ops.py` and `scripts/agent/memory/store.py:239`. `scripts/agent/commands/memory_rebuild_ops.py` is a consumer through `rebuild_ops`, not a literal member of this count |
| `rebuild_fts` — RAG half | 3 | 8 | 7 | retain as shared SQLite infrastructure — `scripts/agent/services/rag_maintenance_service.py:50`, `scripts/db/rag_consistency.py:214,232`, `scripts/agent/commands/cmd_session.py:178,184,441`; a feature outside Memory, preserved |
| `rebuild_vec` | 2 | 1 | 3 | delete the legacy index rebuild; the `sqlite-vec` load itself stays as Episodic Vector support (Decision Details 9 and 24) |
| `memory_max_pinned` | 7 | 10 | 4 | delete — retired key (`config/agent.toml:101`) |
| `memory_retention_days` | 5 | 8 | 4 | replace with state-aware retention — amem005 |
| `prune_old_memories` | 3 | 3 | 4 | replace with state-aware retention — amem005; the three age-purge sites are `scripts/db/store_impl.py:177-213`, `scripts/db/store_protocols.py:144-154,157-170`, `scripts/db/maintenance.py:601-637` |
| `pin_memory` / `unpin_memory` | 0 | 0 | 0 | not affected: no match anywhere in the repository — the real names are `pin()` at `scripts/agent/memory/pin_ops.py:57` and `unpin` |
| `unpin` | 9 | 10 | 3 | delete |
| `pinned` — all meanings | 32 | 61 | 16 | the four meaning rows below account for the 32 `scripts/` files; the `tests/` and `docs/` counts are totals. In `tests/` the meanings resolve file by file in the Test classification section: 59 files carry a real reference and 36 are homonym or path-prose only |
| `pinned` — Memory column and the memory-entry flag | 21 | — | — | delete with the four layers — 15 files under `scripts/agent/memory/`, the 4 command files `scripts/agent/commands/cmd_memory.py`, `scripts/agent/commands/command_defs_list.py`, `scripts/agent/commands/memory_data_ops.py`, `scripts/agent/commands/memory_status.py`, and the 2 DB files `scripts/db/schema_sql.py:115`, `scripts/db/store_impl.py:188,198,225` |
| `pinned` — inside the retired key name `memory_max_pinned` | 4 | — | — | delete as a retired key — `scripts/agent/config_dataclasses.py:232`, `scripts/agent/config_section_builders.py:216`, `scripts/agent/services/config_field_registry.py:43,250`, `scripts/agent/services/config_validators.py:283` |
| `pinned` — message flag for history compression | 3 | — | — | retain as a feature outside Memory — `scripts/shared/types.py:27`, `scripts/agent/message_schema.py:31-34`, `scripts/agent/history_selection_policy.py:48,52,159,167` |
| `pinned` — homonyms | 4 | — | — | not affected: connection/address pinning (`scripts/mcp_servers/bounded_fetch.py`, `scripts/mcp_servers/web_search/search_provider.py`, `scripts/rag/ingestion/crawler_utils.py`) and compare-and-swap wording (`scripts/agent/workflow/state_store.py:271`) |
| `write_semantic` | 1 | 1 | 0 | delete — `scripts/agent/memory/ingestion.py`, `tests/agent/memory/test_memory_layer.py` |
| `write_episodic` | 1 | 1 | 0 | replace with Episodic Memory — same two files |
| `/memory` | 40 | 28 | 21 | delete the route; the status half moves to diagnostics (amem007). The count is a literal match and mixes the slash command with the package path in docstrings: 33 of the 40 `scripts/` files are path-prose only, so the route itself is 7 files — `scripts/agent/commands/cmd_memory.py`, `command_defs_list.py`, `enums.py`, `memory_data_ops.py`, `memory_rebuild_ops.py`, `registry.py`, plus the comment at `scripts/db/schema_sql.py:83` that names the command; `tests/` is 28 with 16 prose-only, `docs/` is 21 with 9 prose-only |
| `memory_links` | 5 | 11 | 5 | decision pending amem003 (`SHARED-003` recommended action) |

### Runtime call sites (`REQ-003`)

| Kind | Site | Classification |
|---|---|---|
| Construction / DI | `scripts/agent/factory.py:181-236` `_build_memory_services`, gated on `use_memory_layer`; `MemoryStore` at `:211`; `_build_jsonl_store` at `:212` and `:275`; `EmbeddingClient` at `:190`; `DedupPolicy` at `:194` | rewrite — the JSONL half is deleted, the store half is re-signed for Episodic Memory |
| Session-end extraction | `scripts/agent/session_persister.py:407-420` calls `services.memory.on_session_stop`; `record_memory_finalized` at `:415`; `HistoryMessage` import at `:43` | retain for Episodic Memory |
| Startup | `scripts/agent/startup_prompt_setup.py:37` `_classify_memory_failure`, `:52` `_append_memory_block`, `:12` `build_memory_block`; mirrored in `scripts/agent/startup_validation.py:44`; `scripts/agent/repl.py:180-187` memory-disabled warning | rewrite — replace with Repository Context (amem002) |
| Configuration reload | `scripts/agent/services/config_reload.py:105` — `memory` is a reloadable section path | rewrite — the retired keys leave the section; the reload path itself is retained |
| Shutdown | Not affected: no Memory or JSONL reference found in `scripts/agent/resource_shutdown_coordinator.py`, `scripts/agent/lifecycle.py`, `scripts/agent/signal_handler.py`, `scripts/agent/lifecycle_router.py`, or `scripts/agent/http_lifecycle_shutdown_coordinator.py` (paths confirmed to exist before the search); `scripts/agent/memory/services.py` has no `close` or `shutdown`, only `on_session_stop` at `:87` | not affected |
| Not affected, contrary to the issue's Target Files or Areas | `scripts/agent/orchestrator.py`, `scripts/agent/llm_turn_executor.py`, `scripts/agent/llm_turn_runner.py` — no Memory reference found in any of the three | not affected |

### Session DB lifecycle paths (`REQ-004`)

| Path | Role |
|---|---|
| `scripts/db/schema_sql.py` (`:100-146`) | Declares the four legacy memory tables, the `semantic` CHECK alternative (`:102`), and the `pinned` column (`:115`) |
| `scripts/db/create_schema.py` (`:29`, `:54`, `:70`) | Validate-first gate; fingerprints an existing database before creating it |
| `scripts/shared/schema_fingerprint.py` via `scripts/db/session_consistency.py` (`:12`, `:79`) | Session schema fingerprint check |
| `scripts/db/recovery_drill.py` (`:35`, `:81`, `:239`, `:261`) | Archive-and-recreate path; the fingerprint refusal directs the operator to archive and recreate |
| `scripts/db/recovery.py`, `scripts/db/recovery_restore.py`, `scripts/db/recovery_verification.py` | Backup, restore, and restore verification |
| `scripts/db/rotation.py`, `scripts/db/artifact_retention.py` | File rotation and artifact retention for the Session DB |
| `scripts/db/rag_consistency.py` (`:214`, `:232`), `scripts/db/rag_consistency_queries.py` (`:17`, `:257`, `:261`) | RAG consistency checks with `rebuild_fts` repair actions — shared infrastructure, retained |
| `scripts/db/store_impl.py`, `scripts/db/store_protocols.py`, `scripts/db/maintenance.py`, `scripts/db/__init__.py` | Maintain the legacy shape and the three age-purge sites that Decision Detail 23 forbids |

No in-place migration is introduced: the Session DB stays archive-and-recreate from the canonical
schema, which is the policy `recovery_drill.py` already implements.

### CLI owners (`REQ-005`)

| Route | Owner | Memory content |
|---|---|---|
| registry | `scripts/agent/commands/registry.py` (`:17`, `:36`, `:61`) | dispatches `/memory` to `cmd_memory.py` |
| help | `scripts/agent/commands/registry.py:98` `_cmd_help`, reading `scripts/agent/commands/command_defs_list.py` | the `/memory` `CommandDef` block (`:163-206`) and its help string |
| completion | `scripts/agent/cli_view.py` (`:73`, `:86`, `:104`), fed the slash-command list at construction | completion is derived from `command_defs_list.py`, so removing the `/memory` `CommandDef` removes completion automatically — no separate completion owner |
| `/stats` | `scripts/agent/commands/cmd_config_stats.py:106` `_cmd_stats` | not a negative result as first written: reads the Memory services — the embedding circuit breaker (`scripts/agent/commands/cmd_config_stats.py:31-32`) and the FTS fallback count (`scripts/agent/commands/cmd_config_stats.py:43-44`) — and prints the memory counters (`scripts/agent/commands/cmd_config_stats.py:92-96`, `:130-136`). Move to diagnostics with `amem007` |
| `/context` | `scripts/agent/commands/cmd_context.py:51` | prints the `Memory layer` status line (`:93`) via `scripts/agent/services/context_view.py:130` `_format_memory_status` |
| `/debug verbose` | `scripts/agent/commands/cmd_debug.py:35` | `N/A: no Memory reference found in the file` |
| `/reload` | `scripts/agent/commands/cmd_config.py:77` | reloads the `memory` section through `scripts/agent/services/config_reload.py:105` |
| `/config` display | `scripts/agent/commands/cmd_config_display.py:142-171` | prints `memory_jsonl_dir` |

### Manifests and generators (`REQ-006`)
- `registry/manifests/memory_api.yaml` is the symbol manifest for the Agent memory package; every
  entry names a file under `scripts/agent/memory/` (for example `config_path.py` →
  `resolve_memory_jsonl_dir`, `count_ops.py` → `count_pinned`).
- `tools/generate_reference_table.py` owns the mapping (`:355`, `:479`, `:529`, `:541`, `:562`,
  `:1056`) from the `memory_api` manifest to the guarded generated block in
  `docs/23_agent/agent_11_04_memory-module-reference-generated.md` (`:36-37`, `:109`).
- At the cutover the manifest entries for deleted modules must be regenerated with
  `uv run python tools/generate_reference_table.py --manifests`, and `tools/_contract_manifests.py`
  reads the manifest shape (`:106`). The generated block is a generated-reference domain, so
  `tools/generate_reference_table.py --check` fails if the code and the block drift.

### Test classification (`REQ-007`)
Counts are the summed literal occurrences of the REQ-001 symbol set in the file, measured with
`rg -o -F <symbol> <file> | wc -l` summed over the 18 symbols at the Plan's Evidence revision
`83832ebdd2f8061727afe89ebb451b7c77dfbca3`; HEAD `d8f066c09a33cbc334cb83c0f587b1f2939d6bbb` reproduces
the same values because `uv run python tools/check_evidence_freshness.py check` reports every cited file
unchanged. Reproduce with
`uv run python tools/verify_plan_symbol_counts.py plans/done/20261201-092430_amem001_memory-impact-cutover-map.md`.
A count of 0 means the file carries no REQ-001 literal and is classified by the module it targets.
The classification is by the module the test targets. The counts as first written did not reproduce
and are replaced by the measured values.

Remove — the test targets a legacy-only module:
- `tests/agent/memory/test_jsonl_store.py` (35), `tests/agent/memory/test_import_ops.py` (33),
  `tests/agent/memory/test_memory_jsonl.py` (31), `tests/agent/memory/test_config_path.py` (15)
- `tests/agent/commands/test_memory_data_ops.py` (39), `tests/agent/commands/test_memory_consistency.py` (45),
  `tests/agent/commands/test_cmd_memory.py` (23), `tests/agent/commands/test_agent_cmd_memory.py` (41),
  `tests/agent/commands/test_memory_status.py` (18), `tests/agent/commands/test_memory_rebuild_guard.py` (11)

Rewrite — the test mixes a retained module with legacy assertions:
- `tests/agent/memory/test_memory_retriever.py` (42), `tests/agent/memory/test_memory_store.py` (50),
  `tests/agent/memory/test_memory_layer.py` (27), `tests/agent/memory/test_memory_types.py` (22),
  `tests/agent/memory/test_regression_memory_branch.py` (3), `tests/agent/memory/test_memory_extract.py` (0),
  `tests/agent/memory/test_mapper.py` (10), `tests/agent/memory/test_memory_vec_session.py` (12),
  `tests/agent/memory/test_memory_injection_security.py` (7), `tests/agent/memory/test_memory_docs_examples.py` (2)
- `tests/agent/test_agent_factory.py` (8), `tests/agent/test_config_builders.py` (21),
  `tests/agent/test_config_dataclasses.py` (18), `tests/agent/test_removed_config_keys_rejected.py` (0),
  `tests/agent/test_regression_jsonl_config.py` (26), `tests/agent/test_session_memory_boundary.py` (3)
- `tests/agent/commands/test_cmd_registry_note_removal.py` (10) — pins `len(memory_cmds) == 1` at `tests/agent/commands/test_cmd_registry_note_removal.py:158`
  and is the assertion that fails first when the route is removed. Of the 10, 7 are the `/memory` route and
  3 are the `/note unpin` homonym (`:102`, `:103`, `:106`)
- `tests/agent/commands/test_command_def_sync.py` (3), `tests/agent/commands/test_command_defs.py` (1),
  `tests/agent/commands/test_command_arg_parsing.py` (2), `tests/agent/commands/test_agent_cmd_config.py` (8),
  `tests/agent/commands/test_agent_cmd_context.py` (0), `tests/agent/commands/test_cmd_config_char.py` (0)
- `tests/agent/services/test_config_reload.py` (3), `tests/agent/services/test_config_reload_parity.py` (12),
  `tests/agent/services/test_config_reload_transaction.py` (0), `tests/agent/_config_test_defaults.py` (3)
- `tests/db/test_db_store_impl.py` (19), `tests/db/test_db_maintenance.py` (13),
  `tests/db/test_create_schema.py` (3), `tests/db/test_session_consistency.py` (3),
  `tests/db/test_schema_validation_per_database.py` (0), `tests/db/test_recovery_drill.py` (1),
  `tests/db/test_db_recovery.py` (0)
- `tests/integration/test_session_sqlite.py` (8), `tests/integration/test_session_recovery.py` (3),
  `tests/integration/test_standard_config_integration.py` (7), `tests/integration/test_agent_integration.py` (6),
  `tests/integration/test_rag_llm_integration.py` (6)
- `tests/tools/test_legacy_memory_surface_inventory.py` (47) — its own docstring states it is deleted
  in the same commit that removes the four layers it enumerates
- `tests/deploy/test_init_db_schema_gate.py` (1, `memory_links` at `tests/deploy/test_init_db_schema_gate.py:166`) —
  rewrite if the schema gate enumerates the table; the table itself is pending amem003
- `tests/test_production_isolation.py` (1, `memory_jsonl_dir` at `tests/test_production_isolation.py:52`) —
  rewrite, the key it asserts is retired
- `tests/shared/test_config_field_types.py` (1, `memory_max_pinned` at `tests/shared/test_config_field_types.py:104`) —
  rewrite, the retired key is used as a `strict_int` case
- `tests/tools/test_check_command_contracts.py` (1, `/memory` at `tests/tools/test_check_command_contracts.py:155`) —
  rewrite, it asserts the route is not contract-exempt

Retain — shared SQLite infrastructure and features outside Memory:
- `tests/agent/services/test_rag_maintenance_persistence.py` (4), `tests/db/test_rag_consistency.py` (1),
  `tests/db/test_sqlite_helper.py` (0), `tests/shared/test_schema_fingerprint.py` (0),
  `tests/rag/test_fts_sync.py` (9), `tests/rag/test_fts_fallback.py` (0)
- `tests/agent/commands/test_agent_cmd_session.py` (7), `tests/agent/services/test_rag_index_integrity.py` (5),
  `tests/agent/test_startup_severity_classification.py` (2), `tests/test_chunks_fts_invariant_lint.py` (1),
  `tests/tools/test_check_chunks_fts_invariant.py` (3) — all `rebuild_fts` hits are the RAG half, not Memory
- `tests/agent/commands/test_removed_commands.py` (1) — asserts `/db rebuild-fts` is not registered; removing the
  Memory half does not change the assertion
- `tests/tools/test_check_docs_consistency_checks.py` (1) and `tests/tools/test_generate_reference_table.py` (5) —
  `not affected` as tests: the hits are synthetic fixtures, not the live route or the live manifest
- `tests/docs/test_command_docs_sync.py` (3) — retained as a documentation-sync guard; it re-runs after
  the docs and command defs are updated at the cutover

Coverage — `tests/` measures 95 files with a REQ-001 symbol, and the classification now names all 95:
59 carry a real reference to the legacy surface (the Remove, Rewrite, and Retain blocks above) and 36 carry
only homonym, path-prose, or synthetic-fixture hits and are `not affected`. A further 10 files measure 0
under this measure and are classified by the module they target, as stated in the blocks above.

Not affected — homonym, path-prose, or fixture-only hits:
- Path prose in the module docstring: `tests/agent/memory/test_snippet_filter.py` (1) and
  `tests/agent/memory/test_embedding_client.py` (1)
  `tests/agent/test_history_selection_policy.py` (11) and `tests/agent/test_history_manager.py` (2) — the
  compression message flag, matching `scripts/agent/history_selection_policy.py` and `scripts/shared/types.py:27`;
  `tests/agent/test_startup_prompt_setup.py` (2) and `tests/agent/test_startup.py` (4) — "pinned notes" in the
  prompt-setup docstrings, not the Memory column
- `pinned` as "the value is pinned in the test", `unpin` as an unrelated verb, or `/memory` inside a
  `tests/agent/memory/...` path in a docstring: `tests/agent/commands/test_cmd_mcp.py`, `tests/agent/test_http_lifecycle.py`,
  `tests/agent/test_http_lifecycle_health_check.py`, `tests/agent/test_llm_turn_executor.py`,
  `tests/agent/test_orchestrator.py`, `tests/agent/test_secrets_masker.py`, `tests/agent/test_startup_mcp_starter.py`,
  `tests/agent/test_tool_runner.py`, `tests/deploy/test_init_db_eventbus_schema.py`,
  `tests/eventbus/test_eventbus_schema_version.py`, `tests/integration/test_orchestrator_integration.py`,
  `tests/mcp_servers/cicd/test_cicd_audit.py`, `tests/mcp_servers/cicd/test_cicd_health_posture.py`,
  `tests/mcp_servers/cicd/test_cicd_mcp_service.py`, `tests/mcp_servers/cicd/test_cicd_models.py`,
  `tests/mcp_servers/cicd/test_cicd_server_endpoints.py`,
  `tests/mcp_servers/cicd/test_service_github_actions_composite.py`,
  `tests/mcp_servers/cicd/test_service_github_actions_error_edges.py`,
  `tests/mcp_servers/github/test_github_mapper.py`, `tests/mcp_servers/github/test_github_request_validation.py`,
  `tests/mcp_servers/mdq/test_mdq_model_usage.py`, `tests/mcp_servers/mdq/test_mdq_search_cancellation.py`,
  `tests/mcp_servers/mdq/test_mdq_tool_schema.py`, `tests/mcp_servers/mdq/test_parser.py`,
  `tests/mcp_servers/test_bounded_fetch.py`, `tests/mcp_servers/web_search/test_web_search_security_validation.py`,
  `tests/rag/ingestion/test_chunk_utils.py`, `tests/tools/test_check_compat_shims.py`,
  `tests/tools/test_check_skill_size.py`, `tests/tools/test_run_validation_gates.py`.

### Documentation classification (`REQ-008`)
Preserve as historical documentation (never rewritten):
- `docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md`, `docs/10_adr/adr_02_04_013_eventbus-authentication-authorization.md`,
  `plans/done/20261128-223708_adrr010_agent-memory-schema.md`, this Plan

Update at the cutover (owned by amem009, not by this Plan):
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` — `SHARED-003` is removed when
  the layers are gone
- `docs/23_agent/agent_11_01_memory-overview-and-modes.md`, `docs/23_agent/agent_11_03_memory-module-reference.md`,
  `docs/23_agent/agent_11_04_memory-module-reference-generated.md`, `docs/23_agent/agent_12_reference-api.md`,
  `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
- `docs/23_agent/agent_09_01_data-layer-session-db.md`, `docs/23_agent/agent_04_03_state-and-persistence-platform-databases.md`,
  `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`, `docs/23_agent/agent_04_02_state-and-persistence-history-compression.md`
- `docs/23_agent/agent_07_01_cli-and-commands-cli-reference.md`, `docs/23_agent/agent_07_03_cli-and-commands-command-registry.md`,
  `docs/23_agent/agent_07_10_cli-and-commands-slash-commands-memory-other.md`
- `docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, `docs/23_agent/agent_08_03_configuration-tools-memory.md`,
  `docs/23_agent/agent_02_runtime-architecture.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`,
  `docs/23_agent/agent_10_06_operations-and-observability-rag-diagnostics-and-memory.md`
- `docs/41_db/db_02_architecture_and_schema-schema-reference.md`, `docs/41_db/db_05_api_and_operations-protocol-and-backend.md`,
  `docs/41_db/db_06_api_and_operations-maintenance-and-rotation.md`, `docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`
- `docs/01_overview/overview_01_03-arch-features.md`, `docs/01_overview/overview_02_files.md`,
  `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_03_06_tool-runtime-availability-metadata.md`,
  `docs/22_mcp/mcp_04_03_rag-pipeline-and-cicd.md`, `docs/22_mcp/mcp_06_10_health-reasons-and-error-kinds.md`,
  `docs/21_rag/rag_02_02_ingestion_pipeline-crawler.md`, `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`,
  `docs/91_security/security_01_architecture-and-trust-boundaries.md`

Not affected — the four remaining `docs/` files in the measured set reference only the RAG half of
`rebuild_fts`, never the legacy Memory surface, and are outside the amem009 docs scope:
`docs/10_adr/adr_01_index.md`, `docs/10_adr/adr_02_06_005_rag-source-derived-index-relationships.md`,
`docs/10_adr/adr_02_06_009_rag-fts5-text-separation.md`,
`docs/21_rag/rag_05_07-rag-index-consistency-checks.md`.
The measured `docs/` set is 37 files with the REQ-001 symbol union, 33 of which the two lists above
classify. `plans/done/20261128-223708_adrr010_agent-memory-schema.md` is classified above but is not in the
`docs/` measure because it is a work item, not a document.

### Predictable fallout check
- Module size: `not affected` — no `scripts/` or `tools/` file gains code.
- Skill size: `not affected` — no covered instruction file gains text; `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is not covered by the size gate (`uv run python tools/check_skill_size.py --headroom` reports it as not covered).
- Pinned counts: `tests/agent/commands/test_cmd_registry_note_removal.py:158` pins the `/memory`
  registration; `tests/tools/test_legacy_memory_surface_inventory.py` pins the enumerations. Both are
  handled by the cutover commit (rewrite and delete respectively). No other test pins a count on the
  inventory.
- Tool inventory: `not affected` — no `tools/*.py` is added or removed.
- Generated blocks: `registry/manifests/memory_api.yaml` and the guarded block in
  `docs/23_agent/agent_11_04_memory-module-reference-generated.md` drift at the cutover;
  `uv run python tools/generate_reference_table.py --check` is the gate.

### Consumer scan candidates
`uv run python tools/scan_change_consumers.py --seed` was run once per symbol; the testmon state line
reported `used (.testmondata is 1.1 days old)`. Candidates are recorded here as reference rows or as
not affected, because this Plan has no target rows. The scan's candidate sets match the
Reference Files table for `JsonlMemoryStore` (16 `scripts/` candidates, 3 `docs/`), `memory_jsonl_dir`
(configuration owners and `deploy/init_db.sh`), and `rebuild_fts` (the split stated in Design); the
`pinned` seed's candidates in `scripts/mcp_servers/`, `scripts/rag/`, and `scripts/agent/workflow/` are
recorded as `not affected: homonym, not the Memory column`.

### Cutover sequence (replacement-first, `REQ-009`)
The order this Plan states for amem008. Each phase is validated before the next begins; nothing is
deleted before its replacement passes integration tests.

1. **Repository Context exists and passes integration tests** (amem002): the `scripts/agent/repository_context/`
   package, its configuration, and its tests.
2. **Episodic Memory core and recovery pass** (amem003): the canonical Episodic shape, the
   `memory_links` disposition, and the Session DB archive-and-recreate path with the canonical schema.
3. **State-aware retention implemented** (amem005): replaces the three age-purge sites; the retired
   `memory_retention_days` key leaves configuration.
4. **Budgeting, reload, and diagnostics pass** (amem007): the diagnostics surface that absorbs
   `/memory status`; the reload path no longer carries retired keys.
5. **Gate check**: every decision Decision Detail 27 names is recorded in the ADR Approval Record
   (`docs/10_adr/adr_02_05_008_db-six-sqlite-store-separation.md:143`, Approval Record `:425`), and the
   fence test still holds as the evidence that the surface is intact up to this point.
6. **Single-commit cutover** (amem008): the four layers are removed together — the Session DDL legacy
   shape, the legacy Agent memory modules, the retired configuration keys, and the `/memory` route —
   together with the tests classified `Remove`, the assertions rewritten in the `Rewrite` set, the
   fence test deleted, the manifest and generated reference regenerated, and the documents listed under
   `REQ-008` updated. A partial removal cannot pass CI while the fence test exists.

### Paths that do not exist yet (`REQ-010`)
- `scripts/agent/repository_context/` — absent; created by amem002.
- `tests/agent/repository_context/` — absent; created by amem002.
- `docs/` section for Repository Context — absent; `docs/00_index.md` and `routing.md` have no
  Repository Context mapping (checked in Step 3), so the mapping is decided by amem002's plan.
- No canonical Episodic shape document exists yet; `SHARED-005` records the open shape question.
- `pin_memory.py` / `unpin_memory.py` — absent and must not be created; the real implementation is
  `scripts/agent/memory/pin_ops.py`.

### Historical analysis (`Churn (30d)`, for the files amem008 will touch)
`git log --name-only --pretty=format: --since=30.days` at the evidence revision: `scripts/db` 52
commits, `config` 52, `scripts/agent/commands` 19, `scripts/agent/memory` 7. `scripts/db/schema_sql.py`
is 15 commits (the highest single-file memory-adjacent churn), `scripts/agent/config_dataclasses.py` 13.
Bus Factor was not computed for individual files because this Plan has no target rows; the areas with a
single dominant author in `scripts/agent/memory/` are recorded as `Medium` blast radius at amem008's
plan, where the deletion rows live.

### Operational dependency inspection
- No process holds the Session DB: `fuser` reports no file at `/opt/llm/session.sqlite` (the path does
  not exist on this host), and no listener is present on the agent port (`ss -ltnpH 'sport = :8000'`
  returned nothing; established connections showed only the agent's own network activity). Nothing
  operational is affected by an analysis-only Plan.
- `pip-audit` was not run: no dependency upgrade is planned.
- Tool availability: `radon`, `vulture`, `bandit`, `diff-cover`, `pydeps`, `pip-audit`, `git-fame`,
  `lint-imports`, `fuser`, `ss`, `rg` available; `ast-grep`, `universal-ctags`, `ctags`, `fd` not
  available on this host, so the symbol-index and AST-pattern steps are recorded as not run.

### Validation quality baseline
`N/A: no Python target` — `Implementation Target Files` has zero rows, so the radon, vulture, and
bandit baseline commands were not run, and no diff-cover threshold raise applies to this Plan.

## Implementation steps
1. **Phase 1: Symbol inventory** — performed during Plan drafting, recorded as this Plan's deliverable
   (no `Implementation Target Files` row — output recorded in this Plan).
   - [x] Step 1: Search the repository for the ten named symbols and settings by real name and record
     the measured counts plus the zero-match result for `pin_memory` / `unpin_memory` (`REQ-001`; Design
     section; no target row).
   - [x] Step 2: Classify every reference into the six categories, separating the three meanings of
     `pinned` and the split `rebuild_fts` (`REQ-002`; Design section; no target row).
2. **Phase 2: Call-site and lifecycle inventory** — performed during drafting (no target row).
   - [x] Step 3: Identify construction, DI, startup, shutdown, configuration reload, and session-end
     extraction call sites, and state the negative result for shutdown (`REQ-003`; Design section).
   - [x] Step 4: Identify the Session DB schema, fingerprint, archive-and-recreate, backup, restore, and
     consistency paths, confirming archive-and-recreate is the policy (`REQ-004`; Design section).
   - [x] Step 5: Identify the CLI registry, help, completion, `/stats`, `/context`, `/debug verbose`, and
     `/reload` owners, including the negative result for `/debug verbose`; the `/stats` negative result was
     withdrawn at verification (`REQ-005`; Design section).
   - [x] Step 6: Identify the manifest and generator that produce the Memory API reference (`REQ-006`;
     Design section).
3. **Phase 3: Test and documentation classification** — performed during drafting (no target row).
   - [x] Step 7: Classify every test file as remove, rewrite, or retain, and name the pinned-count test
     (`REQ-007`; Design section).
   - [x] Step 8: Classify every document as update-at-cutover or preserve as historical (`REQ-008`;
     Design section).
4. **Phase 4: Cutover sequence and hand-off** — performed during drafting (no target row).
   - [x] Step 9: Write the replacement-first sequence with the Decision Detail 27 gate and the fence test,
     and the list of required paths that do not exist yet (`REQ-009`, `REQ-010`; Design section).
   - [x] Step 10: Re-verify every cited path exists at the evidence revision (`Acceptance criteria` final
     bullet; Validation plan row 1). No deploy step applies: no `scripts/` or `config/` change is made by
     this Plan.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `N/A: no target row` | Re-run the symbol searches against the current tree | `rg -l -F "<symbol>" scripts/ tests/ docs/ \| wc -l` for each symbol in the Design table | Counts match the Design table at the evidence revision |
| `N/A: no target row` | Check every cited path exists | `rg -n` on each cited line, or `check_plan_citations.py` on this Plan | Every cited path and line resolves |
| `plans/20261201-092430_amem001_memory-impact-cutover-map.md` | Work-item structure | `uv run python tools/check_workitem_structure.py --file plans/20261201-092430_amem001_memory-impact-cutover-map.md` | Pass, no template leftover or plain-path citation |
| `tests/tools/test_legacy_memory_surface_inventory.py` | Fence remains green while this analysis-only Plan exists | `uv run pytest tests/tools/test_legacy_memory_surface_inventory.py` | Pass — the fence still enumerates the intact surface |

## Risks
- **Risk**: The Plan claims no modification target, so an implementer could read the Design table as
  permission to delete a legacy path now. → **Mitigation**: the source issue's Constraint ("Do not
  delete or rename production files in this issue") is restated in Scope and in the Freeze status note;
  the fence test continues to fail CI on a partial removal, and the Decision Detail 27 gate blocks the
  destructive change.
- **Risk**: The inventory drifts between this Plan and `SHARED-003`, producing two inventories. →
  **Mitigation**: this Plan explicitly defers the per-file enumeration to `SHARED-003` and the fence
  test and records only the uncovered dimensions; amem009 owns the documentation sync.
- **Risk**: `pinned` homonyms (history compression, connection pinning) could be removed by mistake.
  → **Mitigation**: the Design table separates the three meanings and marks the history-compression
  flag as a feature outside Memory; the source issue's stop condition ("Stop and report if a legacy
  path is found that is required by a feature outside Memory") is satisfied by that row.
- **Risk**: The RAG `rebuild_fts` half is a feature outside Memory, and a symbol-level removal would
  break RAG maintenance. → **Mitigation**: the split row records it as retained shared SQLite
  infrastructure, and `tests/agent/services/test_rag_maintenance_persistence.py` plus
  `tests/db/test_rag_consistency.py` stay as the guard.
- **Risk**: A test that pins the `/memory` registration (`tests/agent/commands/test_cmd_registry_note_removal.py:158`)
  fails before the fence test is removed, so the cutover commit is not atomic. → **Mitigation**: the
  cutover sequence names the rewrite and the fence-test deletion as part of the same commit.
- **Risk**: The cutover depends on paths that do not exist yet (`scripts/agent/repository_context/`,
  its tests, its documentation mapping), so a procedure generated from this Plan could cite an absent
  path. → **Mitigation**: `REQ-010` records them as required-but-absent, and `audit_plan_target_paths.py`
  treats the absent paths as out of this Plan's target set because this Plan has no target rows.
- **Risk**: The source bundle's task-list ordering claim (deletion before replacement) cannot be
  verified from this repository. → **Mitigation**: recorded as `UNK-02` with a resolution path; the
  cutover order stated here is derived from repository evidence and does not depend on that claim.
- **Risk**: An unverified path could still support a later destructive issue. → **Mitigation**: every
  symbol row is backed by a measured count at the evidence revision, and the negative results
  (shutdown call sites, `/debug verbose`, the three `llm_turn` and `orchestrator` files) are stated
  as negative results rather than as absence claims, per `rules/ai-execution.md` Repository Tool Usage #8.
  The `/stats` negative result is withdrawn: that route reads the Memory services, so it is an affected
  owner, not a negative result.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Search legacy symbols and settings by real name; record measured counts | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-001) |
| 2 | Classify every reference into the six categories | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-002) |
| 3 | Identify construction, DI, startup, shutdown, reload, session-end call sites | Completed | 20261201-092430 | 20261201-092430 | Shutdown negative result recorded (REQ-003) |
| 4 | Identify Session DB schema, fingerprint, archive-and-recreate, backup, restore, consistency paths | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-004) |
| 5 | Identify CLI registry, help, completion, `/stats`, `/context`, `/debug verbose`, `/reload` owners | Completed | 20261201-092430 | 20261201-092430 | Negative result recorded for `/debug verbose` only; the `/stats` negative result was withdrawn at verification — the route reads the Memory services (REQ-005) |
| 6 | Identify the manifest and generator for the Memory API reference | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-006) |
| 7 | Classify every test as remove, rewrite, or retain | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-007) |
| 8 | Classify every document as update-at-cutover or preserve as historical | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-008) |
| 9 | Write the replacement-first cutover sequence and the required-but-absent paths | Completed | 20261201-092430 | 20261201-092430 | Recorded in Design (REQ-009, REQ-010) |
| 10 | Re-verify every cited path exists at the evidence revision | Completed | 20261201-092430 | 20261201-092430 | Validation plan row 2 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: `issues/20261127-085929_amem001_memory-impact-cutover-map.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261201-092430
- **Evidence revision**: 83832ebdd2f8061727afe89ebb451b7c77dfbca3
- **Related target files**: N/A: `Implementation Target Files` has zero rows (see the Freeze status note)

### Requirement Traceability
| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (bullet 1); measured counts at the evidence revision | N/A: no file modification — output recorded in this Plan | Phase 1, Step 1 | AC REQ-001 | Validation plan row 1 | Confirmed by repository evidence |
| REQ-002 | Required Changes (bullet 2); `SHARED-003` and the fence test as the canonical inventory | N/A: no file modification — output recorded in this Plan | Phase 1, Step 2 | AC REQ-002 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-003 | Required Changes (bullet 3); call sites in `scripts/agent/factory.py`, `scripts/agent/session_persister.py`, `scripts/agent/startup_prompt_setup.py`, `scripts/agent/services/config_reload.py` | N/A: no file modification — output recorded in this Plan | Phase 2, Step 3 | AC REQ-003 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-004 | Required Changes (bullet 4); `scripts/db` files named in Design | N/A: no file modification — output recorded in this Plan | Phase 2, Step 4 | AC REQ-004 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-005 | Required Changes (bullet 5); `scripts/agent/commands/` owners named in Design | N/A: no file modification — output recorded in this Plan | Phase 2, Step 5 | AC REQ-005 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-006 | Required Changes (bullet 6); `registry/manifests/memory_api.yaml` and `tools/generate_reference_table.py` | N/A: no file modification — output recorded in this Plan | Phase 2, Step 6 | AC REQ-006 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-007 | Required Changes (bullet 7); test-file legacy-reference counts | N/A: no file modification — output recorded in this Plan | Phase 3, Step 7 | AC REQ-007 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-008 | Acceptance Criteria ("Every affected test and document is classified"); document counts in Background | N/A: no file modification — output recorded in this Plan | Phase 3, Step 8 | AC REQ-008 | Validation plan row 2 | Confirmed by repository evidence |
| REQ-009 | Required Changes (bullet 8); Decision Detail 27 gate | N/A: no file modification — output recorded in this Plan | Phase 4, Step 9 | AC REQ-009 | Validation plan row 4 | Confirmed by repository evidence |
| REQ-010 | Acceptance Criteria ("Missing files and directories required for implementation are listed") | N/A: no file modification — output recorded in this Plan | Phase 4, Step 9 | AC REQ-010 | Validation plan row 2 | Confirmed by repository evidence |
