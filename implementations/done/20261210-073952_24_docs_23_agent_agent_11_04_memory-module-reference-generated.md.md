## Goal

Regenerate the generated Memory class and function reference so its guarded block matches the regenerated Memory manifest, removing the two retired classes and reflecting the new accessor and the changed KNN signature (`REQ-008`; `AC-008`).

## Scope
**Release unit**: api-surface

One regenerated generated document: the guarded block of `docs/23_agent/agent_11_04_memory-module-reference-generated.md`.

## Assumptions

- Verified 20261210: the generated block is delimited by `<!-- AUTO-GENERATED: generate_reference_table.py memory-class-function-reference -->` (line 36) and `<!-- END AUTO-GENERATED -->` (line 91 after the regeneration); lines 69-70 listed `ConsistencyReport` and `MemoryMaintenanceResult` with the summaries the Memory models carried.
- `tools/generate_reference_table.py --manifests` "re-render the guarded doc blocks from the committed manifests", so this document follows `registry/manifests/memory_api.yaml` (Plan row 23) rather than reading the sources directly.
- The document has hand-written front matter and prose outside the guarded block; those lines are not part of the generated range and are not edited by this row.

## Design decisions

- Regenerate only (`REQ-008`): the protected body is never hand-edited, and any wording change the curated Memory pages need belongs to the design-reconcile Plan (memory design reconcile), which the Plan's `Documentation Impact` states explicitly.
- Land this row in the same commit as Plan row 23: the doc-vs-manifest half of the drift check compares this file against the committed manifest, so regenerating one without the other leaves `--check` failing.

## Alternatives considered

- Hand-delete lines 69-70: rejected, the block is tool output and a hand edit is exactly the drift the check reports.

## Implementation
### Target file
`docs/23_agent/agent_11_04_memory-module-reference-generated.md`

### Procedure
- After Plan rows 6, 7, 10 and 11 and Plan row 23 have landed, run `uv run python tools/generate_reference_table.py --manifests --type memory` and commit the re-rendered guarded block.
- Confirm the rendered block no longer lists `ConsistencyReport` or `MemoryMaintenanceResult`, and that the `MemoryStore` and retriever rows show `iter_events` and the `knn_search` signature without `memory_type`.

### Method
- No edit outside the `<!-- AUTO-GENERATED: ... -->` and `<!-- END AUTO-GENERATED -->` markers.

### Details
- The block's summaries come from live docstrings, so Plan rows 6, 7, 10 and 11 docstring wording is what appears here; a docstring left stale in a source row shows up as stale summary text in this file.

## Compatibility considerations

- The embedding-dimension-pins Plan regenerates the same generated family from live sources for its own config rows. Regeneration is idempotent for this document, so landing order between the two Plans only matters for which commit the file last changed in; no content conflict is possible because both render from the same sources.

## Security considerations

- N/A: generated documentation.

## Rollback considerations

- N/A: revert the commit together with Plan row 23.

## Validation plan

- `uv run python tools/generate_reference_table.py --check` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria

- The guarded block contains neither retired class name, and `uv run python tools/generate_reference_table.py --check` exits 0.

## Out of Scope

- Curated Memory page prose and the settings descriptions, which belong to the design-reconcile Plan (memory design reconcile).
- The Agent-domain generated reference (`docs/23_agent/agent_14_reference-api-subpackages-generated.md`, Plan row 25).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the owner regeneration command after the Memory manifest row lands | Completed | 20261210-101902 | 20261210-101902 | guarded block re-rendered by the same owner command (2 retired rows removed); 3b correction as recorded in Plan row 23: class methods are not part of the rendered shape |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the reference check | Completed | 20261210-101902 | — | end-of-batch validation Pass (20261210): full suite 18819 passed / 4 skipped, diff-cover 100% on changed lines (fail-under=90), ruff format+check, mypy --no-namespace-packages 736 files, bandit -r scripts/ -ll no issues, lint-imports 10 kept, no bare except in scripts/, generate_reference_table.py --check no drift, 130 cited ADR tests passed, pre-commit run --all-files Pass, run_validation_gates.py fast mode all applicable gates Pass |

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
- **Requirement ID**: `REQ-008` (regenerate the manifest and generated references through the owner tool)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `docs/23_agent/agent_11_04_memory-module-reference-generated.md`
