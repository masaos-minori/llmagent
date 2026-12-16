## Goal

- Declare `RagConfigImpl` in `scripts/rag/models_data.py` by pasting the declaration block that `scripts/rag/models_config.py` holds, unchanged in fields, order, and mutability, so the rag config DTO lives in the same module as the other rag data DTOs (REQ-004).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `scripts/rag/models_config.py` is 865 B: `from __future__ import annotations` plus `from dataclasses import dataclass` and one `@dataclass` block at `:12-40` declaring 25 `bool` / `int` / `float` / `str` fields with no defaults, ending `mqe_prompt_template`, `mqe_n_queries`, `rerank_prompt_template`.
- Verified at HEAD 146f02001: this file is 2736 B and declares seven `@dataclass(frozen=True)` classes - `EmbeddingResponse` (`:17`), `ChunkDocument` (`:25`), `CrawlDocument` (`:46`), `ChunkRecord` (`:60`), `PreparedChunk` (`:72`), `ChunkSettings` (`:85`), `TwoStageFetchResult` (`:104`) - plus the `if TYPE_CHECKING: from shared.types import RagHit` block at `:12-13`.
- `Gated`: `plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md` phase 3 - that Plan deletes `EmbeddingResponse` (`scripts/rag/models_data.py:17`) and `ChunkRecord` (`:60`) from this file, leaving five frozen dataclasses, so the insertion point after the surviving classes and every line number recorded here move with it
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan's `REQ-007` deletes `embed_retry` and `embed_workers` from `scripts/rag/models_config.py:36-37`, so the block this document moves carries 23 fields, not the 25 measured at HEAD 146f02001
- The moved class keeps plain `@dataclass` mutability while every class already in this file is frozen: the Plan records that as the intended final state, and `config_resolution.py` mutates fields after construction, so freezing it here would change behavior (Plan REQ-004, AC-3).

## Design decisions

- Paste the block verbatim after the surviving frozen dataclasses rather than re-typing or reordering it: the commit is then provably a move, and `git diff` shows one deleted module and one appended block with identical field lines (Plan REQ-004, AC-3).
- Add no import beyond what the block needs: `dataclass` is the only decorator the block uses, and this file already imports it, so the append adds no import line (Plan row evidence: `models_config.py` needs only `dataclasses` today).
- Land the append in the same commit as the module deletion (seq 07), the ten import rewires, the manifest row (seq 08), the protocol docstring line (seq 09), the baseline row (seq 04), the guard (seq 05), and the three documentation rewrites: every one of them names `scripts/rag/models_config.py` (Plan Release unit 2 reason).

## Alternatives considered

- Keep `scripts/rag/models_config.py` as a re-export of `rag.models_data.RagConfigImpl`: rejected - an empty re-export module recreates the placeholder pattern commit 1 removes, and `tools/scan_reexport_usage.py` would report a facade with no consumer (Plan Design decision 2, row responsibility).
- Merge all three rag DTO modules into one `scripts/rag/models.py`: rejected on measurement - `models_data.py` (2736 B), `models_result.py` (3110 B), and `models_config.py` (865 B) together exceed the size the Plan's 32768 B gate discussion allows for a single readable module (Plan Alternatives).
- Freeze the moved dataclass while moving it: rejected - it is a behavior change the Plan does not authorize, and `scripts/rag/config_resolution.py` assigns to its fields (Plan row evidence).

## Implementation

### Target file
`scripts/rag/models_data.py`

### Procedure

1. Re-locate the surviving dataclasses in this file and the declaration block in `scripts/rag/models_config.py` by content, after `piprev004` phase 3 and `piprev009` phase 5 landed (Plan Phase 1).
2. Append the `@dataclass class RagConfigImpl:` block to this file after `TwoStageFetchResult`, with the field list exactly as `piprev009` left it (23 fields, current order, no defaults) (Plan Phase 3, REQ-004).
3. Confirm the `if TYPE_CHECKING: from shared.types import RagHit` block and the surviving classes stay byte-identical, and that `from __future__ import annotations` is already present at the top of this file (Plan row evidence).
4. Commit the append with seq 07 to seq 22 as commit 2 and run `uv run mypy scripts`, `uv run ruff check .`, `uv run ruff format --check`, and `uv run python tools/check_docstrings.py` (Plan Phase 3 gate list).

### Method

- One appended class block; no existing line of this file is edited, so `git diff` shows an addition-only hunk at the end of the module.

### Details

- The file grows from 2354 B (after `piprev004`'s deletions) to about 3017 B with the 23-field block, far under the 32768 B `tools/check_module_size.py` limit the Plan cites (Plan row evidence).
- `tools/check_docstrings_baseline.txt` holds a `rag/models_data.py` row (after the `rag/models_config.py` row at `:222`), and this commit does not change this file's first docstring line, so that row stays valid (seq 04, AC-6).
- `tools/_contract_manifests.py:137` already maps `ChunkSettings` to this file, which is why the manifest edit in seq 08 names the same module (Plan row evidence).

## Compatibility considerations

- `from rag.models_data import` already exists in `scripts/rag/pipeline.py:40`, `scripts/rag/stage_lifecycle.py:18`, and the rag test files, so the rewire commits shorten import lines rather than adding new ones (Plan rows for seq 10 to seq 19).
- `scripts/rag/models_result.py` is unaffected: its `SearchDiagnostics` declaration is imported by 19 sites and stays where it is (Plan Predictable fallout check).

## Security considerations

- No config key, default, or validation changes; the moved dataclass carries the same fields, so `tools/check_contract_drift.py`'s view of `config/ingester.toml` is unchanged apart from the manifest path in seq 08 (Plan REQ-004, AC-3).

## Rollback considerations

- Reverting commit 2 removes the appended class, restores `scripts/rag/models_config.py`, and restores the ten import lines, the manifest row, the baseline row, and the guard, because all of them are in the same commit (Plan Release unit 2 reason).

## Validation plan

- `rg -n "^class RagConfigImpl" scripts/rag/models_data.py` returns one match, and the class is the last declaration in the module (AC-3).
- `rg -c "^\s+\w+: (bool|int|float|str)" scripts/rag/models_data.py` equals the field count `piprev009` left in the source block, and the field names and order match `scripts/rag/models_config.py` exactly (Plan Phase 1 re-location, AC-3).
- `uv run python tools/check_module_size.py` reports `scripts/rag/models_data.py` under the limit, and `git diff -- scripts/rag/models_data.py` shows an addition-only hunk (Plan Phase 3).

## Completion criteria

- `scripts/rag/models_data.py` declares `RagConfigImpl` with the fields `piprev009` left, in their current order and mutability, the file's other declarations are byte-identical, and the append landed in the commit that deleted `scripts/rag/models_config.py` (REQ-004; AC-3).

## Out of Scope

- renaming or reordering the fields; freezing the dataclass; deleting `scripts/rag/models_config.py` itself (seq 07); the manifest and protocol edits (seq 08, seq 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the surviving dataclasses and the source block by content | Completed | 2026-12-16 | 2026-12-16 | REQ-004 evidence; Gated: plans/done/20261215-082930_piprev004_drop-unused-rag-vocabulary.md phase 3 - deletes `EmbeddingResponse` and `ChunkRecord` from this file, shrinking it to 2354 B and moving the surviving dataclass positions; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields from this file's dataclass before this Plan copies it executed in piprev013 commits 39304e50e |
| 2 | Append the `RagConfigImpl` block after the surviving frozen dataclasses | Completed | 2026-12-16 | 2026-12-16 | REQ-004, AC-3; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields from this file's dataclass before this Plan copies it executed in piprev013 commits 39304e50e |
| 3 | Run mypy, ruff, ruff format, and the docstring check for commit 2 | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3, AC-6 executed in piprev013 commits 39304e50e |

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `scripts/rag/models_data.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: 2352 B with five `@dataclass(frozen=True)` classes remaining after piprev004 deleted `EmbeddingResponse` and `ChunkRecord` (the plan's 'five of the seven'), the `TYPE_CHECKING` `RagHit` import at `:12-13`, and `dataclass, field` imported at `:9`.
- Executed in Commit 2 (39304e50e): `RagConfigImpl` appended after `TwoStageFetchResult` with its 23 fields in their current order and its plain `@dataclass` mutability, moved verbatim; the surviving classes and the TYPE_CHECKING import are byte-identical in the diff (AC-3), and no new import was needed because the moved annotations are all builtins. File 2352 B to 2987 B.
- Gates: mypy 509 source files clean, ruff check and format clean, `check_module_size.py` ALL OK, `check_contract_drift.py` 'No drift found.', and the module's test set passed inside the 180-passed commit-2 run.
- Batch verification delta recorded here because no procedure row exists for it: two test modules created after this plan by the closed `piprev008` and `piprev009` Plans import `RagConfigImpl` (`tests/rag/test_removed_pipeline_counters.py:17`, `tests/rag/test_removed_rag_config_fields.py:23`), so commit 2 rewired 11 `rag.models_config` sites rather than the plan's nine, and `docs/21_rag/rag_03_05_query_pipeline-augment-stages.md:41` names `PipelineRunResult.augment_result` and moved with the module in commit 4. REQ-007 covers stranded importers by content, and the commit messages of 39304e50e and dceb572f1 carry the evidence.
