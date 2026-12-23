## Goal
- The agent API manifest loses the deleted public class by regeneration (REQ-003 the generated reference and manifest are regenerated).

## Scope
**Release unit**: removal
- In-Scope: the regenerated manifest content.
- Out-of-Scope: hand-editing the manifest.

## Assumptions
- The generator rebuilds the whole file, so overlaps with other Plans' manifest rows are compatible (Plan Assumptions).

## Design decisions
- Regenerate only; never hand-edit a generated file (REQ-003).

## Alternatives considered
- N/A: the file is generator-owned.

## Implementation
### Target file
`registry/manifests/agent_api.yaml`

### Procedure
1. After documents 01, 04, and 05 land, run `uv run python tools/generate_reference_table.py --manifests` and commit the resulting diff.

### Method
- Generator run; verify the diff removes the `scripts/agent/error_injection_service.py` entry (and its class entry) and touches nothing else.

### Details
- Do not run this before document 01 lands: the generator reads current source, and while the file exists its entry stays.

## Compatibility considerations
- N/A: generated output.

## Security considerations
- N/A: generated output.

## Rollback considerations
- N/A: revert with the release unit (the manifest names the deleted file).

## Validation plan
- `uv run python tools/generate_reference_table.py --manifests --check`

## Completion criteria
- The manifest no longer lists the deleted module and the check passes (Plan AC-3).

## Out of Scope
- Manifest entries of other Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the manifest after the deletion lands | Completed | 20261223-121321 | 20261223-121321 | Plan Phase 2 |
| 2 | Run the reference check (`rules/tool-gates.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-002437_replref003_dead-error-injection-service.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015524_replref003_dead-error-injection-service.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093840
- **Related target files**: `registry/manifests/agent_api.yaml`
