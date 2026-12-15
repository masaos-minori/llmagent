## Goal
Delete the two `get_process_snapshot` delegations of `_ServerLifecycleRouter` and `_SubprocessLifecycleManager` (`REQ-005`).

## Scope
**Release unit**: N/A: not part of a release unit

In scope: the two delegating methods. Not in scope: `get_process_info` and its delegations.

## Assumptions
- The delegations call `self._http_mgr.get_process_snapshot` and `self._subprocess_mgr.get_process_snapshot`, which no longer exist once the manager's accessor is deleted, so this row follows the manager row.
- Its delegation tests were deleted in the `tests/agent/test_lifecycle.py` document.
- Overlap on `scripts/agent/services/mcp_status.py` with the other mcprev Plans and on `scripts/agent/http_lifecycle.py` with the shared capability resolver Plan was judged compatible: disjoint hunks; land one at a time and re-read the import block.

## Design decisions
- Delete both methods and their one-line docstrings; leave the typed delegations.

## Alternatives considered
N/A: no alternative beyond keeping a dead delegation.

## Implementation
### Target file
`scripts/agent/lifecycle_router.py`

### Procedure
1. Delete `get_process_snapshot` in `_SubprocessLifecycleManager` and `_ServerLifecycleRouter`. 2. Run the lifecycle tests.

### Method
Only the two methods change. `ProcessInfoSnapshot` stays imported for the typed delegations.

### Details
`rg -n "get_process_snapshot" scripts tests registry docs` must return no match after this row.

## Compatibility considerations
N/A: no remaining caller.

## Security considerations
N/A: no input handling, authentication, or secret changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py`
- `uv run mypy scripts/agent`, `uv run ruff check scripts/agent`
- `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/check_module_size.py`
- `uv run pytest tests/agent`

## Completion criteria
- `rg -n "get_process_snapshot" scripts tests registry docs` returns no match (`REQ-005`).
- All validation commands pass.

## Out of Scope
- The redundant cast, the `cfg` parameter, and the uninterpreted probe in `mcp_status.py` (separate Plans).
- `ProcessInfoSnapshot` field set (including making `termination_outcome` an enum).
- Deployment: a hand-off to `skills/deploy/SKILL.md` after commit and push, the user's decision.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the two delegations in `scripts/agent/lifecycle_router.py` | Completed | — | — | verified against HEAD before editing: the two delegations were at scripts/agent/lifecycle_router.py:143-145 (_ServerLifecycleRouter, calls the http manager) and :390-392 (_SubprocessLifecycleManager), matching the plan evidence. Both deleted with their one-line docstrings; the typed delegations and the ProcessInfoSnapshot import were left. Assumption confirmed at HEAD, the tests that called these methods were already removed by procedure 06. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | validation green: test_lifecycle + the two http lifecycle test files 174 passed, tests/agent 5747 passed, mypy scripts/agent clean (173 source files; the 2 errors reported after row 7 alone, at the http delegation line, disappeared with this row), ruff clean over scripts/agent tests/agent, lint-imports 10 contracts kept, check_module_size all under 32768 B, generate_reference_table --check no drift. Completion scan: rg get_process_snapshot over scripts tests registry docs returns no match, the cycle-level REQ-005 criterion holds. Full filtered suite confirmation run for rows 7-8: 19,754 passed, 1 skipped, no flaky occurrence. Finding, the one-commit-per-procedure rule could not hold for this row: the pre-commit mypy hook stashes unstaged changes, so a commit of row 7 alone failed with the 2 errors at scripts/agent/lifecycle_router.py:145 (the router still delegated to the deleted accessor). Rows 7 and 8 are one deletion sequence, so they were committed together in a single commit that names both rows, and the memo3 rows were still removed in the listed order. Work order and step statuses are unchanged. |
| 3 | Update documentation: N/A | N/A | — | — | confirmed nothing to update: the completion scan over docs and registry is clean at HEAD, so no document or manifest named the router dict delegation. |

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
- **Requirement ID**: `REQ-005` (delete the router delegations)
- **Source issue**: issues/20261214-141008_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261215-095035_mcprev008_drop-defensive-lifecycle-getattr.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261215-101148
- **Related target files**: `scripts/agent/lifecycle_router.py`
