## Goal

Bring the guarded reference block for the memory module back in step with its manifest by running the generator.

## Scope
**Release unit**: documentation symbol references

Plan step 7 (Phase 7) of Plan `plans/20261205-193311_amem009_docs-manifests-sync.md`. Change Responsibility
(frozen row 16): Modify — regenerate the guarded `AUTO-GENERATED` block from `registry/manifests/memory_api.yaml`.

## Assumptions

- `registry/manifests/memory_api.yaml` is clean at HEAD, so the drift is in the committed copy of the block, not in
  the manifest (Plan `Design`).
- The generator reads `scripts/` docstrings, so the regenerated block can still print the retired-table claim from
  `scripts/agent/memory/models.py:102` (A7, `UNK-04`). AC-004 requires the block to match the manifest, not to be
  semantically current.
- No allowance entry is added to `check_compat_shims.py` and no name is removed from the manifest: the row's change
  is generator output only.

## Design decisions

- ADR-015 INV-01: the block is changed only by the generator, so no hand edit inside the `AUTO-GENERATED` block is
  permitted in this row.

## Alternatives considered

- Hand-editing the block to drop the retired module names: rejected, because it re-introduces drift against the
  manifest and breaks the generator contract that `tests/tools/test_generate_reference_table.py` guards.

## Implementation
### Target file
`docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Procedure

Run `uv run python tools/generate_reference_table.py --type memory` and commit the regenerated block.

### Method

Preview with `--dry-run` to see the block the generator produces, then regenerate in place and verify with `--check`.

### Details

The current block names `config_path.py`, `count_ops.py`, `import_ops.py`, `jsonl_store.py`, `pin_ops.py`,
`rebuild_ops.py`, none of which exists at HEAD. After regeneration the block must contain no `DRIFT` line for this
file. If the regenerated block still prints the docstring claim from `scripts/agent/memory/models.py:101`, that is
recorded as `UNK-04` and is not fixed here.

Step 3a findings recorded before execution:
- The `models.py` citation is `:101` at HEAD, not `:102`.
- The `--dry-run` block for `--type memory` names no module that is absent at HEAD: the file rows are
  `embedding_client.py`, `enums.py`, `exceptions.py`, `extract.py`, `fts_query.py`, `ingestion.py`, `injection.py`,
  `mapper.py`, `models.py` and the remaining existing modules, so the regeneration removes the six stale rows by itself.
- `UNK-04` is confirmed as still open: the regenerated row for `ConsistencyReport` carries the docstring
  "Row counts across memories / memories_fts / memories_vec tables", which names tables `scripts/db/schema_sql.py`
  declares none of. The generator copies the docstring, so the claim stays in the block until the source docstring is
  changed, which is not a row of this Plan.
- Rows 3-15 are applied, so rows 16-18 can be regenerated in one generator run, as the Plan's ordering requires.

## Compatibility considerations

Read by `tools/generate_reference_table.py` and cited by 3 files in `docs/`. The whole `docs/` set is evaluated by
`tests/tools/test_check_compat_shims.py::TestProductionCategoryZero`, so the release unit changes state only when
rows 2, 6, 7, 10, 11, 12, 14-18 are complete.

## Security considerations

N/A: documentation.

## Rollback considerations

N/A: revert the commit.

## Validation plan

- `uv run python tools/generate_reference_table.py --check`: exit 0, no `DRIFT` line (AC-004).
- `uv run pytest tests/tools/test_generate_reference_table.py -q`.
- `uv run python tools/run_validation_gates.py` after `git add -N` for the changed file.

## Completion criteria

The committed block equals the generator output for `registry/manifests/memory_api.yaml` and the drift check exits
0 (AC-004, AC-007).

## Out of Scope

`scripts/agent/memory/models.py:102` (reference row, `UNK-04`); `registry/manifests/memory_api.yaml`, which is not
modified by this Plan; the other two guarded blocks (rows 17, 18).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run `uv run python tools/generate_reference_table.py --type memory` and commit the regenerated block | Completed | 20261206-082950 | 20261206-082950 | Plan step 7, frozen row 16; generator-only change generator run after rows 3-15 were corrected. The block now comes from its manifest and the stale rows for modules absent at HEAD are gone |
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
- **Related target files**: `docs/23_agent/agent_11_04_memory-module-reference-generated.md`
