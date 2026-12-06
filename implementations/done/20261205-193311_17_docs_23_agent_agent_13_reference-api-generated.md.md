## Goal

Bring the guarded agent API reference block back in step with its manifest by running the generator.

## Scope
**Release unit**: documentation symbol references

Plan step 7 (Phase 7) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 17): Modify — regenerate the guarded block from `registry/manifests/agent_api.yaml`.

## Assumptions

- `registry/manifests/agent_api.yaml` is clean at HEAD, so the reported drift is between the committed block and its
  committed manifest (Plan `Design`).
- `--check` also compares the committed manifest against live sources, so the row is complete only when both
  comparisons pass.

## Design decisions

- ADR-015 INV-01: the block is changed only by the generator run; no hand edit and no allowance entry.

## Alternatives considered

- Editing the block to remove stale entries: rejected, because the generator owns the block and the guard test
  compares the committed copy with the manifest.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure

Run `uv run python tools/generate_reference_table.py --type agent` and commit the regenerated block.

### Method

Preview with `--dry-run` to see the block the generator produces, then regenerate in place and verify with `--check`.

### Details

The block currently reports `DRIFT` for this file. The regenerated content must come from
`registry/manifests/agent_api.yaml`; if it still prints the retired-table claim read from `scripts/agent/memory/models.py:101`,
that is recorded as `UNK-04` and is not fixed in this row.

Step 3a findings recorded before execution:
- The `models.py` citation is `:101` at HEAD, not `:102`.
- The regenerated block does not print the retired-table claim: the `ConsistencyReport` row is not in this file, so
  `UNK-04` applies only to the `agent_11_04` block (row 16).
- The only content change for this row is one summary line, `PromptSetup`, which now reads "Owns the initial system
  prompt." as the source docstring says, so the memory-setup claim is gone. `--check` exits 0 after the run.
- `--manifests` wrote the manifest files but their content is unchanged at HEAD, so the row's Out of Scope statement
  that `registry/manifests/agent_api.yaml` is not modified holds: the drift was in the documentation blocks, not in the
  manifests.

## Compatibility considerations

Read by `tools/generate_reference_table.py` and cited by 4 files in `docs/`. Rows 16 and 18 use the same generator
and the same `agent_api.yaml` manifest for the subpackages block, so all three are regenerated in one pass.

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

`scripts/agent/memory/models.py:102` (reference row, `UNK-04`); `registry/manifests/agent_api.yaml`, which is not
modified; the memory and subpackages blocks (rows 16, 18).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `uv run python tools/generate_reference_table.py --type agent` and commit the regenerated block | Completed | 20261206-082950 | 20261206-082950 | Plan step 7, frozen row 17; generator-only change generator run after rows 3-15 were corrected. The block now comes from its manifest and the stale rows for modules absent at HEAD are gone |
| 2 | Run `uv run python tools/generate_reference_table.py --check` and `uv run python tools/run_validation_gates.py` | Completed | 20261206-082950 | 20261206-082950 | `rules/tool-gates.md` generated-reference row documentation-only case, generator-owned row. generate_reference_table --check exits 0, tests/tools/test_generate_reference_table.py passes 33 tests, check_docs_structure and check_docs_quality pass on the file, gates pass |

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
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
