## Goal

- Re-point the one docstring line in the `RagConfig` protocol's "Related config types live in" block from `rag.models_config.RagConfigImpl` to `rag.models_data.RagConfigImpl`, so the shared protocol no longer names a deleted module (REQ-004, REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `scripts/shared/types.py:80-82` is the block: `This is NOT a file-format DTO.  Related config types live in:` then `- mcp_servers.rag_pipeline.rag_pipeline_models.RagPipelineConfig (MCP TOML)` then `- rag.models_config.RagConfigImpl (concrete implementation of this contract)`.
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan edits the `RagConfig` protocol fields at `scripts/shared/types.py:74,103-108` and leaves the `:82` docstring line naming `rag.models_config.RagConfigImpl` stale, which is why this document's one-line fix lands in the commit that makes it stale
- Only the docstring names the module: `rg -n "rag\.models_config" scripts/shared` matches no import line, so the protocol itself needs no change (Plan row evidence).
- The re-export rule at `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:60` is a documentation matter handled in commit 4 (seq 22), not here.

## Design decisions

- Fix the stale reference in the commit that makes it stale rather than leaving it for a documentation Plan: the line becomes false the moment commit 2 deletes the module, and a false cross-layer pointer in a protocol docstring is the kind of claim the repository's later Plans have to re-verify (Plan row responsibility, Design decision 6).
- Edit the single line's module path only, keeping the parenthetical role text and the neighbouring `RagPipelineConfig` line byte-identical (Plan row responsibility).

## Alternatives considered

- Leave the docstring as written and let `piprev014` (stale docstring claims) fix it: rejected - `piprev014` audits claims about behavior, and this line names a module that this Plan deletes, so the fix belongs to the deleting commit (Plan row evidence, `UNK-03` note).
- Drop the line entirely: rejected - it is the pointer that tells an agent-layer reader where the concrete implementation lives, and the sibling `RagPipelineConfig` line shows the intended shape of the block.
- Rewrite the whole block to describe the config family generically: rejected - it is a wider documentation edit than the deletion requires, and Plan Policy forbids unrelated rewrites.

## Implementation

### Target file
`scripts/shared/types.py`

### Procedure

1. Re-locate the block by its `This is NOT a file-format DTO.` sentence after `piprev009` phase 5 landed, and confirm the field deletions that Plan made (Plan Phase 1).
2. Change the line to `- rag.models_data.RagConfigImpl (concrete implementation of this contract)` (Plan Phase 3, REQ-004, REQ-007).
3. Confirm no import line in the file changes and the `RagConfig` protocol members are untouched (Plan row evidence).
4. Run `uv run mypy scripts` and `uv run python tools/check_docs_consistency.py --domain shared` alongside the commit's other gates (Plan Phase 3 gate list).

### Method

- One docstring line's module path; the protocol body, its members, and every other docstring in the file are unchanged.

### Details

- `piprev009`'s own target row on this file edits the protocol fields (`:74`, `:103-108`) and records that it leaves `:82` stale, which is the coordination this document completes (Plan row evidence `piprev009:65`).
- `tools/check_docstrings_baseline.txt` holds no `shared/types.py` row in the rag block, and this edit does not change any first docstring line, so no baseline row moves (seq 04).

## Compatibility considerations

- The protocol is structural: no code imports `RagConfigImpl` from `scripts/shared/types.py`, so the edit cannot strand an import (Plan row evidence).
- `docs/40_shared/shared_02_01_types_and_protocols-core-types.md:50` names the same family in prose and is rewritten by commit 2 in seq 22, keeping code and docs consistent in the same commit (Plan Phase 3).

## Security considerations

- No behavior or contract changes; the edit only keeps a cross-layer pointer truthful.

## Rollback considerations

- Reverting commit 2 restores both the module and the docstring line that names it (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" scripts/shared/types.py` returns no match, and `rg -n "rag\.models_data\.RagConfigImpl" scripts/shared/types.py` returns one match (AC-3).
- `git diff -- scripts/shared/types.py` shows one modified line inside the docstring block, with no change to `class RagConfig` or its members (Plan row responsibility).
- `uv run mypy scripts` is green with the same error count as the Plan Phase 1 baseline (Plan Phase 1 baselines).

## Completion criteria

- The `RagConfig` protocol docstring names `rag.models_data.RagConfigImpl`, the protocol's members are unchanged, and the fix landed in the commit that deleted `scripts/rag/models_config.py` (REQ-004, REQ-007; AC-3).

## Out of Scope

- the `RagConfig` protocol fields, which are `piprev009` `REQ-007`; the re-export prohibition in the shared types documentation page (seq 22); the other config pointers in the same block.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the "Related config types live in" block after `piprev009` phase 5 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-004 evidence; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - edits the `RagConfig` protocol fields around the docstring block this document re-points executed in piprev013 commits 39304e50e |
| 2 | Re-point the `rag.models_config.RagConfigImpl` line to `rag.models_data.RagConfigImpl` | Completed | 2026-12-16 | 2026-12-16 | REQ-004, REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run mypy and the shared-domain docs consistency check | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Requirement ID**: REQ-004, REQ-007
- **Source issue**: issues/done/20261214-204013_piprev013_merge-small-rag-modules.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-140156_piprev013_merge-small-rag-modules.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261216-030719
- **Related target files**: `scripts/shared/types.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: the docstring block is at `:80-82` as cited, with `rag.models_config.RagConfigImpl (concrete implementation of this contract)` at `:82`; the piprev009 row on this file edited only the protocol fields, so the line was stale exactly as the plan predicts.
- Executed in Commit 2 (39304e50e): the one docstring line names `rag.models_data.RagConfigImpl`; the protocol and its members are unchanged (AC-3), and mypy 509 files is clean on the module.
