## Goal
Modify the session-transition and restore paragraphs: the extraction position is a stored row, excluded on load.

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
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
### Procedure
1. Modify the session-transition and restore paragraphs: the extraction position is a stored row, excluded on load.
### Method
They describe a marker without saying it is lost at exit and list only summary and state rows.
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
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-124607 | 20261225-124607 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-124607 | 20261225-124607 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-124607 | 20261225-124607 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-124607 | 20261225-124607 |  |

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
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
