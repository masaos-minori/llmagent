## Goal
The workflow page states that a persistence failure is terminal (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the status table and the retry description.
- Out of scope: other pages.

## Assumptions
- The page is the only one describing the retry rules.

## Design decisions
- State the rule where the retry rules and task statuses already are.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
### Procedure
1. Add the terminal rule to the Retry Mechanism list.
2. Correct the status table rows for a persistence failure.
### Method
An execute-stage persistence failure leaves the task `failed`; a turn-entry one leaves it `halted` and the turn reports the persistence failure, not `workflow_halted`.
### Details
Edit the two rows and add one bullet; no new section.

## Compatibility considerations
N/A: no signature, schema or setting changes.

## Security considerations
N/A: no new input or trust boundary.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py`.

## Completion criteria
- The page matches the implemented behaviour and the gates pass.

## Out of Scope
Code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-104844 | 20261225-104844 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-104844 | 20261225-104844 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-104844 | 20261225-104844 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-104844 | 20261225-104844 |  |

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
- **Source issue**: issues/20261224-211806_sess001_persistence-failure-stage-retry.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091615_sess001_persistence-failure-stage-retry.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-102333
- **Related target files**: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`
