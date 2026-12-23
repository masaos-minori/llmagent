## Goal
The state model states which commands are accepted while degraded (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`.
- Out of scope: Other paragraphs.

## Assumptions
- The generation-derived behavior of rows 1 and 4 is implemented first.
- Plan order: this Plan runs first; sessref002, sessref003 and sessref004 follow and edit the same session module, state-model document, and tests.

## Design decisions
- Edit the degraded-session paragraph only.

## Alternatives considered
N/A: the Plan Design fixed the approach.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`

### Procedure
State that a degraded session accepts exactly `/session load <id>` and `/clear new`, refuses every other line, and that a successful transition (including loading the same id) starts a non-degraded session while a failed one leaves the previous session degraded.

### Method
`Edit` of documentation text.

### Details
Paragraph: `A session whose compensation failed is marked degraded.`

## Compatibility considerations
N/A: documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-5`: the state model names the accepted commands and the documentation gates pass.

## Out of Scope
- Other paragraphs.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-113649 | 20261223-113649 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-113649 | 20261223-113649 | Implemented; gates and tests/agent pass |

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
- **Source issue**: issues/20261223-003100_sessref001_degraded-flag-transition.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-014541_sessref001_degraded-flag-transition.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-113409
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
