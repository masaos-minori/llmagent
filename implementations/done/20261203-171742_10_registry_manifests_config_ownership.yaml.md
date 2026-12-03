## Goal

Refresh the generated config-ownership manifest so it carries a row for each registered capacity field (REQ-003 generated artifact).

## Scope
**Release unit**: N/A: not part of a release unit

- Only `registry/manifests/config_ownership.yaml`, and only through the generator.

## Assumptions
- The manifest is generated from `scripts/agent/services/config_field_registry.py` (Plan row 5); rows appear only after that row lands.

## Design decisions
- N/A: generated artifact; no design choice beyond running the generator.

## Alternatives considered
- Hand-editing the manifest — rejected: the file is a generated artifact and the docs guard compares it with its source.

## Implementation
### Target file
`registry/manifests/config_ownership.yaml`
### Procedure
- Run `uv run python tools/generate_reference_table.py --check` after the registry entries exist.
### Method
- N/A: no manual edit; the generator writes the rows.
### Details
- No test pins the manifest size, so new rows cannot break a pinned count.

## Compatibility considerations
- The docs guard consumes the manifest; regenerate it in the same commit as the registry change.

## Security considerations
- N/A: no runtime behavior.

## Rollback considerations
- Revert the commit, then regenerate.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run pytest tests/tools/test_generate_reference_table.py`

## Completion criteria
- The manifest is current against the registry and shows the capacity fields with their section path and reload flag (AC-2).

## Out of Scope
- The registry entries themselves.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest with the generator | Completed | 2026-12-03 | 2026-12-03 | generator run wrote the manifest; 12 capacity rows with hot_reloadable true. |
| 2 | Run the generator check and the test named in the Validation plan | Completed | 2026-12-03 | 2026-12-03 | --check passes and tests/tools/test_generate_reference_table.py reports 33 passed; the claim that no test pins the manifest size holds (that test reads a fixture). |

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
- **Requirement ID**: `REQ-003` (the registered fields appear in the generated manifest)
- **Source issue**: `issues/20261127-085934_amem006_sqlite-capacity-policies.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261203-155954_amem006_sqlite-capacity-policies.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261203-171742
- **Related target files**: `registry/manifests/config_ownership.yaml`
