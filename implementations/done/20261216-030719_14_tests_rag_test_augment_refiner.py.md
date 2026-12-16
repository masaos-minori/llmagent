## Goal

- Re-point `tests/rag/test_augment_refiner.py:20` from `rag.models_config` to `rag.models_data` in commit 2, so the augment/refiner test keeps building `RagConfigImpl` after the module is deleted (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:20` is `from rag.models_config import RagConfigImpl`, directly above `from rag.models_result import SearchDiagnostics` at `:21`; the file imports no `rag.types` name.
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 3 - that Plan updates this constructor test file when it deletes the dead collaborator and setter, moving the import block this document re-points
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan deletes `embed_retry` and `embed_workers` from this file's `RagConfigImpl(...)` constructions and fixture data, so the assertions this document's import line feeds are those `piprev009` left, not the HEAD ones recorded here
- `SearchDiagnostics` stays imported from `rag.models_result` - the Plan records that all 19 sites already import it from that module and none import it from `rag.types` (Plan Predictable fallout check).

## Design decisions

- Re-point only the `models_config` line: the neighbouring `models_result` line is correct today and stays, so the diff isolates the moved name (Plan row responsibility).
- Land it in commit 2 with the other seven test rewires, because the deletion strands every one of them at once (Plan Release unit 2 reason).

## Alternatives considered

- Merge the two lines into one import: rejected - they name different modules, and merging would imply `SearchDiagnostics` moved, which it does not (seq 36, Plan row evidence).
- Delay the rewire to commit 4: rejected - commit 2 deletes `scripts/rag/models_config.py`.

## Implementation

### Target file
`tests/rag/test_augment_refiner.py`

### Procedure

1. Re-locate the import pair by content, after `piprev003` phase 3 and `piprev009` phase 5 landed (Plan Phase 1).
2. Rewrite `:20` as `from rag.models_data import RagConfigImpl`, keeping the alphabetical order against the `rag.models_result` line below it (Plan Phase 3, REQ-007).
3. Leave the `rag.models_result` line and every assertion untouched (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_augment_refiner.py -q` and `uv run ruff check tests/rag` (Plan Phase 3 gate list).

### Method

- One import-line module change; no body edits.

### Details

- `rag.models_data` sorts before `rag.models_result`, so the line order is preserved without moving any other import.
- The file constructs `RagConfigImpl(...)` for the augment stage tests; `piprev003` phase 3 rewrote those constructor calls and `piprev009` phase 5 removed the two embedding fields, so the re-read state is what this line feeds (seq 06).

## Compatibility considerations

- The file's collected count is unchanged by this Plan; the delta it carries belongs to `piprev003` and `piprev009` (Plan Phase 6).

## Security considerations

- No behavior change; the edit is an import path.

## Rollback considerations

- Reverting commit 2 restores the import line together with the module (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" tests/rag/test_augment_refiner.py` returns no match, and the `rag.models_result` import line is unchanged in `git diff` (AC-3).
- `uv run pytest tests/rag/test_augment_refiner.py -q` is green with unchanged expectations (Plan Phase 3).

## Completion criteria

- The augment/refiner test imports `RagConfigImpl` from `rag.models_data`, its `SearchDiagnostics` import still names `rag.models_result`, and its tests pass unchanged (REQ-007; AC-3).

## Out of Scope

- the constructor-call updates `piprev003` owns; the embedding-field removals `piprev009` owns; `scripts/rag/models_result.py`, which needs no edit.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import pair after `piprev003` and `piprev009` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 3 - updates this file's constructor test calls and imports; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields this file's fixtures and constructions pass executed in piprev013 commits 39304e50e |
| 2 | Re-point the import to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run the augment/refiner tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Related target files**: `tests/rag/test_augment_refiner.py`

## Execution Result (2026-12-16)
- Verified at `:20` as cited (piprev003 rewrote this file's body but not this import line) and executed in Commit 2 (39304e50e) in place; group order after the rename still places `rag.models_data` after `rag.llm_prompts` and before `rag.utils` under isort.
