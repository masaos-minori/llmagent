## Goal

- Re-point `scripts/rag/config_resolution.py`'s `RagConfigImpl` import from `rag.models_config` to `rag.models_data`, so the resolver builds the config DTO from the module that now declares it (REQ-007).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `scripts/rag/config_resolution.py:13` is `from rag.models_config import RagConfigImpl`, the file's only `rag.models_config` reference; the resolver constructs `RagConfigImpl(...)` with keyword arguments from the ingester TOML.
- `Gated`: `plans/done/20261215-094805_piprev007_single-source-rrf-k.md` phases 4, 6 - those Plans record the `rrf_k` ownership in this file's resolution code and in its documentation, editing the region below the import line this document re-points
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 3 - that Plan lands the rag-side connection contract in this file, changing the arguments built from `RagConfigImpl` and moving the import block and the call sites
- No other line of the file changes in this commit: the keyword arguments, the default lookups, and the `RagConfig` protocol conformance are untouched by the move (Plan row responsibility).

## Design decisions

- Rewire only the import line and keep the constructor call unchanged: the dataclass keeps its name, field names, and order, so a keyword-argument call is immune to the move (Plan REQ-007, AC-3).
- Land it in commit 2 with the declaration move, the module deletion, and the other rewires, because the resolver is the only production path that builds `RagConfigImpl` and an unrewired import makes the tree unrunnable (Plan Release unit 2 reason).

## Alternatives considered

- Import the module and reference `models_data.RagConfigImpl`: rejected - every other rag module uses from-imports for DTO names, and isort would reorder a module import differently (Plan row evidence, `pyproject.toml:110`).
- Leave the resolver importing `rag.models_config` and re-export the class: rejected - the Plan deletes the module precisely to stop maintaining a second rag DTO namespace (Plan Design decision 2).

## Implementation

### Target file
`scripts/rag/config_resolution.py`

### Procedure

1. Re-locate the import block and the `RagConfigImpl(` construction site by content, after `piprev007` phases 4 and 6 and `piprev009` phase 3 landed (Plan Phase 1).
2. Change `:13` to `from rag.models_data import RagConfigImpl`, keeping the import block's isort order (`rag.models_data` sorts among the rag imports it already sits in) (Plan Phase 3, REQ-007).
3. Confirm no other line of the file changes for this commit (Plan row responsibility).
4. Run `uv run pytest tests/rag/test_config_resolution.py -q`, `uv run mypy scripts`, and `uv run ruff check scripts/rag` (Plan Phase 3 gate list).

### Method

- One import-line change; the resolver's logic, defaults, and returned object are unchanged.

### Details

- `tests/rag/test_config_resolution.py` imports `RagConfigImpl` and `RagPipeline` and is rewired in the same commit (seq 18), so the resolver test pair stays green together.
- `scripts/rag/pipeline.py` and `scripts/rag/stage_lifecycle.py` receive the resolved object rather than importing the class themselves except at `pipeline.py:39` and `stage_lifecycle.py:17` (seq 11, seq 12).

## Compatibility considerations

- `piprev009` `REQ-007` removes two fields from the dataclass and its own row on this file already removes the corresponding resolution lines, so this Plan must not re-add them when it re-reads the file (Plan row evidence `piprev009:65`).
- `config/ingester.toml` is not edited, and `tools/check_contract_drift.py` keeps comparing it against the moved dataclass through the manifest path (seq 08).

## Security considerations

- Config resolution behavior is unchanged, so no new default or credential path is introduced (Plan REQ-007).

## Rollback considerations

- Reverting commit 2 restores this import line together with the module it names (Plan Release unit 2 reason).

## Validation plan

- `rg -n "rag\.models_config" scripts/rag/config_resolution.py` returns no match, and `rg -n "^from rag\.models_data import" scripts/rag/config_resolution.py` returns one match (AC-3).
- `uv run pytest tests/rag/test_config_resolution.py -q` is green with unchanged expectations, and `git diff -- tests/rag/test_config_resolution.py` shows only its import line (seq 18, AC-3).
- `uv run mypy scripts` reports the Plan Phase 1 baseline error state (Plan Phase 1 baselines).

## Completion criteria

- `scripts/rag/config_resolution.py` imports `RagConfigImpl` from `rag.models_data`, its logic is otherwise identical, and its tests pass unchanged (REQ-007; AC-3).

## Out of Scope

- the resolver's defaults and connection arguments, which `piprev009` owns; `config/ingester.toml`; the manifest edit (seq 08).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the import block and the construction site after the gating Plans landed | Completed | 2026-12-16 | 2026-12-16 | REQ-007 evidence; Gated: plans/done/20261215-094805_piprev007_single-source-rrf-k.md phases 4, 6 - record the `rrf_k` ownership in this file; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 3 - land the connection contract in this file executed in piprev013 commits 39304e50e |
| 2 | Change the import to `from rag.models_data import RagConfigImpl` | Completed | 2026-12-16 | 2026-12-16 | REQ-007, AC-3 executed in piprev013 commits 39304e50e |
| 3 | Run the resolver tests, mypy, and ruff | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Related target files**: `scripts/rag/config_resolution.py`

## Execution Result (2026-12-16)
- Verified at HEAD 287ba4fb4: the `RagConfigImpl` import sits at `:18` (plan-cited `:13`), moved down by piprev007's docstring and early-return rewrites and piprev009's key additions; it is the module's only `rag.` import, so the rename kept the isort group position.
- Executed in Commit 2 (39304e50e): `from rag.models_data import RagConfigImpl` in place; the diff for this file is one changed import line and nothing else (REQ-007); `tests/rag/test_config_resolution.py` passed in the 180-passed run.
