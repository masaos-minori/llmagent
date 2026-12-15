## Goal
Delete the two `get_process_snapshot` delegation tests of the router classes (`REQ-004`); the typed delegation tests stay.

## Scope
**Release unit**: N/A: not part of a release unit

In scope: `test_get_process_snapshot_delegates` in both router test classes. Not in scope: any other test.

## Assumptions
- The typed delegation tests `test_get_process_info_delegates` (two classes) already cover the surviving accessor (Plan Step 3).
- This file is named by two code rows' `Related Tests`, so it is not a companion and gets its own document.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans and on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Delete rather than migrate: the dict delegation has no replacement.

## Alternatives considered
Migrating the tests to the typed accessor was rejected: duplicates the existing typed tests.

## Implementation
### Target file
`tests/agent/test_lifecycle.py`

### Procedure
1. Delete the two tests that call `mgr.get_process_snapshot("s")`. 2. Run the file.

### Method
Delete the two methods named `test_get_process_snapshot_delegates` and nothing else; keep helper fixtures used by the typed tests.

### Details
`rg -n "get_process_snapshot" tests/agent/test_lifecycle.py` returns no match afterwards; `test_get_process_info_delegates` still passes.

## Compatibility considerations
N/A: tests only.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py`
- `uv run ruff check tests/agent/test_lifecycle.py`

## Completion criteria
- No `get_process_snapshot` reference remains in the file (`REQ-004`).
- The file passes with the typed delegation tests intact.

## Out of Scope
- The redundant cast, the `cfg` parameter, and the uninterpreted probe in `mcp_status.py` (separate Plans).
- `ProcessInfoSnapshot` field set (including making `termination_outcome` an enum).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two dict delegation tests | Completed | — | — | verified against HEAD before editing: the two dict delegation tests were at tests/agent/test_lifecycle.py:1554-1561 (TestSubprocessManagerGuardAndDelegation) and :1690-1695 (TestRouterObservabilityDelegation), matching the plan evidence. Both deleted, nothing else touched; the typed delegation tests at :1630 and :1697 and the helper fixtures they use were kept. Completion scan: rg get_process_snapshot over the file returns no match. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | validation green: tests/agent/test_lifecycle.py 89 passed, ruff clean, ruff format check pass. Full filtered suite confirmation: 19,756 passed, 1 skipped, no flaky occurrence. Node count grew by 14 relative to the previous run because the rebase before the previous push absorbed remote commits adding the memory-wiring nodes; the two deleted nodes account for the rest (19,745 - 2 + 14 = 19,757 testcases in the junit report). |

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
- **Requirement ID**: `REQ-004` (remove dict-accessor tests)
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095035_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101148
- **Related target files**: `tests/agent/test_lifecycle.py`
