## Goal

Regenerate the Agent API manifest so it no longer lists the validator function this Plan deletes from `scripts/agent/services/config_validators.py`, keeping the manifest-vs-source half of the two-way drift check clean (`REQ-008`).

## Scope
**Release unit**: api-surface

One regenerated generated artifact: `registry/manifests/agent_api.yaml`.

## Assumptions

- Verified 20261210: `registry/manifests/agent_api.yaml` lines 1051-1055 are the entry for the validator: `file: scripts/agent/services/config_validators.py`, `kind: function`, `name: validate_memory_max_inject_semantic`, its signature, and its summary. The neighbouring entries list `validate_memory_recency_days` (summary at line 1050) and `validate_memory_max_inject_episodic` (from line 1056).
- Plan row 2 deletes `validate_memory_max_inject_semantic` from `scripts/agent/services/config_validators.py`, and no row of this Plan edits this manifest by hand.
- `tools/generate_reference_table.py --manifests` writes `registry/manifests/*.yaml` for every registered manifest and then re-renders the guarded doc blocks from the committed manifests. The `agent_subpackages` doc block, which `docs/23_agent/agent_14_reference-api-subpackages-generated.md` carries, renders from this manifest.
- This row was added to the frozen table as a fallout amendment on 2026-12-10, after `memc001` moved lines above it, so the line numbers above are the current post-amendment values rather than values from the freeze audit.

## Design decisions

- Regenerate through the owner tool only (`REQ-008`): the manifest is the intermediate source that `docs/23_agent/agent_14_reference-api-subpackages-generated.md` renders from, so a hand edit here propagates a stale claim into the documentation side of the same drift check.
- Run the regeneration after Plan rows 1 and 2 have landed and in the same Phase 6 commit as Plan row 25: the manifest and the documentation block that reads it are compared to each other by `--check`, so they must move together.

## Alternatives considered

- Delete lines 1051-1055 by hand and skip the regeneration: rejected, the pass also refreshes any other symbol Plan rows 1-5 changed in the Agent domain, and hand editing a generated artifact is what the row's responsibility statement forbids.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
- After Plan rows 1, 2, 3 and 4 have landed, run `uv run python tools/generate_reference_table.py --manifests` and commit the rewritten `registry/manifests/agent_api.yaml` as tool output.
- Confirm the regenerated manifest contains no `validate_memory_max_inject_semantic` entry, and inspect the rest of the diff for other symbols these rows changed in `scripts/agent/` (the `--manifests` pass rewrites every manifest, so an unrelated manifest may also change if another Plan's work is uncommitted).

### Method
- No manual edit of any line in the file.

### Details
- If the pass rewrites manifests outside this Plan's rows, commit only the manifests the Plan's rows authorize (`registry/manifests/agent_api.yaml` and `registry/manifests/memory_api.yaml`); an unrelated manifest change means another Plan's source change is uncommitted, which is a signal to check the working tree rather than to widen the commit.

## Compatibility considerations

- Phase 6 ordering: Plan row 25 (`docs/23_agent/agent_14_reference-api-subpackages-generated.md`) renders from this file, so this row runs first and both land in the same commit. `--check` is the gate that reports it (`AC-008`).

## Security considerations

- N/A: generated artifact.

## Rollback considerations

- N/A: revert the commit together with Plan row 25.

## Validation plan

- `uv run python tools/generate_reference_table.py --check` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria

- `rg -n "validate_memory_max_inject_semantic" registry/manifests/agent_api.yaml` returns nothing, and `uv run python tools/generate_reference_table.py --check` exits 0.

## Out of Scope

- `scripts/agent/services/config_validators.py` itself, which Plan row 2 owns.
- Any edit to `scripts/agent/production_config_validator.py`, which is not a row of the frozen table.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the owner regeneration command after the config source rows land | Pending | — | — | requires Plan rows 1-4 |
| 2 | Run the validation sequence (`rules/toolchain.md`) and the reference check | Pending | — | — | `generate_reference_table.py --check` |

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
- **Requirement ID**: `REQ-008` (the manifest-vs-source half of the two-way drift check fails while this manifest lists the deleted validator); `REQ-001` (the deleted field and validator this manifest still names)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `registry/manifests/agent_api.yaml`
