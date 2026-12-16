## Goal

- Re-point `tests/rag/test_config_resolution.py:28` from `rag.models_config` to `rag.models_data` in commit 2, so the resolver test pair (seq 10, seq 18) keeps importing the config DTO from the module that declares it (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:28` is `from rag.models_config import RagConfigImpl`, directly beside `from rag.pipeline import RagPipeline` at `:29`; `:28` is the file's only `rag.models_config` reference.
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phase 2 - that Plan registers the `rrf_k` bound in this file's resolver expectations, changing the assertions the import line this document re-points feeds
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phases 3, 5, 7 - that Plan lands the connection contract assertions in this file, deletes the two embedding fields from its fixtures, and appends the regression coverage, which moves every line number recorded here
- `rag.models_data` sorts before `rag.pipeline`, so the re-pointed line keeps its position in the block (Plan row evidence, `pyproject.toml:110`).

## Design decisions

- Rewire this file in the same commit as `scripts/rag/config_resolution.py` (seq 10): the resolver and its test import the same class, and a green run is only possible when both move together (Plan Release unit 2 reason).
- Change no assertion and no fixture value: the resolver's contract assertions are `piprev007`'s and `piprev009`'s, and `AC-8` forbids changed expectations outside seq 19's guard (Plan AC-8).

## Alternatives considered

- Rewire the test in commit 4 after the pipeline-types move: rejected - commit 2 deletes the module this test imports.
- Drop the `RagConfigImpl` import and read the fields off the resolver's return value: rejected - it rewrites test intent that the Plan does not authorize.

## Implementation

### Target file
`tests/rag/test_config_resolution.py`

### Procedure

1. Re-locate the import pair by content, after `piprev007` phase 2 and `piprev009` phases 3, 5, and 7 landed, and record the file's collected count (Plan Phase 1).
2. Rewrite `:28` as `from rag.models_data import RagConfigImpl` (Plan Phase 3, REQ-007).
3. Confirm the assertions `piprev009` phase 7 added are byte-identical (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_config_resolution.py -q` and `uv run ruff check tests/rag` (Plan Phase 3 gate list).

### Method

- One import-line module change; no body edits.

### Details

- `piprev009` phase 7 appended regression coverage to this file, so the collected count to compare after commit 2 is the post-`piprev009` count, not the HEAD count (Plan Phase 1 baselines).
- This file is the only test target whose rewire is required for the contract checker to stay meaningful, because it asserts the resolved field values the manifest compares against `config/ingester.toml` (seq 08).

## Compatibility considerations

- Three closed Plans edit this file before this Plan; the Plan's Phase 6 whole-batch comparison expects their deltas and this Plan's zero (Plan Phase 6).

## Security considerations

- No behavior change; the edit is an import path.

## Rollback considerations

- Reverting commit 2 restores the import line with the module (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" tests/rag/test_config_resolution.py` returns no match, and `git diff` shows only the import line (AC-3).
- `uv run pytest tests/rag/test_config_resolution.py -q` is green with the collected count recorded in Plan Phase 1 (Plan Phase 1 baselines, AC-3).

## Completion criteria

- The resolver test imports `RagConfigImpl` from `rag.models_data`, its assertions are unchanged, and it passes beside the re-pointed resolver (REQ-007; AC-3).

## Out of Scope

- the resolver assertions `piprev007` and `piprev009` own; the resolver module itself (seq 10); the manifest edit (seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import pair and record the collected count after the gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phase 2 - registers the `rrf_k` bound in this file; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 3 - lands the connection contract assertions in this file executed in piprev013 commits 39304e50e |
| 2 | Re-point the import to `rag.models_data` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run the resolver tests and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Related target files**: `tests/rag/test_config_resolution.py`

## Execution Result (2026-12-16)
- Verified at `:30` (plan-cited `:28`, moved by piprev007's additions of the unmocked rejection cases) and executed in Commit 2 (39304e50e) in place; the module's tests pass with unchanged expectations.
