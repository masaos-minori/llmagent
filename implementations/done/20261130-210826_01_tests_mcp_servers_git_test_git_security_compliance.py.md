## Goal

Give the live `POST /v1/call_tool` path its first protected-HEAD cases for `git_add` and `git_commit` (REQ-003, the HEAD-destination decision), so ADR-012 and the ADR Invariant Matrix row have a live-path node id to cite. Two denial cases and one allowed case in `TestLiveCallToolAuthorization` (`:1033`).

## Scope
**Release unit**: N/A: not part of a release unit; Phase 1 is outside the Plan's unit (Phases 2 and 3)

Plan row 1, Phase 1. This document runs first: procedures 03 and 05 cite the node ids it creates.

## Assumptions
- `GitService` holds the protected list as an instance attribute set at construction (`git_service.py:105`), so the case must set `git_server._service._protected_branches` in place as well as `git_server._cfg.protected_branches`.
- The class's `mock_repo_state_snapshot` fixtures cannot be reused: their `verify_authorization` returns a canned value, so the destination rule would not execute. Run against a real repository under `tmp_path`.
- Stage 3 runs before Stage 5 (`write_protection_pipeline.py:164-186`), so the denial cases keep the worktree dirty on purpose; asserting the message names the HEAD branch as the destination is what attributes the denial to Stage 3.
- Allowed case: `dry_run=True` keeps Stage 5 out of the way, since a worktree that `git_add` can act on is dirty by definition, so Stage 3 is the only deciding stage. This is this document's answer to UNK-02; no separate dry-run case is added.
- `tests/mcp_servers/git/` is outside `check_test_taxonomy.py` scan scope (no `pytestmark`, no baseline entry), so the new cases carry no classification action.

### Verification record (2026-12-01, HEAD `3f637170d`)

- Re-verified at HEAD: `git_service.py:105` sets `self._protected_branches`; `write_protection_pipeline.py:164-186` is the
  pipeline body, with the Stage 3 call starting at `:172` and Stage 5 at `:185` (Stage 5 runs after Stage 3 per the
  ordering comment at `:144-145`); `repository_state.py:162` produces the denial text
  `f"[DENIED] {destination!r} is a protected branch"`; `TestLiveCallToolAuthorization` at `:1033`,
  `TestNewlyReachableToolsViaHTTP` at `:1883` with `repo_dir`/`enabled` at `:1900-1944`. No correction.
- `check_test_taxonomy.py` reports no findings at HEAD and its classified areas are `tests/agent` and `tests/shared`
  (docstring `:16-17`), so the claim that `tests/mcp_servers/git` is outside scan scope holds; no baseline entry names
  either file.
- Executed 2026-12-01: the two cases were added at `:1643-1706` and `:1710-1772` inside `TestLiveCallToolAuthorization`,
  parametrized over `(tool_name, extra_args)` for `git_add`/`git_commit`, using the class's `client` fixture and a real
  repository under `tmp_path` with a repository-local author so the initial commit succeeds. The file is 2628 lines;
  the focused run reports 78 passed, `-k "protected"` 19 passed, `ruff format --check` and `ruff check` clean, and
  `mypy` reports the 10 pre-existing errors only (`:95`-`:425`, none in the new range).

## Design decisions
- Parametrize over the two tool names inside the existing class rather than adding a class, keeping the class's shape and the `-k "protected"` selection the Plan's Validation plan uses.
- Assert the denial text, not only the error flag, so a Stage 5 dirty-worktree denial cannot satisfy the assertion.

## Alternatives considered
- A new class in the same file: rejected, the coverage gap is in the tool-call path `TestLiveCallToolAuthorization` already owns.
- `tests/mcp_servers/git/test_git_service_dispatch.py`: rejected per the Plan, that suite exercises the dispatch level, not the tool-call path.

## Implementation
### Target file
`tests/mcp_servers/git/test_git_security_compliance.py`

### Procedure
- Add `test_add_and_commit_denied_against_protected_head (new)` and `test_non_protected_head_allowed_for_add_and_commit (new)` to `TestLiveCallToolAuthorization`, parametrized over `(tool_name, extra_args)` for `git_add` (`paths`) and `git_commit` (`message`).
- Keep the class's `@pytest.mark.asyncio` + `async def` shape and the per-request `x-idempotency-key` header.

### Method
- Initialize a repository under `tmp_path` with one committed file, so `active_branch` is the protected name; then write an uncommitted change so `is_dirty` is true for the denial cases.
- Set `read_only` to false, point `allowed_repo_paths` and the service's `_allowed_repo_paths` at the test repository, and set `protected_branches` to the HEAD branch on both `git_server._cfg` and `git_server._service`; restore every value in a `finally`, as the existing protected cases do.
- POST `/v1/call_tool` and assert status 200, `is_error` true, and that the result contains `[DENIED]` and `is a protected branch` with the HEAD branch named as the destination.
- Allowed case: move HEAD to a non-protected branch through the test repository, keep the same protected configuration, send the call with `dry_run=True`, and assert the result is not a Stage 3 denial.

### Details
- Node ids the ADR and the index row cite: `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_add_and_commit_denied_against_protected_head` (new) and the allowed case.
- The `repo_dir`/`enabled` pattern of `TestNewlyReachableToolsViaHTTP` (`:1900-1944`) is the model for snapshot-and-restore, but that fixture sets `protected_branches=[]`, so the new cases set their own values rather than sharing the fixture.
- `check_mock_patch_targets.py` does not apply: no `patch` call is added.

## Compatibility considerations
Existing assertions in the class are unchanged; the new names contain `protected`, so the Plan's `-k "protected"` selection still reaches them.

## Security considerations
This is coverage for an existing safety check, not a change to it: the cases must deny through the real pipeline stage, not through a mocked return value.

## Rollback considerations
N/A: revert the commit — test-only change, no production import.

## Validation plan
- Focused run first: `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py`, then the Plan's selection `uv run pytest tests/mcp_servers/git/test_git_security_compliance.py -k "protected"`.
- Then the `rules/toolchain.md` sequence for the whole change; `ruff` and the CI `mypy` invocation apply, and this test directory is type-checked only when passed to `mypy` explicitly.

## Completion criteria
Both denial cases pass and their assertion is satisfied by the Stage 3 message, the allowed case passes, and the two node ids exist as the strings procedures 03 and 05 cite. If passing them required a change under `scripts/`, that is an additional target file discovery, not something this document may do.

## Out of Scope
No production code change; no edit to `TestNewlyReachableToolsViaHTTP`; no new test file; no docstring change in `tests/mcp_servers/git/test_repository_state.py` (procedure 02); no additional `dry_run` case beyond the allowed case described above.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the two parametrized cases to `TestLiveCallToolAuthorization` | Completed | — | — |  |
| 2 | Run the focused file and the `-k "protected"` selection | Completed | — | — | 78 passed focused run, 19 passed -k protected (both new cases selected) |
| 3 | Run the `rules/toolchain.md` sequence for the whole change | Completed | — | — | gates green; mypy reports only the 10 pre-existing errors in this file, none in the new range |
| 4 | Hand the created node ids to procedures 03 and 05 | Completed | — | — | node ids handed to procedures 03 (ADR Invariant Matrix row) and 05 (index row): the denial case at :1650 and the allowed case at :1717 |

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
- **Requirement ID**: `REQ-003` (live-path coverage for the HEAD-destination decision)
- **Source issue**: `issues/20261130-092947_adrr018_mcp005-head-protection-scope.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261130-184047_adrr018_mcp005-head-protection-scope.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261130-210826
- **Related target files**: `tests/mcp_servers/git/test_git_security_compliance.py`
