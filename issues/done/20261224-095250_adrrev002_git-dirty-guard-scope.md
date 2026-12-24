# Scope the Git MCP dirty-worktree guard per tool so git_add and git_commit can run

## Priority
High

## Summary
A non-dry-run `git_add` or `git_commit` through the Git MCP is rejected at Stage 5 whenever the worktree has any change. Replace the single shared dirty check with a per-tool precondition table.

## Background
- `RepositoryState.verify_preconditions` (Stage 5, shared by every write command) rejects `is_dirty` (computed with `repo.is_dirty(untracked_files=True)`) unless `dry_run`.
- ADR-012 DD-05 says "Without a dry_run, a Dirty Worktree is always rejected"; its title names only checkout and pull, but the body and implementation cover every write tool (`GitService._WRITE_TOOLS` = git_add, git_commit, git_checkout, git_pull, git_push).
- Experiment (this review, temporary repository outside the repo): `WriteProtectionPipeline(state).run(tool, op, protected_branches=["main"])` on a tree with one modified tracked file and one untracked file returned `ok: False`, `stage: Stage 5`, and the operation was never run, for both git_add and git_commit.
- The shell MCP allows only read-only git subcommands (`config/shell_mcp_server.toml`, `scripts/mcp_servers/shell/shell_models.py`), so it is not a bypass path (read from config and models, not exercised).
- Adversarial verification result (corrects the first draft): the denial is deliberate in tests, not accidental. `tests/mcp_servers/git/test_git_security_compliance.py` `test_newly_reachable_write_tool_denied_under_dirty_worktree` (added 2026-09-06 with the "newly reachable tools" work, commit ff9b53c11) asserts that `git_add` and `git_commit` are denied under a dirty worktree, and the ADR-012 DD-05 amendment of 2026-12-12 states "Without a dry_run, a Dirty Worktree is always rejected". The consequence for usability was apparently not considered: `RepositoryState.verify_preconditions` docstring says the dirty guard "remains unconditional", `repo.is_dirty(untracked_files=True)` is true for any staged, modified, or untracked change, and the Stage 7 `git_add` postcondition needs a staged entry afterwards, so a non-dry `git_add` can only pass on a clean tree where it has nothing to add.
- The pipeline calls `verify_preconditions(dry_run, allow_detached_head)` (`write_protection_pipeline.py` Stage 5). Several tests mock it with a fixed two-argument signature (`test_git_security_compliance.py` near lines 580 and 1729), so a signature change reaches those tests.
- Evidence label: the experiment result is Confirmed; the denial is Confirmed as intended by an earlier acceptance criterion; the usability contradiction is Derived from the code and the experiment.

## Problem
`git_add` is only meaningful on a changed tree and `git_commit` needs staged changes, so both are unusable outside dry_run. This contradicts the tools' purpose. Existing tests apparently mock the state or create files after Stage 5 (Needs confirmation).

## Reason for Change
The ADR and the implementation agree with each other but not with the tools' purpose. The mismatch makes two write tools effectively dead and leaves the real safety intent (protect checkout/pull from losing local changes) unclear.

## Implementation Intent
Define which guard applies to which tool (dirty tree: checkout and pull; detached HEAD and protected branch: all write tools; push: its own preconditions), then implement the table in one place. This changes approved ADR-012 DD-05, so the owner must approve the new table and record it.

## Target Files or Areas
- `scripts/mcp_servers/git/repository_state.py` (`verify_preconditions`) and `scripts/mcp_servers/git/write_protection_pipeline.py` (Stage 5 call)
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` (DD-05, INV-05)
- `tests/mcp_servers/git/test_git_security_compliance.py` (the AC-2 denial test and the fixed-signature mocks), `tests/mcp_servers/git/test_repository_state.py`
- `docs/22_mcp/mcp_04_05_git.md` (Stage 5 description)

## Required Changes
- Draft a tool x guard table with the owner and record it in ADR-012 (replace the "always rejected" wording).
- Implement the table in `verify_preconditions` (or a per-tool strategy) without duplicating guard logic.
- Add tests that run add and commit on a real dirty temporary repository, not a mocked state.
- Confirm git_push and git_checkout behavior against the new table with tests.

## Constraints
- Detached-HEAD and protected-branch rejection must stay for all write tools.
- `dry_run` behavior must not change.
- The ADR change needs an owner Approval Record entry written by the owner.

## Acceptance Criteria
- On a temporary repository with an unstaged change, non-dry `git_add` stages the file; `git_commit` on staged content creates a commit.
- git_checkout and git_pull still reject a dirty tree per the approved table.
- ADR-012 states the per-tool table; `uv run python tools/run_validation_gates.py` passes.

## Testing Expectations
- Integration tests with real `git init` repositories under `tmp_path`; unit tests of the guard table; `uv run pytest tests/mcp_servers/git -q`; ruff and mypy.

## Documentation Impact
ADR-012 DD-05 / INV-05 and the Git MCP operation docs under `docs/22_mcp/` that describe write preconditions (find with `rg -l "Dirty Worktree" docs`).

## Out of Scope
- Shell MCP changes.
- Changing protected-branch rules or push authorization.

## Dependencies
- N/A: none (sibling check: `uv run python tools/view_workitem.py list --dir all --since 20261124 --grep "dirty"` found only completed procedures).

## Unresolved Questions
- Was rejecting add/commit on a dirty tree intended? Intended by the 2026-09 acceptance criterion and the 2026-12-12 DD-05 amendment, but the resulting unusability looks unintended: the owner must confirm the replacement table (recommended: dirty guard for git_checkout and git_pull only).
- Behavior of git_push on a dirty tree was not examined (Needs confirmation).

## AI Implementation Instruction
Do not weaken any guard beyond the owner-approved table. Do not write approval records. Report if the real-repository test shows a different Stage 5 cause than `is_dirty`.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-095250
- **Related target files**: `scripts/mcp_servers/git/`, `tests/mcp_servers/git/`, `docs/10_adr/` (ADR-012)
