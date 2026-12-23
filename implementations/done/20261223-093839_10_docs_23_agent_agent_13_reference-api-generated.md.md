## Goal
- The generated API reference gains the new public gate function by regeneration (REQ-005 the generated reference and manifest name the new enforcement point).

## Scope
**Release unit**: N/A: not part of a release unit
- In-Scope: the regenerated block.
- Out-of-Scope: hand-editing the page.

## Assumptions
- The generator rebuilds the generated block, so overlaps with other Plans' reference rows are compatible (Plan Assumptions).

## Design decisions
- Regenerate only; never hand-edit a generated page (REQ-005).

## Alternatives considered
- N/A: the page is generator-owned.

## Implementation
### Target file
`docs/23_agent/agent_13_reference-api-generated.md`

### Procedure
1. After documents 01 and 02 land, run `uv run python tools/generate_reference_table.py --manifests` (it regenerates this page from the manifest) and commit the resulting diff.

### Method
- Generator run; verify the diff adds the gate entry near the runner entry and touches nothing else.

### Details
- No hand-written document names the runner as the enforcement point (Plan Documentation Impact), so no prose page changes here.

## Compatibility considerations
- N/A: generated output.

## Security considerations
- N/A: generated output.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/generate_reference_table.py --check`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The page lists the new public function from the gate module and the reference check passes (Plan AC-5).

## Out of Scope
- Reference rows of other Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Regenerate the reference after the code documents land | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |
| 2 | Run the reference and documentation checkers (`rules/tool-gates.md`) | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |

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
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261223-002439_replref005_context-budget-gate-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015413_replref005_context-budget-gate-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093839
- **Related target files**: `docs/23_agent/agent_13_reference-api-generated.md`
