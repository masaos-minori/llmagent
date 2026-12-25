## Goal
It cites the removed path (REQ-002).

## Scope
**Release unit**: merge-history-selection

## Assumptions
- No other writer changes this file during the cycle.

- The Plan evidence still matches the source.

## Design decisions
- Delete or move only; add no new behavior.

## Alternatives considered
N/A: confined internal change.

## Implementation
### Target file
`docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`
### Procedure
Fold the removed Implementation References entry into the `context_assembly.py` entry.
### Method
Direct edit.
### Details
N/A: stated in Procedure.

## Compatibility considerations
N/A: confined internal change.

## Security considerations
N/A: confined internal change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
Run `uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
The change in Procedure is in place and validation passes.

## Out of Scope
Other small modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Procedure | Completed | 20261225-174522 | 20261225-174522 | Implemented and validated |
| 2 | Run the validation sequence | Completed | 20261225-174522 | 20261225-174522 | Implemented and validated |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261225-164428_histmerge001_merge-history-selection-policy.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-173106_histmerge001_merge-history-selection-policy.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-173313
- **Related target files**: `docs/10_adr/adr_02_02_021_agent-context-assembly-and-reduction.md`
