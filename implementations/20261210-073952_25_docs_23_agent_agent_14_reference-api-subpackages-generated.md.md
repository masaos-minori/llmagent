## Goal

Regenerate the Agent subpackage class and function reference so it no longer lists the deleted `validate_memory_max_inject_semantic` validator (`REQ-008`; `AC-008`).

## Scope
**Release unit**: api-surface

One regenerated generated document: the guarded block of `docs/23_agent/agent_14_reference-api-subpackages-generated.md`.

## Assumptions

- Verified 20261210: the generated block spans the guard comments at line 36 (`<!-- AUTO-GENERATED: generate_reference_table.py agent-subpackages-class-function-reference -->`) and line 309 (`<!-- END AUTO-GENERATED -->`), and line 126 lists `validate_memory_max_inject_semantic` with its signature and summary.
- `tools/generate_reference_table.py` renders the `agent_subpackages` block from `registry/manifests/agent_api.yaml` (the tool's manifest-source mapping), so this document follows Plan row 27 and is refreshed by the same `--manifests` pass; the tool's own header states "Do not hand-edit between the guard comments".
- The validator function itself is deleted by Plan row 2 from `scripts/agent/services/config_validators.py`.

## Design decisions

- Regenerate only (`REQ-008`): the block is tool output derived from the Agent manifest, so a hand edit here would disagree with the manifest the next time the tool runs.
- Land this row together with Plan row 27 in one Phase 6 commit: the doc-vs-manifest half of `--check` compares this file with the committed manifest, so regenerating the manifest without re-rendering this block fails the gate.

## Alternatives considered

- Hand-delete line 126: rejected, the guard contract forbids it and the drift check would still report a mismatch against the manifest.

## Implementation
### Target file
`docs/23_agent/agent_14_reference-api-subpackages-generated.md`

### Procedure
- After Plan rows 1 and 2 have landed and Plan row 27 has regenerated `registry/manifests/agent_api.yaml`, run `uv run python tools/generate_reference_table.py --manifests` and commit the re-rendered guarded block.
- Confirm the rendered block contains no `validate_memory_max_inject_semantic` row and keeps the neighbouring `validate_memory_max_inject_episodic` and `validate_memory_recency_days` rows.

### Method
- No edit outside the guard comments.

### Details
- The block enumerates `scripts/agent/` subpackage symbols (`workflow/`, `services/`, `commands/`, `shared/`); the validator lives in `services/`, which is why its removal shows up here rather than in the top-level Agent reference.

## Compatibility considerations

- The embedding-dimension-pins Plan regenerates the same document for its own config rows. Both regenerate from live sources, so the passes are idempotent and no content conflict arises; only the last-touching commit differs.

## Security considerations

- N/A: generated documentation.

## Rollback considerations

- N/A: revert the commit together with Plan row 27.

## Validation plan

- `uv run python tools/generate_reference_table.py --check` exits 0.
- `uv run python tools/run_validation_gates.py` exits 0.

## Completion criteria

- The guarded block contains no `validate_memory_max_inject_semantic` row, and `uv run python tools/generate_reference_table.py --check` exits 0.

## Out of Scope

- The hand-written Agent configuration key table (`docs/23_agent/agent_08_01_configuration-loading-agent-config.md`, Plan row 26).
- `scripts/agent/services/config_validators.py` itself, which Plan row 2 deletes the validator from.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Run the owner regeneration command after the Agent manifest row lands | Pending | — | — | requires Plan row 27 |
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
- **Requirement ID**: `REQ-008` (regenerate the manifest and generated references through the owner tool)
- **Source issue**: issues/20261207-160240_memc002_memory-contract-embedding-dedup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261208-105902_memc002_memory-contract-embedding-dedup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261210-073952
- **Related target files**: `docs/23_agent/agent_14_reference-api-subpackages-generated.md`
