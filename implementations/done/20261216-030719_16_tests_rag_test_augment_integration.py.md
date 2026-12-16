## Goal

- Re-point `tests/rag/test_augment_integration.py:14` from `rag.models_config` to `rag.models_data` in commit 2, so the augment integration test keeps constructing `RagConfigImpl` after the module is deleted (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:14` is `from rag.models_config import RagConfigImpl`, directly above `from rag.models_result import SearchDiagnostics` at `:15`; the file imports no `rag.types` name.
- `Gated`: `plans/done/20261215-075115_piprev003_refiner-concern-split.md` phase 3 - that Plan updates this constructor test file when it deletes the dead collaborator and setter, moving the import block this document re-points
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan deletes `embed_retry` and `embed_workers` from this file's `RagConfigImpl(...)` constructions and fixture data, so the assertions this document's import line feeds are those `piprev009` left, not the HEAD ones recorded here
- This file is one of the two constructor test files the Frozen `piprev003` Plan updates, so the import block must be re-located against that Plan's text rather than the HEAD text (Plan Phase 1).

## Design decisions

- Re-point only the `models_config` line and leave the `models_result` line, which is the same decision recorded for seq 14 (Plan row responsibility).
- Land it in commit 2 with the declaration move, the deletion, and the other rewires (Plan Release unit 2 reason).

## Alternatives considered

- Merge the two import lines: rejected - they name different modules and only one name moves.
- Move `SearchDiagnostics` here too: rejected - `scripts/rag/models_result.py` keeps its declaration and its 19 import sites (Plan Predictable fallout check).

## Implementation

### Target file
`tests/rag/test_augment_integration.py`

### Procedure

1. Re-locate the import pair by content, after `piprev003` phase 3 and `piprev009` phase 5 landed (Plan Phase 1).
2. Rewrite `:14` as `from rag.models_data import RagConfigImpl`, keeping the order against the `rag.models_result` line below it (Plan Phase 3, REQ-007).
3. Leave every assertion and fixture untouched (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_augment_integration.py -q` and `uv run ruff check tests/rag` (Plan Phase 3 gate list).

### Method

- One import-line module change; no body edits.

### Details

- The file builds a real augment stage against a mocked LLM client; the config object it passes is constructed with keyword arguments, so the move is invisible to it.
- `piprev009` `REQ-007` already dropped the embedding fields from `RagConfigImpl`, so this Plan re-reads the fixtures rather than copying the HEAD call shape (seq 06).

## Compatibility considerations

- The collected count is unchanged by this Plan; the delta belongs to `piprev003` and `piprev009` (Plan Phase 6).

## Security considerations

- No behavior change; the edit is an import path.

## Rollback considerations

- Reverting commit 2 restores the import line with the module (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" tests/rag/test_augment_integration.py` returns no match, and `git diff` shows only the import line (AC-3).
- `uv run pytest tests/rag/test_augment_integration.py -q` is green with unchanged expectations (Plan Phase 3).

## Completion criteria

- The augment integration test imports `RagConfigImpl` from `rag.models_data`, its `SearchDiagnostics` import still names `rag.models_result`, and its tests pass unchanged (REQ-007; AC-3).

## Out of Scope

- the constructor-call updates `piprev003` owns; the embedding-field deletions `piprev009` owns; `scripts/rag/models_result.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import pair after `piprev003` and `piprev009` landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-075115_piprev003_refiner-concern-split.md phase 3 - updates this file's constructor test calls and imports; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - deletes the two embedding fields this file's fixtures and constructions pass executed in piprev013 commits 39304e50e |
| 2 | Re-point the import to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run the augment integration tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Related target files**: `tests/rag/test_augment_integration.py`

## Execution Result (2026-12-16)
- Verified at `:14` as cited and executed in Commit 2 (39304e50e) in place; the module's tests pass unchanged.
