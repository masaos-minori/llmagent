## Goal

- Change the `dto_file` of the `config/ingester.toml` contract in `tools/_contract_manifests.py` from `scripts/rag/models_config.py` to `scripts/rag/models_data.py`, so the contract checker keeps comparing the manifest against the module that now declares `RagConfigImpl` (REQ-004).

## Scope

**Release unit**: config DTO family merged

## Assumptions

- Verified at HEAD 146f02001: `:108` is `dto_file="scripts/rag/models_config.py",` inside the ingester contract entry, and `:137` is `dto_file="scripts/rag/models_data.py",` for the `ChunkSettings` contract; the reader path is `tools/check_contract_drift.py:79-84`, `_dto_fields` `:202-211`, and `_config_dto_drift` `:216-233`.
- `Gated`: `plans/done/20261215-110742_piprev009_sqlite-default-conflict.md` phase 5 - that Plan adds the two embedding keys to the ingester contract's `excluded_keys` (`tools/_contract_manifests.py:109-131`) and rewrites the documented-exception comment at `:91-96`, which moves the `:108` `dto_file` line this document edits
- `config/ingester.toml` keeps the keys the Frozen `piprev009` Plan excludes, so this document's edit is only the path - the key sets and the documented-exception comment are that Plan's change, not this one (Plan row evidence, `piprev009` `REQ-008`).
- The checker resolves `dto_file` against the filesystem, so a path naming a deleted module fails the run rather than degrading silently; that is why the edit must be in the same commit as the deletion (Plan row evidence: `check_contract_drift.py` reads every `dto_file`).

## Design decisions

- Edit the single `dto_file` value and nothing else in the entry: the contract's key list, exclusions, and comment describe the config file, not the module, so they stay as written (Plan row responsibility).
- Land it in commit 2 with the declaration move, the deletion, and the rewires, because a manifest pointing at a deleted module breaks the contract gate for every later commit (Plan Release unit 2 reason).

## Alternatives considered

- Delete the ingester contract entry because it pairs only part of the field set: out of this document's scope - the Frozen `piprev009` Plan records that question as its `UNK-05` and keeps the contract (Plan `piprev009` `:143`).
- Point `dto_file` at `scripts/rag/models_result.py`: rejected - `RagConfigImpl` moves to `models_data.py`, and `models_result.py` holds no config DTO (Plan Design decision 2).
- Leave `models_config.py` listed and update the checker to follow re-exports: rejected - it would require a compat shim the repository's closed Plans have already rejected.

## Implementation

### Target file
`tools/_contract_manifests.py`

### Procedure

1. Re-locate the ingester contract entry by content - its `config_file`, its `dto_name="RagConfigImpl"`, and its `dto_file` line - after `piprev009` phase 5 landed (Plan Phase 1).
2. Change that one `dto_file` value to `scripts/rag/models_data.py` (Plan Phase 3, REQ-004).
3. Leave the `ChunkSettings` entry (`:137`) and every other contract untouched (Plan row evidence).
4. Run `uv run python tools/check_contract_drift.py` and `uv run pytest tests/tools/test_check_contract_drift.py -q` (Plan Phase 3 gate list).

### Method

- One value change on one line; `git diff` shows a single modified line in the manifest.

### Details

- `tools/check_contract_drift.py` reads `dto_file` at `:79-84` and extracts the dataclass fields through `_dto_fields` at `:202-211`, so the comparison logic is untouched by the move (Plan row evidence).
- `tests/tools/test_check_contract_drift.py` collects 11 tests at HEAD, and the Plan expects that count unchanged (Plan Validation plan).

## Compatibility considerations

- The manifest is a tools-internal file: nothing under `scripts/` imports it, so no runtime import rewires depend on this edit (Plan Predictable fallout check).
- `config/ingester.toml` is not edited by this Plan; the file inventory docs page `docs/22_mcp/mcp_06_01_configuration-file-inventory.md` is verified to need no edit (Plan Predictable fallout check).

## Security considerations

- The contract gate keeps its power: after the edit the checker still compares the shipped config keys against the real dataclass, which is the check that guards rag config drift (Plan REQ-004, AC-3).

## Rollback considerations

- Reverting commit 2 restores the manifest path together with the module it names, so the checker is consistent at every commit boundary of the batch (Plan Release unit 2 reason).

## Validation plan

- `rg -n "dto_file=\"scripts/rag/models_config.py\"" tools/_contract_manifests.py` returns no match, and `rg -n "dto_file=\"scripts/rag/models_data.py\""` returns two matches (AC-3).
- `uv run python tools/check_contract_drift.py` prints `No drift found`, and `uv run pytest tests/tools/test_check_contract_drift.py -q` is green with the collected count recorded in Plan Phase 1 (Plan Validation plan, AC-3).

## Completion criteria

- Both rag config contracts in the manifest name existing modules, `check_contract_drift.py` reports no drift, and the change landed in commit 2 (REQ-004; AC-3).

## Out of Scope

- the `excluded_keys` set and the documented-exception comment, which are `piprev009` `REQ-008`; the checker logic in `tools/check_contract_drift.py`; `config/ingester.toml`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Re-locate the ingester contract entry after `piprev009` phase 5 landed | Completed | 2026-12-16 | 2026-12-16 | REQ-004 evidence; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - edits the same manifest entry's `excluded_keys` and comment, moving the `dto_file` line recorded here executed in piprev013 commits 39304e50e |
| 2 | Change the entry's `dto_file` to `scripts/rag/models_data.py` | Completed | 2026-12-16 | 2026-12-16 | REQ-004, AC-3; Gated: plans/done/20261215-110742_piprev009_sqlite-default-conflict.md phase 5 - edits the same manifest entry's `excluded_keys` and comment, moving the `dto_file` line recorded here executed in piprev013 commits 39304e50e |
| 3 | Run the contract-drift checker and its tests | Completed | 2026-12-16 | 2026-12-16 | REQ-008, AC-3 executed in piprev013 commits 39304e50e |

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
- **Related target files**: `tools/_contract_manifests.py`

## Execution Result (2026-12-16)
- Verified and executed in Commit 2 (39304e50e): the `ConfigDtoContract` for `config/ingester.toml` has its `dto_file="scripts/rag/models_config.py"` at `:110` measured at HEAD 287ba4fb4, not the plan-cited `:108`, because piprev009 and piprev011 added rows above it; the line was re-pointed to `scripts/rag/models_data.py` in the same commit as the deletion (REQ-004), and `:137` (`ChunkSettings` to `scripts/rag/models_data.py`) was not touched.
- Gates: `check_contract_drift.py` 'No drift found.' and `tests/tools/test_check_contract_drift.py` passed inside the 180-passed commit-2 run (`test_mapping_paths_exist` and `test_main_returns_0_for_live_repository` included).
