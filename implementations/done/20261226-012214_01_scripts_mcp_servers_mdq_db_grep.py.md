# Implementation: scripts/mcp_servers/mdq/db_grep.py

Source plan: `plans/20261226-012207_mdqgrep001_bound-grep-docs-regex.md`

## Goal
`REQ-001`, `REQ-002`: run matching in a killable forked worker.

## Scope
**In:**
- Run matching in a killable forked worker.

**Out:**
- `search_docs` cancellation and grep regex semantics.

**Release unit**: N/A: not part of a release unit

## Assumptions
1. The Plan's recommended owner decisions apply.

## Design decisions
- Owner decision (recommended option): a forked worker process, not an RE2 engine, so the `re` semantics stay and no dependency is added; fork also works in the compiled binary, where `sys.executable -m` does not.

## Alternatives considered
N/A: small row.

## Implementation

### Target file
`scripts/mcp_servers/mdq/db_grep.py`

### Procedure
1. Run matching in a killable forked worker.

### Method
Edit in place.

### Details
Parent reads the rows and closes the connection; the child only matches, sends its result through a pipe, resets signal handlers, and arms `signal.alarm` so an orphan cannot run forever.

### Companion test files
- `tests/mcp_servers/mdq/test_mdq_grep_timeout.py` (new)
  - Procedure: add the failing tests first.
  - Validation: `uv run pytest tests/mcp_servers/mdq -q -n logical`.

## Compatibility considerations
N/A: small row.

## Security considerations
N/A: small row.

## Rollback considerations
N/A: revert the commit.

## Validation plan
| Check | Command | Expected |
|---|---|---|
| Change | `uv run pytest tests/mcp_servers/mdq -q -n logical` | pass |

## Completion criteria
- The Plan's Acceptance Criteria for `REQ-001`, `REQ-002` hold.

## Out of Scope
- `search_docs` cancellation and grep regex semantics.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Make the change | Completed |  |  |  |
| 2 | Add or update tests | Completed |  |  |  |
| 3 | Validate | Completed |  |  |  |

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
- **Source issue**: issues/20261226-010724_mdqgrep001_bound-grep-docs-regex.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261226-012207_mdqgrep001_bound-grep-docs-regex.md
- **Source implementation procedure**: N/A: this document is the procedure
- **Generated at**: 20261226-012214
- **Related target files**: `scripts/mcp_servers/mdq/db_grep.py`, `tests/mcp_servers/mdq/test_mdq_grep_timeout.py`
