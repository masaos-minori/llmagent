## Goal
Regression tests for title preservation (REQ-001 to REQ-003).

## Scope
**Release unit**: conditional-title

## Assumptions
- The session database is in memory and the LLM is stubbed.

## Design decisions
- Drive the real `SessionTitleGen`, service and `AgentSession`.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`tests/agent/test_session_title_preservation.py` (new)
### Procedure
1. Build a real session over an in-memory database.
2. Add one case per branch.
### Method
Titled session (no LLM call), rename during generation for the generated and the fallback write, NULL and placeholder titles, failing title read.
### Details
Cite the archived issue as the requirement source.

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_session_title_preservation.py -q`.

## Completion criteria
- All cases pass with the change; the preservation cases fail without it.

## Out of Scope
Repository-level cases.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114921 | 20261225-114921 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114921 | 20261225-114921 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114921 | 20261225-114921 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114921 | 20261225-114921 |  |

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
- **Requirement ID**: REQ-001, REQ-002, REQ-003
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091909_sess002_session-title-overwrite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-114124
- **Related target files**: `tests/agent/test_session_title_preservation.py`
