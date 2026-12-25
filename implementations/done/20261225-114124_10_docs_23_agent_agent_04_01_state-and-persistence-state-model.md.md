## Goal
The page states when a title is generated (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the title-generation section.
- Out of scope: other sections.

## Assumptions
- No other page describes title generation.

## Design decisions
- State the rule before the fallback table.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
### Procedure
1. Add the rule.
2. Adjust the fallback table rows.
### Method
A title is generated only for a session without one (NULL, empty or the placeholder); the automatic write never replaces a title.
### Details
No new section.

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run python tools/run_validation_gates.py`.

## Completion criteria
- The gates pass.

## Out of Scope
Code and tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114926 | 20261225-114926 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114926 | 20261225-114926 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114926 | 20261225-114926 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114926 | 20261225-114926 |  |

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
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091909_sess002_session-title-overwrite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-114124
- **Related target files**: `docs/23_agent/agent_04_01_state-and-persistence-state-model.md`
