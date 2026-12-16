## Goal

- Re-point `tests/rag/test_rag_pipeline_stage.py:12` from `rag.models_config` to `rag.models_data` in commit 2, with no assertion change, so the stage test builds the config DTO from the module that now declares it (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:12` is `from rag.models_config import RagConfigImpl`, sitting directly above `from rag.stage import PipelineContext` at `:13`; `:12` is the file's only `rag.models_config` reference.
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan deletes `embed_retry` and `embed_workers` from this file's `RagConfigImpl(...)` constructions and fixture data, so the assertions this document's import line feeds are those `piprev009` left, not the HEAD ones recorded here
- The file is not a commit 4 target: its `rag.stage` import names `PipelineContext`, not `PipelineRunResult`, so the pipeline-types move strands nothing here (Plan row responsibility).

## Design decisions

- Change the module in the import line and touch no test body, so the commit proves the move is vocabulary-only (Plan row responsibility, AC-3).
- Land it in commit 2 with the declaration move and the module deletion, because after that commit `rag.models_config` does not exist and this file cannot import (Plan Release unit 2 reason).

## Alternatives considered

- Import `RagConfigImpl` from `rag.models_config` through a re-export: rejected - the Plan deletes the module (seq 07) and closed Plans `piprev004` to `piprev010` rejected the shim route.
- Re-point the line in commit 4 together with the pipeline-types rewires: rejected - commit 2 already deletes the module, which would make commit 2's gate run uncollectable.

## Implementation

### Target file
`tests/rag/test_rag_pipeline_stage.py`

### Procedure

1. Re-locate the import pair `from rag.models_config import RagConfigImpl` / `from rag.stage import PipelineContext` by content, after `piprev009` phase 5 landed (Plan Phase 1).
2. Rewrite the line as `from rag.models_data import RagConfigImpl`, keeping it above the `rag.stage` line so isort's alphabetical order holds (`pyproject.toml:110`) (Plan Phase 3, REQ-007).
3. Confirm no assertion, fixture, or patch string changes in the file (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_rag_pipeline_stage.py -q` and `uv run ruff check tests/rag` (Plan Phase 3 gate list).

### Method

- One import-line module change in a test module; no body edits.

### Details

- `rag.models_data` sorts before `rag.stage`, so the line keeps its position and the diff is one line.
- The file's fixtures pass `RagConfigImpl(...)` with keyword arguments; `piprev009` `REQ-007` already removed the two embedding keys from those calls, so this Plan must not re-add them when it re-reads the file (seq 06, seq 07).

## Compatibility considerations

- The file's collected test count is unchanged, which is what the Plan's whole-batch delta check relies on (Plan AC-8, Phase 6).

## Security considerations

- No behavior change; the edit is an import path.

## Rollback considerations

- Reverting commit 2 restores the import line together with the module it names (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" tests/rag/test_rag_pipeline_stage.py` returns no match, and `rg -n "^from rag\.models_data import RagConfigImpl" tests/rag/test_rag_pipeline_stage.py` returns one match (AC-3).
- `uv run pytest tests/rag/test_rag_pipeline_stage.py -q` is green with unchanged expectations, and `git diff -- tests/rag/test_rag_pipeline_stage.py` shows one modified import line (Plan Phase 3, AC-3).

## Completion criteria

- The stage test imports `RagConfigImpl` from `rag.models_data`, its assertions are unchanged, and its tests pass (REQ-007; AC-3).

## Out of Scope

- the config DTO declaration (seq 06); the `rag.stage` import, which this file already uses correctly; the pipeline-types rewires in commit 4 (seq 17).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import pair after `piprev009` phase 5 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields this file's fixtures and constructions pass executed in piprev013 commits 39304e50e |
| 2 | Re-point the import to `from rag.models_data import RagConfigImpl` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run the stage tests and ruff for commit 2 | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Requirement ID**: REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `tests/rag/test_rag_pipeline_stage.py`

## Execution Result (2026-12-16)
- Verified at `:12` as cited and executed in Commit 2 (39304e50e) by renaming the module in place; the module's tests pass with unchanged expectations (180 passed in the commit-2 run).
