# Make the git_pull approval preview network-free and the applied pull fast-forward-only

## Priority
High

## Summary
The approval preview of `git_pull` runs `git fetch --dry-run` before the user approves, and the applied pull does not fix a strategy, so ambient Git configuration can turn one request into a merge, a rebase or a fast-forward. Make the pre-approval path local and non-mutating and the post-approval path deterministic. First of seven Issues from the Git MCP review note (`memo-issue.md`).

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6` on 2026-12-07 against the review note's claims.

- `Explicit in code`: `scripts/mcp_servers/git/git_tools.py` declares `git_pull` with `preview_capability` `"dry_run"` and a `dry_run` argument described as "Perform fetch --dry-run only". `scripts/agent/tool_approval.py` (`_declared_dry_run_capable`) runs a tool that declares that capability with `dry_run=True` before approval; its own comment says the pre-preview runs the tool and the approval contract requires no write, delete, network or database side effect.
- `Explicit in code`: `format_pull` in `scripts/mcp_servers/git/format_output.py` calls `state._repo.git.fetch("--dry-run", req.remote)` in the dry-run branch after `_authorize_remote`, so the remote is contacted before approval. The applied branch runs `git pull <remote> -- <branch>` with no `--ff-only` and no override of `pull.rebase` or `pull.ff`; it then raises `GitServiceError` when unmerged entries remain.
- `Explicit in code`: `tests/mcp_servers/git/test_format_output.py` (around lines 438-450) asserts `fetch --dry-run` for the preview, so the current behavior is pinned.
- `Documentation only`: the tool description says "Pull from remote" and the Git MCP document describes the pull as fetch and merge.
- Not re-verified: how the Agent renders a preview when `preview_capability` is `none` (the review note's preferred fix uses "the Agent's masked static preview").

## Problem
Remote access (DNS, sockets, credential helpers, access traces) can happen before approval, and the same approved request can merge, rebase or fast-forward depending on configuration the caller does not control.

## Reason for Change
Approval is meaningful only if what is approved is what runs: pre-approval behavior must be local, and post-approval behavior must not depend on ambient state. It is High because it concerns security-sensitive behavior before an approval gate.

## Implementation Intent
- Preview performs no network access and reports only locally verifiable facts, stating which remote facts are unverified.
- Applied pull is fast-forward-only (`git pull --ff-only <remote> -- <branch>` or an explicit fetch plus fast-forward), bypassing `pull.rebase`, `pull.ff` and branch-specific strategy settings; merge and rebase are never selected implicitly.
- A non-fast-forward state is a deterministic, machine-readable rejection; its stable code name is defined by the policy-contract Issue (issues/20261207-121310_gitreview006_git-policy-config-contract.md), so until then it is a distinct typed rejection.
- Tool metadata, schema description, implementation, tests and documentation describe one contract.

## Target Files or Areas
- `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/git_models.py`
- `scripts/agent/tool_approval.py` only if the preview path needs a change (`Unknown` until the approach is chosen)
- Git pull, dry-run, configuration-isolation and approval-preview tests under `tests/mcp_servers/git/` and `tests/agent/`

## Required Changes
- Remove network access from the approval preview. Preferred: declare `preview_capability` `none` for `git_pull` and use the Agent's masked static preview, removing the `dry_run` branch of `format_pull`; alternative: a local-only preview of repository state, configured remote name, authorized remote URL, current branch, dirty state and detached HEAD that never calls fetch, `ls-remote`, a credential helper, DNS or a socket.
- Make the applied pull fast-forward-only and independent of ambient configuration; report non-fast-forward state as a typed rejection; remove "merge conflict" from the normal pull contract.
- Update the tool description to wording equivalent to "Fetch and fast-forward the current branch from an authorized remote."
- Keep preview mode outside the dedup ledger and let the applied call use the same logical-call identity after a preview.
- Replace the tests that expect `fetch --dry-run` and add tests with conflicting global, repository and branch-specific pull configuration.

## Constraints
- Preserve repository allowlists, read-only mode, protected-branch enforcement, authentication, process serialization, idempotency and credential redaction.
- Documentation is written in English and states current behavior only.

## Acceptance Criteria
- No network API or credential helper can run before approval (a test that makes every remote and socket entry point raise passes for the preview).
- The preview states which remote facts are unverified, or the static preview is used.
- An applied pull never silently merges or rebases, whatever the global, repository or branch configuration.
- A non-fast-forward state is rejected deterministically.
- A preview acquires and mutates no dedup state.
- Tool metadata, schema description, implementation, tests and documentation agree.

## Testing Expectations
- Patch all Git remote and socket entry points to raise during preview; set conflicting `pull.rebase` and `pull.ff` values and confirm the applied command stays fast-forward-only; verify only the post-approval call contacts the remote.
- Full validation per `rules/toolchain.md` and the docs checkers for the touched domains.

## Documentation Impact
Yes: `docs/22_mcp/mcp_04_05_git.md` (pull contract and preview), `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` if the preview wording changes, and the tool description. Record intent, boundaries and failure behavior.

## Out of Scope
- Push reconciliation and timeout termination (issues/20261207-121307_gitreview003_git-push-timeout-reconcile.md); general merge or rebase tools.

## Dependencies
- None to start. The stable code `non_fast_forward` is defined by issues/20261207-121310_gitreview006_git-policy-config-contract.md; the final documentation pass is issues/20261207-121311_gitreview007_git-tests-docs-sync.md.
- Overlap, no order: the Audit Writer plans do not touch these files.

## Unresolved Questions
- 不明: which preview approach the owner approves (remove the dry-run capability, recommended because a local-only preview adds little and keeps a `dry_run` argument with a different meaning, or keep a local-only preview).
- `Needs confirmation`: how the Agent shows the static preview for a tool without a dry-run capability.

## AI Implementation Instruction
- Do not change allowlist, read-only or protected-branch behavior; do not add merge or rebase.
- Stop and ask which preview approach to take before editing the tool metadata.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121305
- **Related target files**: `scripts/mcp_servers/git/git_tools.py`, `scripts/mcp_servers/git/format_output.py`, `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/git_models.py`, `scripts/agent/tool_approval.py`
