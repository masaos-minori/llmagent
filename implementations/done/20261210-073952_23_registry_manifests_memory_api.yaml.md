## Goal

Regenerate the Memory API manifest through its owner tool so it stops listing the removed classes and starts listing the new public accessor, keeping the manifest-vs-source half of the two-way drift check clean (`REQ-008`; `AC-008`).

## Scope
**Release unit**: api-surface

One regenerated generated artifact: `registry/manifests/memory_api.yaml`.

## Assumptions

- Verified 20261210: `registry/manifests/memory_api.yaml` lines 145-152 hold the `ConsistencyReport` and `MemoryMaintenanceResult` entries (file, kind, name, signature, summary).
- Plan rows 6 and 7 remove those two classes from the Memory models module and its exports.
- `tools/generate_reference_table.py --manifests` writes `registry/manifests/*.yaml` for every registered manifest and then re-renders the guarded doc blocks from the committed manifests; `--check` writes nothing and exits 1 when a committed manifest drifted from its live sources or a generated doc block drifted from its committed manifest. `--type memory` restricts the pass to the Memory domain.
- The manifest is derived from live sources, so the regeneration must run after every Memory code row of this Plan has landed (Plan rows 6, 7, 10 and 11 change the symbols the manifest enumerates).

## Design decisions

- Never hand-edit the manifest (`REQ-008` wording: "Regenerate ... never by hand"): the file is tool output, and a hand edit re-introduces exactly the drift class the two-way check exists to catch.
- Run the regeneration once, in Phase 6, after all source rows land: running it per row would rewrite the manifest against an intermediate source state and could mask a symbol another row removes.

## Alternatives considered

- Hand-delete the two class entries and leave the rest as-is: rejected, `iter_events` and the `knn_search` signature change would still leave the manifest stale, and the hand edit itself violates `REQ-008`.

## Implementation
### Target file
`registry/manifests/memory_api.yaml`

### Procedure
- After Plan rows 6, 7, 10 and 11 are implemented, run `uv run python tools/generate_reference_table.py --manifests --type memory` and commit the resulting file as tool output.
- Confirm the regenerated file: no `ConsistencyReport` or `MemoryMaintenanceResult` entry remains, and a `MemoryStore.iter_events` entry appears with the `knn_search` signatures that no longer carry `memory_type`.

### Method
- No manual edit of any line in the file.

### Details
- `--manifests --type memory` restricts the manifest rewrite to the Memory domain; the artifact-wide regeneration for the other domains is Plan rows 25 and 27's step, and `--check` with no `--type` is the gate that covers all of them.

## Compatibility considerations

- Phase 6 ordering: this row and Plan rows 24, 25 and 27 all consume regenerated output, so they land in one commit after the source rows. A partial landing leaves `tools/generate_reference_table.py --check` failing, which is the intended gate (`AC-008`).

## Security considerations

- N/A: generated artifact.

## Rollback considerations

- N/A: revert the commit. Rolling the manifest back alone fails the drift check while the source rows are present.

## Validation plan

- `uv run python tools/generate_reference_table.py --check` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria

- The manifest contains neither removed class, lists `iter_events`, and `uv run python tools/generate_reference_table.py --check` exits 0.

## Out of Scope

- Editing the Memory docstrings and curated pages; the design-reconcile Plan (memory design reconcile) owns those.
- The manifest and generated reference for the Agent domain (Plan rows 25, 27).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the owner regeneration command after the Memory source rows land | Completed | 20261210-101902 | 20261210-101902 | regenerated with --manifests --type memory (10 manifest lines, 2 rendered lines removed); 3b correction: the tool records classes and module-level functions only, so no iter_events entry or knn_search signature can appear; confirmation criterion is the absence of the two class entries |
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
- **Related target files**: `registry/manifests/memory_api.yaml`
