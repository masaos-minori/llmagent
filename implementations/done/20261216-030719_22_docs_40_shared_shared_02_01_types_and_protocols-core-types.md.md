## Goal

- Keep the shared types page truthful across both merges: change the `rag.models_config.*` reference at `:50` to `rag.models_data.*` in commit 2, and rewrite the re-export prohibition at `:60` so it names `scripts/rag/stage.py` instead of `scripts/rag/types.py` in commit 4, leaving the rule itself intact (REQ-009).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:50` is the `RagConfig` section paragraph ending `... use mcp_servers.rag_pipeline.rag_pipeline_models.RagPipelineConfig (MCP TOML) or rag.models_config.* (ingestion TOML) instead.`; `:60` is `**Import:** from shared.types import RagHit, RawHit, MergedHit, RankedHit. Do NOT re-export these names from scripts/rag/types.py; always import directly from shared.types.`
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 5 - that Plan records this page's `:60` re-export rule as satisfied (`plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md:78`) after it removes `RagHit` from `rag/types.py`'s `__all__`, which is the state this document's rewrite of that rule must preserve
- The rule at `:60` is architectural, not decorative: `piprev004` records it as satisfied after removing `RagHit` from `rag/types.py`'s `__all__`, so the rewrite must keep the prohibition and only move the module it names (Plan row evidence).
- The `from shared.types import RagHit, RawHit, MergedHit, RankedHit` instruction stays byte-identical: the Plan deletes no shared type (Plan row responsibility).

## Design decisions

- Move the prohibition's module name to `scripts/rag/stage.py` rather than dropping the sentence: after commit 4 `stage.py` is the module whose `__all__` holds `SearchDiagnostics` and `PipelineRunResult`, so it is the module a future contributor could re-export `RagHit` from (Plan Design decision 6, AC-5).
- Land each half in the commit that makes it necessary - `:50` in commit 2, `:60` in commit 4 - so no commit ships a page that names a deleted module (Plan Release unit 2 and unit 4 reasons).

## Alternatives considered

- Delete the prohibition sentence after `rag/types.py` disappears: rejected - the rule outlives the module it names, and the Frozen `piprev004` Plan records it as the reason `RagHit` was removed from `types.py`'s `__all__` (Plan row evidence).
- Rewrite `:60` generically as "do not re-export shared types" with no module name: rejected - the value of the sentence is that it names the concrete module contributors are tempted to re-export from, and a generic rule is not checkable.
- Handle `:50` in seq 9's docstring edit: rejected - seq 9 edits the code docstring in `scripts/shared/types.py`; this row edits the page, and the Plan keeps them as separate rows in the same commit (Plan rows 9 and 22).

## Implementation

### Target file
`docs/40_shared/shared_02_01_types_and_protocols-core-types.md`

### Procedure

1. Re-locate the `## 4. RagConfig` paragraph and the `**Import:**` line by content (Plan Phase 1).
2. Commit 2: change `rag.models_config.*` to `rag.models_data.*` in the `:50` paragraph, leaving the `RagPipelineConfig` alternative and the rest of the sentence unchanged (Plan Phase 3, REQ-009, AC-7).
3. Commit 4: change `scripts/rag/types.py` to `scripts/rag/stage.py` in the `:60` prohibition, keeping the `Import:` instruction and the sentence's shape (Plan Phase 5, REQ-009, AC-5).
4. Run `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain shared` in each editing commit (Plan Validation plan).

### Method

- Two single-phrase changes in two commits; no heading, section order, or other paragraph changes.

### Details

- The page sits in the `shared` docs domain, so its consistency check is `--domain shared` rather than `--domain rag`, which is why this row's gate list differs from seq 20 and seq 21 (Plan row evidence).
- `scripts/shared/types.py:82`'s code docstring carries the same `rag.models_config.RagConfigImpl` pointer (seq 9); the Plan lands both halves in commit 2 so code and documentation stop naming the deleted module in the same commit (Plan Phase 3).

## Compatibility considerations

- No closed Plan targets this page, so the recorded positions hold until this Plan's own commits (Plan row evidence).

## Security considerations

- The re-export prohibition is the documented guard against a rag-layer facade for shared hit types; keeping it after the move preserves that guard (Plan row evidence).

## Rollback considerations

- Reverting commit 2 restores the `:50` reference with the module; reverting commit 4 restores the `:60` reference with `scripts/rag/types.py` (Plan Release unit 2 and unit 4 reasons).

## Validation plan

- `rg -n "rag\.models_config" docs/40_shared/shared_02_01_types_and_protocols-core-types.md` returns no match after commit 2, and `rag.models_data.*` appears in the `RagConfig` paragraph (AC-7).
- `rg -n "Do NOT re-export these names from scripts/rag/stage.py" docs/40_shared/shared_02_01_types_and_protocols-core-types.md` returns one match after commit 4, and `rg -n "scripts/rag/types.py"` returns no match (AC-5, AC-7).
- `uv run python tools/check_docs_quality.py` and `uv run python tools/check_docs_consistency.py --domain shared` are green after each editing commit (Plan Validation plan).

## Completion criteria

- The shared types page names `rag.models_data.*` for the ingestion-TOML family and names `scripts/rag/stage.py` in the re-export prohibition, with the rule and the import instruction intact (REQ-009; AC-5, AC-7).

## Out of Scope

- the `RagHit`, `RawHit`, `MergedHit`, and `RankedHit` documentation; the `RagConfig` protocol body in `scripts/shared/types.py` (seq 9); `docs/21_rag` pages (seq 20, seq 21).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the `RagConfig` paragraph and the `Import:` prohibition line | Completed | 2026-12-16 | 2026-12-16 | REQ-009 evidence; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 5 - records this page's re-export rule as satisfied after removing `RagHit` from `rag/types.py` executed in piprev013 commits 39304e50e dceb572f1 |
| 2 | Commit 2: change `rag.models_config.*` to `rag.models_data.*` | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-7 executed in piprev013 commits 39304e50e dceb572f1 |
| 3 | Commit 4: re-point the re-export prohibition to `scripts/rag/stage.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-009, AC-5, AC-7 executed in piprev013 commits 39304e50e dceb572f1 |
| 4 | Run the docs quality and shared docs consistency gates in each commit | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-5, AC-7 executed in piprev013 commits 39304e50e dceb572f1 |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | —

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-009
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `docs/40_shared/shared_02_01_types_and_protocols-core-types.md`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: `:50` names `rag.models_config.*` and `:60` is the re-export prohibition naming `scripts/rag/types.py`, both at the plan-cited lines.
- Executed in two commits: `39304e50e` changed `:50` to `rag.models_data.*`; `dceb572f1` rewrote `:60` to name `scripts/rag/stage.py`, keeping the rule and the `from shared.types import RagHit, RawHit, MergedHit, RankedHit` instruction intact (AC-5, AC-7).
- Gates: `check_docs_quality.py` clean and the shared-domain consistency check clean.
