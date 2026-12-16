## Goal

- Delete `scripts/rag/models_config.py` in the commit that moves its only declaration to `scripts/rag/models_data.py`, so the config DTO family has one home instead of two (REQ-004).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: the file is 865 B and 40 lines: `from __future__ import annotations`, `from dataclasses import dataclass`, and the single `@dataclass class RagConfigImpl` block at `:12-40` declaring 25 fields, including `embed_retry` (`:36`) and `embed_workers` (`:37`).
- Verified at HEAD 146f02001: `rg -n "from rag\.models_config import|import rag\.models_config" scripts tests` returns 10 sites: `scripts/rag/config_resolution.py:13`, `scripts/rag/pipeline.py:39`, `scripts/rag/stage_lifecycle.py:17`, and seven test files (`tests/rag/test_rag_pipeline_stage.py:12`, `tests/rag/test_augment_refiner.py:20`, `tests/rag/test_llm_client_timeout.py:24`, `tests/rag/test_augment_integration.py:14`, `tests/rag/test_stage_lifecycle.py:21`, `tests/rag/test_config_resolution.py:28`, `tests/agent/test_rag_get_cfg.py:12`), every one importing only `RagConfigImpl`.
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan's `REQ-007` deletes `embed_retry` and `embed_workers` from `scripts/rag/models_config.py:36-37`, so the block this document moves carries 23 fields, not the 25 measured at HEAD 146f02001
- The Frozen `piprev011` Plan's `REQ-008` deletes the `scripts/rag/pipeline.py:39` import, and that Plan lands before this one, so commit 2 rewires nine sites, not ten (Plan row responsibility for seq 11).
- No `.importlinter` contract names `rag.models_config`, so the deletion cannot break a kept contract (verified: `rg -n "rag\.(mcp|maintenance|models_config|types)" .importlinter` returns 0 matches at HEAD 146f02001).

## Design decisions

- Delete the module outright rather than leaving a re-export: keeping it would recreate the docstring-only placeholder pattern commit 1 removes, which is the Issue's central complaint (Plan Design decision 2, row responsibility).
- Land the deletion in commit 2 with every rewire that its deletion strands, in one commit, because a module deletion with a stranded import is an unrunnable tree (Plan Release unit 2 reason, REQ-007).

## Alternatives considered

- Re-export `RagConfigImpl` from the old path for one release: rejected - the repository records no deprecation window for internal rag DTOs, and `tools/check_compat_shims.py`'s `_REMOVED_NAME_PATTERNS` route was rejected by `piprev004`, `piprev005`, `piprev006`, and `piprev010` (Plan row evidence).
- Move the class to `scripts/rag/models_result.py` instead: rejected - `models_result.py` is 3110 B and holds result DTOs, while `models_data.py` is the data-DTO module the `rag.models_data` import sites already use (Plan Design decision 2).

## Implementation

### Target file
`scripts/rag/models_config.py`

### Procedure

1. Confirm `piprev009` phase 5 landed and re-read the field list, then re-locate the whole block by content (Plan Phase 1).
2. Re-point every surviving `from rag.models_config import RagConfigImpl` line to `rag.models_data`, folding into an existing `rag.models_data` import line where one exists, keeping isort's alphabetical order (`pyproject.toml:110`) (Plan Phase 3, REQ-007; seq 09 to seq 19).
3. `git rm scripts/rag/models_config.py` in the same commit (Plan Phase 3, REQ-004).
4. Run `uv run mypy scripts`, `uv run ruff check .`, and `rg -n "from rag\.models_config import|import rag\.models_config" scripts tests` and require no match (Plan Phase 3, AC-3).

### Method

- One whole-file deletion plus nine import-line rewrites (ten at HEAD, minus the one `piprev011` removes); no field, name, or default changes anywhere.

### Details

- `scripts/rag/config_resolution.py` builds the dataclass with keyword arguments, so the deletion strands an import line only, not a call shape (seq 10).
- The module's baseline row `rag/models_config.py` (`:222`) is deleted in the same commit (seq 04), and the guard `test_rag_models_config_module_removed` (new) is appended in the same commit (seq 05).

## Compatibility considerations

- All ten importers import only `RagConfigImpl`, so no importer needs a second module added and no name collides with `models_data.py`'s existing declarations (Plan row evidence).
- `tests/agent/test_rag_get_cfg.py` keeps its own rag-module guards untouched by this commit; only its import line changes (seq 19).

## Security considerations

- The config surface the contract checker compares against `config/ingester.toml` is unchanged; only its module path moves, which seq 08 records in the manifest (Plan REQ-004, AC-3).

## Rollback considerations

- Reverting commit 2 restores the module, its baseline row, its guard, its manifest entry, and its ten import lines as one unit (Plan Release unit 2 reason).

## Validation plan

- `scripts/rag/models_config.py` does not exist and `rg -n "from rag\.models_config import|import rag\.models_config" scripts tests` returns no match (AC-3).
- `test_rag_models_config_module_removed` passes, and `uv run python tools/check_docstrings.py` reports 254 grandfathered rows with no `STALE BASELINE ENTRIES` block (seq 04, AC-3, AC-6).
- `uv run mypy scripts` reports no new error in the rag layer, and `uv run ruff check .` plus `uv run ruff format --check` are green (Plan Phase 3).

## Completion criteria

- `scripts/rag/models_config.py` does not exist, every former importer imports `RagConfigImpl` from `rag.models_data`, the guard passes, the baseline holds 254 rows, and the deletion landed in the merge commit (REQ-004, REQ-007; AC-3).

## Out of Scope

- the class declaration itself (seq 06); the manifest and protocol-docstring edits (seq 08, seq 09); the baseline row and guard (seq 04, seq 05); the documentation rewrites (seq 20 to seq 22).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-read the field list and re-locate the ten import sites by content | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-007 evidence; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields from this file's dataclass before this Plan copies it executed in piprev013 commits 39304e50e |
| 2 | Re-point the surviving importers to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3; Gated: plans/done/20261215-120829_piprev011_false-lazy-import-claims.md phase 4 - deletes the `scripts/rag/pipeline.py:39` import this Plan would otherwise rewire executed in piprev013 commits 39304e50e |
| 3 | `git rm scripts/rag/models_config.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-004, AC-3 executed in piprev013 commits 39304e50e |
| 4 | Run mypy, ruff, and the no-importer check | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Related target files**: `scripts/rag/models_config.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: 821 B exactly as the plan predicts for post-piprev009 execution time (25 fields less `embed_retry` and `embed_workers`), one dataclass block at `:12-38` with the module docstring and `dataclasses` import above it.
- Executed in Commit 2 (39304e50e): `git rm` in the same commit as the move and the manifest edit; the guard `test_rag_models_config_module_removed` covers the path (`39304e50e`), and `rg -n "from rag\.models_config import|import rag\.models_config" scripts tests` returns nothing after the commit.
