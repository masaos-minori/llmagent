## Goal

Bring the guarded agent subpackages block back in step with its manifest by running the generator.

## Scope
**Release unit**: documentation symbol references

Plan step 7 (Phase 7) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 18): Modify — regenerate the guarded block from `registry/manifests/agent_api.yaml`.

## Assumptions

- `registry/manifests/agent_api.yaml` is clean at HEAD, so the reported drift is between the committed block and its
  committed manifest (Plan `Design`).
- The retired command and service modules named in the current block have no producer at HEAD, so the generator
  output cannot list them.

## Design decisions

- ADR-015 INV-01: the block is changed only by the generator run; no hand edit and no allowance entry.

## Alternatives considered

- Editing the block to remove the retired module names: rejected, because the generator owns the block and the guard
  test compares the committed copy with the manifest.

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure

Run `uv run python tools/generate_reference_table.py --type agent_subpackages` and commit the regenerated block.

### Method

Preview with `--dry-run` to see the block the generator produces, then regenerate in place and verify with `--check`.

### Details

The current block names `scripts/agent/commands/cmd_memory.py`, `memory_data_ops.py`, `memory_rebuild_ops.py`,
`memory_status.py`, none of which exists at HEAD. Rows 16 and 17 are regenerated in the same pass; all three must
report no drift.

## Compatibility considerations

Read by `tools/generate_reference_table.py` and cited by 4 files in `docs/`. The block is inside the release unit, so
`tests/tools/test_check_compat_shims.py::TestProductionCategoryZero` changes state only after rows 2, 6, 7, 10, 11,
12, 14-18 are complete.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/generate_reference_table.py --check`: exit 0, no `DRIFT` line (AC-004).
- `uv run pytest tests/tools/test_generate_reference_table.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The committed block equals the generator output for `registry/manifests/agent_api.yaml` and the drift check exits 0
(AC-004, AC-007).

## Out of Scope

`registry/manifests/agent_api.yaml`, which is not modified; the memory and agent blocks (rows 16, 17);
`scripts/agent/memory/models.py:102` (reference row, `UNK-04`).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `uv run python tools/generate_reference_table.py --type agent_subpackages` and commit the regenerated block | Pending | — | — | Plan step 7, frozen row 18; generator-only change |
| 2 | Run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` | Pending | — | — | `rules/tool-gates.md` generated-reference row |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-003` (the guarded blocks match their manifests and are produced by the generator); `AC-004`, `AC-007`
- **Source issue**: `issues/20261127-085937_amem009_docs-manifests-sync.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261205-193311_amem009_docs-manifests-sync.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261205-193311
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
