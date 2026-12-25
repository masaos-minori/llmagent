## Goal
Modify the Episodic Memory rules: what is not stored, and that review findings are the one proposal-shaped exception.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: this file.
- Out of scope: see Out of Scope.

## Assumptions
- The source Plan is Frozen; its Assumptions apply.

## Design decisions
- Follow the Design section of the source Plan.

## Alternatives considered
N/A: decided in the source Plan.

## Implementation
### Target file
`docs/23_agent/agent_11_01_memory-overview-and-modes.md`
### Procedure
1. Modify the Episodic Memory rules: what is not stored, and that review findings are the one proposal-shaped exception.
### Method
It says only that assistant proposals are not persisted as durable rules.
### Details
- `REQ-006`: the documented persistence rules MUST match the implemented ones.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
- `REQ-006` / `AC-6` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-125139 | 20261225-125139 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-125139 | 20261225-125139 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-125139 | 20261225-125139 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-125139 | 20261225-125139 |  |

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
- **Requirement ID**: REQ-006
- **Source issue**: issues/20261224-211817_ltm005_memory-extraction-false-positives.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-095226_ltm005_memory-extraction-false-positives.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123317
- **Related target files**: `docs/23_agent/agent_11_01_memory-overview-and-modes.md`
