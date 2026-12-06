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

Step 3a findings recorded before execution:
- The regenerated block removes the four retired module rows, so the row's change is the generator output only, and
  `--check` exits 0.
- `check_docs_consistency.py --domain agent` reports 1 WARNING at `:47` for the `DbAction` row, whose text is the
  docstring copied from `scripts/agent/commands/enums.py:24`, "Actions available under the /db command group", while
  `/db` is not in `_COMMANDS`. The warning existed at HEAD too, at line 49 of the committed block.
- `check_command_drift` in `tools/_docs_consistency_lib.py` skips lines that `is_historical_line` accepts, so the only
  ways to clear this warning are a marker word in the source docstring or a reword that does not name a slash command.
  Both require changing `scripts/agent/commands/enums.py`, which is not a row of this Plan and is a source change, so
  the warning is reported to the user rather than fixed inside this row: ADR-015 INV-01 forbids hand-editing the block.
- `DbAction` has no consumer under `scripts/`, so the command group the docstring describes is not implemented at HEAD.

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
| 1 | Run `uv run python tools/generate_reference_table.py --type agent_subpackages` and commit the regenerated block | Completed | 20261206-082950 | 20261206-082950 | Plan step 7, frozen row 18; generator-only change generator run after rows 3-15 were corrected. The block now comes from its manifest and the stale rows for modules absent at HEAD are gone |
| 2 | Run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` | Completed | 20261206-082950 | 20261206-083025 | `rules/tool-gates.md` generated-reference row documentation-only case, generator-owned row. generate_reference_table --check exits 0, tests/tools/test_generate_reference_table.py passes 33 tests, check_docs_structure and check_docs_quality pass on the file, gates pass additional note for the recorded finding. check_docs_consistency --domain agent reports 1 warning at agent_14 :47 from the DbAction docstring in scripts/agent/commands/enums.py :24. The warning existed at HEAD at line 49. The generator copies the docstring, so the warning cannot be cleared inside a generator-owned row. Reported to the user |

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
