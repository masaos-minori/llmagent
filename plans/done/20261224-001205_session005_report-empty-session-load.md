## Goal
- Report loading a session without messages with its own message.

## Priority
Medium

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `restore_session` raises `SessionNoMessagesError`, but `rg -n SessionNoMessagesError scripts` shows no handler; the load command catches only not-found and refused.

## Problem
The user sees a generic failure for an expected condition.

## Reason for Change
It is a defect found during the session review.

## Implementation Intent
Handle `SessionNoMessagesError` beside the other expected load errors.

## Requirements
- `REQ-001`: Loading an empty session prints the specific message and keeps the current session.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify: catch `SessionNoMessagesError` in `_load_session` and report it with `write_no_data`. | It currently reaches the generic command error handler. | REQ-001; AC-1 | restore_session raises it; no handler in scripts (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify: add a test for the empty-session load message. | The path is untested at the command level. | REQ-001; AC-1 | test_not_found_is_reported_as_no_data (checked in Step 2) | `tests/agent/commands/test_agent_cmd_session.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/services/session_transition.py` | Rollback keeps the current session. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): A test with the transition service raising `SessionNoMessagesError` sees its text reported as no data and no `[error]` line.

## Tests
- tests/agent/commands/test_agent_cmd_session.py

## Documentation Impact
None: the command documentation lists no error messages.

## Assumptions
- The `SessionNotFoundError` docstring that also mentions empty sessions stays unchanged to avoid regenerating reference files.
- The owner's `memo-issue.md` instruction of 2026-12-23 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/commands/cmd_session.py` | Modify | Low | N/A | N/A | rsynced |
| `tests/agent/commands/test_agent_cmd_session.py` | Modify | Low | N/A | N/A | rsynced |

## Design
`SessionTransitionService.load` already rolls back on any exception, so only the message changes.

## Implementation steps
1. **Phase 1: Handle and test**
   - [ ] Add the except clause and test. (REQ-001; `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed tests | Unit/Integration | uv run pytest tests/agent/commands/test_agent_cmd_session.py | all pass | Not run at plan time |
| repository | Full suite | uv run pytest | all pass | Not run at plan time |
| scripts and tests | Static | uv run ruff check scripts tests; uv run mypy; uv run lint-imports | no new findings | Not run at plan time |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The message could differ from the not-found wording → **Mitigation**: Reuse the exception text, which names the session id.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Handle and test | Completed | — | 20261224-013517 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-003554_01_scripts_agent_commands_cmd_session.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-234646_session005_report-empty-session-load.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-001205
- **Evidence revision**: dc7083ebf79fed6e91f145d7828402aabc59933a
- **Related target files**: `scripts/agent/commands/cmd_session.py`, `tests/agent/commands/test_agent_cmd_session.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/commands/cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |
| REQ-001 | Required Changes | `tests/agent/commands/test_agent_cmd_session.py` | 1 | AC-1 | `tests/agent/commands/test_agent_cmd_session.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-003554 -->
