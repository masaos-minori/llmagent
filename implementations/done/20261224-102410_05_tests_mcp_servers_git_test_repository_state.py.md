## Goal
Prove the per-tool rule on a real repository (`REQ-002`, `REQ-003`).

## Scope
**Release unit**: N/A: not part of a release unit
- `TestVerifyPreconditionsDryRunAndDetachedHead` and a new real-repository pipeline class.

## Assumptions
- Fixtures `dirty_repo`, `detached_repo`, `working_repo` exist (lines 51 and 340-345).

- The owner decision (UNK-01) is taken as the recommended option by the user's instruction on 2026-12-24 to proceed with the recommendation; no approval text is written, the ADR carries a pending bullet tied to the new ledger entry.
- Implement documents 01 and 02 first (docs only); run the rewritten compliance test only after documents 03 and 04 are done.

## Design decisions
- Unit tests next to the existing precondition tests; pipeline tests use the real `WriteProtectionPipeline(state)` as at line 315.

## Alternatives considered
- Per-tool strategy objects, or a `tool_name` parameter on the state: rejected in the Plan Design (over-engineered; the state is a snapshot).

## Implementation
### Target file
`tests/mcp_servers/git/test_repository_state.py`

### Procedure
- Add `test_dirty_worktree_ignore_dirty_is_allowed` (new) and `test_ignore_dirty_still_rejects_detached_head` (new) to `TestVerifyPreconditionsDryRunAndDetachedHead`.
- Add class `TestStage5PerToolDirtyGuard` (new) with a parametrized test over `git_add`, `git_commit` (not rejected at Stage 5 on a dirty repo) and `git_checkout`, `git_pull` (rejected with `dirty_worktree_denied`); add `test_git_push_on_dirty_tree_stage5` (new) documenting that `git_push` is not dirty-guarded (UNK-02).

### Method
- Reuse `dirty_repo`; call the pipeline the way the nearby ordering test does, with Stage 3 satisfied by a non-protected branch.

### Details
- Assert on `Rejection.code`, never on message text.

## Compatibility considerations
- `verify_preconditions(dry_run, allow_detached_head)` stays valid: `ignore_dirty` is a keyword with default False, so existing two-argument callers and mocks are unaffected.

## Security considerations
- The dirty guard stays on for `git_checkout` and `git_pull`; Stage 3 (protected branch, destination) and the detached-HEAD guard are not touched.

## Rollback considerations
- Revert the commit; the ADR pending bullet and its ledger entry are removed together with it.

## Validation plan
- `uv run pytest tests/mcp_servers/git/test_repository_state.py -q`
- Revert `ignore_dirty` in the pipeline locally and confirm the add/commit cases fail, then restore.

## Completion criteria
- The new tests pass and fail when the pipeline stops passing the keyword.

## Out of Scope
- The compliance test file (document 01 companion).

- `git_push` behavior on a dirty tree beyond Stage 5 (UNK-02), the Stage 3 and Stage 7 rules, deployment of the git MCP server.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add or update tests per Validation plan | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261224-095250_adrrev002_git-dirty-guard-scope.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100104_adrrev002_git-dirty-guard-scope.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-102410
- **Related target files**: `tests/mcp_servers/git/test_repository_state.py`
