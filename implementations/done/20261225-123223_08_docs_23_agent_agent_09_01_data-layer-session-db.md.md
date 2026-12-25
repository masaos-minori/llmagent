## Goal
Modify: state that `messages` also holds the memory position rows.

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
`docs/23_agent/agent_09_01_data-layer-session-db.md`
### Procedure
1. Modify: state that `messages` also holds the memory position rows.
### Method
The Issue requires the data-layer page to describe the stored value.
### Details
- `REQ-005`: the session data-layer and memory documentation MUST describe the stored position and the one-time catch-up for older sessions.

## Compatibility considerations
See the source Plan's Design; no database schema change.

## Security considerations
See the source Plan's Risks.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py --base HEAD`.

## Completion criteria
- `REQ-005` / `AC-5` satisfied.

## Out of Scope
Everything listed as Out-of-Scope in the source Plan.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124616 | 20261225-124616 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124616 | 20261225-124616 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124616 | 20261225-124616 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124616 | 20261225-124616 |  |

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
- **Source issue**: issues/20261224-211822_ltm010_memory-extraction-position-persistence.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-094242_ltm010_memory-extraction-position-persistence.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-123223
- **Related target files**: `docs/23_agent/agent_09_01_data-layer-session-db.md`
