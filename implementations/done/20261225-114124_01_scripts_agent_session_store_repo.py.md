## Goal
The session store can tell whether a title is needed and write one only when it is (REQ-002, REQ-003).

## Scope
**Release unit**: conditional-title

## Assumptions
- A missing session row needs no title.

## Design decisions
- One conditional UPDATE, so a concurrent rename wins without a lock.

## Alternatives considered
N/A: decided in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/session_store_repo.py`
### Procedure
1. Add the placeholder constant.
2. Add the read and the conditional write beside `set_title`.
### Method
`UNTITLED_SESSION_PLACEHOLDER` (new); `needs_title(session_id) -> bool` (new); `set_title_if_untitled(session_id, title) -> bool` (new) with `WHERE session_id = ? AND (title IS NULL OR title = '' OR title = ?)`, true when one row changed.
### Details
The new write truncates to the same cap as `set_title`.

### Companion test files
- `tests/agent/test_session_store_repo.py`
  - Procedure: add cases for NULL, empty, placeholder, real title and missing session.
  - Validation: `uv run pytest tests/agent/test_session_store_repo.py -q`

## Compatibility considerations
N/A: `set_title` and every existing signature are unchanged; no schema change.

## Security considerations
N/A: no new input; titles are bound as SQL parameters and never logged.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/agent/test_session_store_repo.py -q`.

## Completion criteria
- The five cases pass.

## Out of Scope
Facade and callers.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261225-114855 | 20261225-114855 |  |
| 2 | Add or update tests per Validation plan | Completed | 20261225-114855 | 20261225-114855 |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261225-114855 | 20261225-114855 |  |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | Completed | 20261225-114855 | 20261225-114855 |  |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261224-211807_sess002_session-title-overwrite.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261225-091909_sess002_session-title-overwrite.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261225-114124
- **Related target files**: `scripts/agent/session_store_repo.py`, `tests/agent/test_session_store_repo.py`
