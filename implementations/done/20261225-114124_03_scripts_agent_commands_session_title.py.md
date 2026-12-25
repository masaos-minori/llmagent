## Goal
Title generation is skipped for a titled session and the fallback never replaces a title (REQ-001 to REQ-003).

## Scope
**Release unit**: conditional-title

## Assumptions
- A failing title read skips generation (Plan D-4).

## Design decisions
- Read before setting the pending flag, so a skipped run leaves no state.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/commands/session_title.py`
### Procedure
1. Use the shared placeholder constant in `_fallback_title`.
2. In `generate`, return early when no title is needed or the read fails.
3. Write the fallback through the conditional method.
### Method
On `sqlite3.Error` from the read, log a warning with the error class and return. A refused fallback write logs at info and emits no audit record.
### Details
Keep the guard around the fallback write.

### Companion test files
- `tests/agent/commands/test_agent_cmd_session.py`
  - Procedure: assert the new method in the title-generation tests and give the fake session the two new methods.
  - Validation: `uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/commands/test_agent_cmd_session.py -q`.

## Completion criteria
- Updated tests pass.

## Out of Scope
Service writes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114905 | 20261225-114905 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114905 | 20261225-114905 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114905 | 20261225-114905 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114905 | 20261225-114905 |  |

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
- **Related target files**: `scripts/agent/commands/session_title.py`, `tests/agent/commands/test_agent_cmd_session.py`
