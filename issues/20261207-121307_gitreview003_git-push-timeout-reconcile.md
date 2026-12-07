# Verify the pushed remote ref and bound process termination for Git writes

## Priority
High

## Summary
Push verification accepts any remote's local tracking ref, and a timed-out write waits without a bound after SIGTERM. Verify the exact (remote, branch, commit) tuple against authoritative state and bound every termination step. Third of seven Issues from the Git MCP review note.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6`.

- `Explicit in code`: the `git_push` branch of `RepositoryState.verify_postcondition` (`scripts/mcp_servers/git/repository_state.py`) loops over all remotes and passes when any remote-tracking ref whose name equals or ends with `/<branch>` equals HEAD; `verify_postcondition` receives only the tool name and requested branch, not the requested remote. `_remote_ref_matches` in `scripts/mcp_servers/git/format_output.py` reads a local tracking ref too. Neither queries the remote (`ls-remote` is not used).
- `Explicit in code`: `_run_git_write` in `scripts/mcp_servers/git/format_output.py` sends SIGTERM to the process group on timeout and then calls `proc.wait()` with no timeout, so a child that ignores SIGTERM blocks indefinitely; there is no SIGKILL escalation. `tests/mcp_servers/git/` has no test with a process that ignores SIGTERM or with two remotes sharing a branch name.
- `Explicit in code`: on `subprocess.TimeoutExpired` the pipeline reports `outcome_unknown` with a post snapshot (`write_protection_pipeline.py`); it does not query the remote or inspect merge and rebase state to resolve the uncertainty.
- The earlier Issue `issues/done/20261119-140515_mcpai008_git-postcondition-lifecycle.md` moved the writes to a process group; the bounded wait and reconciliation remain.

## Problem
A push to one remote can be accepted because another remote has the same branch at the same commit, a local tracking ref can be stale, and a stuck child can hold the repository lock forever.

## Reason for Change
Push success and timeout handling need authoritative evidence and bounded steps. It is High because it affects the correctness of remote writes and can block the repository indefinitely.

## Implementation Intent
- Preserve the requested remote, branch and expected local SHA in the pipeline context and verify only that tuple.
- After a push, parse the structured push result or query the requested remote ref and compare its SHA with the expected SHA; a failed remote query is `outcome_unknown`; a confirmed unexpected SHA is a mismatch reported with the existing vocabulary (see issues/20261207-121306_gitreview002_git-write-outcome-evidence.md).
- Bound termination: SIGTERM to the process group, a bounded grace period, SIGKILL if still running, a bounded final wait, and a recorded termination result (`exited_after_term`, `exited_after_kill`, or unconfirmed, mapped to `outcome_unknown` unless the owner approves a dedicated outcome).
- After a pull or push timeout, inspect HEAD, index, merge and rebase state or query the remote ref before deciding the outcome, and keep the repository serialization lock until reconciliation completes; record termination and reconciliation results in the audit record.

## Target Files or Areas
- `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/git_service.py`
- Git push, timeout, process-management and reconciliation tests under `tests/mcp_servers/git/`

## Required Changes
- Add the requested remote and expected SHA to the pipeline context and remove the all-remote scan.
- Consolidate the formatter-level and Stage 7 push checks into one reconciliation component that can use the remote.
- Bound the termination sequence and record its result.
- Reconcile timed-out pulls and pushes under the repository lock.
- Add tests: two remotes with the same branch, a successful push followed by a remote-query failure, and a real child that ignores SIGTERM.

## Constraints
- Preserve allowlists, read-only mode, protected-branch enforcement, authentication, serialization, idempotency and credential redaction; a remote query must use the authorized remote only.
- No new write outcome unless the owner approves one (issues/20261207-121306_gitreview002_git-write-outcome-evidence.md).

## Acceptance Criteria
- Only the requested remote can satisfy the push postcondition and a local tracking ref is not the sole evidence.
- The remote SHA is compared with the expected SHA.
- No timeout path waits indefinitely and a SIGTERM-resistant child is escalated to SIGKILL.
- Unconfirmed termination is distinguishable from an ordinary timeout in the audit record.
- Reconciliation happens before the repository lock is released.

## Testing Expectations
- Push to one of two remotes that share a branch name; simulate a successful push followed by a remote-query failure; use a real child that ignores SIGTERM; verify reconciliation precedes the lock release. Full validation per `rules/toolchain.md`.

## Documentation Impact
Yes: `docs/22_mcp/mcp_04_05_git.md` (push verification, timeout and reconciliation). Describe the evidence used and the bounded steps.

## Out of Scope
- Pull strategy (issues/20261207-121305_gitreview001_git-pull-preview-ff.md), outcome attribution rules (issues/20261207-121306_gitreview002_git-write-outcome-evidence.md), dedup changes (issues/20261207-121308_gitreview004_git-dedup-uncertain-retry.md).

## Dependencies
- Depends on issues/20261207-121306_gitreview002_git-write-outcome-evidence.md for the outcome attribution. Remote URL normalization comes from issues/20261207-121310_gitreview006_git-policy-config-contract.md if delivered in the same window.

## Unresolved Questions
- 不明: the grace period and final wait values (recommended: a few seconds each, as configuration).
- `Needs confirmation`: whether a remote query after push needs credentials the server holds; the query must not widen the authorized remote set.

## AI Implementation Instruction
- Keep the repository lock until reconciliation ends; do not add an unbounded wait anywhere.
- Stop and report if a remote query would require access outside the authorized remote list.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121307
- **Related target files**: `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `scripts/mcp_servers/git/git_service.py`
