## Goal
- The generated API reference loses the deleted class row by regeneration (REQ-003 the generated reference and manifest are regenerated).

## Scope
**Release unit**: removal
- In-Scope: the regenerated block.
- Out-of-Scope: hand-editing the page.

## Assumptions
- The generator rebuilds the generated block, so overlaps with other Plans' reference rows are compatible (Plan Assumptions).

## Design decisions
- Regenerate only; never hand-edit a generated page (REQ-003).

## Alternatives considered
- N/A: the page is generator-owned.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
1. After documents 01 and 06 land (same generator run as document 06: `uv run python tools/generate_reference_table.py --manifests` regenerates this page from the manifest) and commit the resulting diff.

### Method
- Generator run; verify the diff removes the `ErrorInjectionService` row and touches nothing else.

### Details
- No hand-written document names the class (Plan Documentation Impact lists only the regenerated reference and the ADR note), so no prose page changes here.

## Compatibility considerations
- N/A: generated output.

## Security considerations
- N/A: generated output.

## Rollback considerations
- N/A: revert with the release unit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The page no longer lists the deleted class and the reference check passes (Plan AC-3).

## Out of Scope
- Reference rows of other Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the reference after the deletion lands | Completed | 20261223-121321 | 20261223-121321 | Plan Phase 2, same run as document 06 |
| 2 | Run the reference and documentation checkers (`rules/tool-gates.md`) | Completed | 20261223-121321 | 20261223-121321 |  |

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
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
