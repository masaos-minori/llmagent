# Guarantee exactly-once audit emission in the Git server and decide the audit-failure policy for applied writes

## Priority
Medium

## Summary
The Git server emits its audit record from seven call sites instead of the shared exactly-once guard, an unexpected exception during dispatch emits no record, and a failed completion audit after an applied write returns ordinary success. Most of what the review note asked for in this area is already done; this Issue covers the rest. Fifth of seven Issues from the Git MCP review note.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6`; the review note's claims were checked one by one.

- Already done (not part of this Issue): the shared audit payload carries `pre_condition`, `post_condition`, `requested_target` and `canonical_target` as `details_json` entries (`DETAILS_ALLOW_LIST` in `scripts/audit_store/events.py`); the Git server uses `path_identifier()` for the persisted target and the serialized pre- and post-state carries a root-relative identifier; every early-return branch (disabled tool, validation error, execution-context error, path resolution, containment, pre-snapshot) already appends a `rejected` record, so the review note's claim that those branches return before emission no longer holds.
- `Explicit in code`: `scripts/mcp_servers/git/git_server.py` calls `_audit_log_safe` from seven places in `call_tool`; the shared `AuditEmission` guard is not used, so exactly-once is by construction of each branch, not by a guard.
- `Explicit in code`: the dispatch `try` in `call_tool` catches only `WriteOutcomeError`, `GitPolicyError` and `GitServiceError`; any other exception (or a failing post-snapshot) leaves the `with` block before `_audit_log_safe` runs, so no record is written for it.
- `Explicit in code`: `_audit_log_safe` catches `AuditUnavailableError` and only counts it, so an applied write whose completion record is refused returns ordinary success and never `applied_audit_failed`. `Documentation only`: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` records git-mcp's append as best-effort and reported through the counter (an owner-approved per-server decision), unlike file-delete and GitHub, which use `applied_audit_failed`.
- `Needs confirmation`: `requested_target` is `_sanitize_for_audit(repo_path)`, a partially masked path, not a hash; whether that is non-sensitive enough was not re-decided here.

## Problem
A record can be missing for an unexpected failure, exactly-once is not enforced structurally, and a missing completion record after an applied write is indistinguishable from success for Git.

## Reason for Change
Auditability of write calls should not depend on which branch handled them. It is Medium because most branches are covered and no evidence of loss in normal operation was found.

## Implementation Intent
- Create one emission guard at the start of each authenticated call (the shared `AuditEmission` or an equivalent) and emit from one `finally` path covering every outcome, including an unexpected exception.
- Decide the completion-audit failure policy for applied Git writes with the owner: keep the approved best-effort-and-counted policy, or report `applied_audit_failed` as the other write servers do.
- Keep raw arguments, payload text, credentials and remote URLs out of audit records.

## Target Files or Areas
- `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/audit.py`
- `scripts/mcp_servers/git/repository_state.py` only if the serialized state needs a change
- Git audit tests under `tests/mcp_servers/git/`

## Required Changes
- Adopt the shared exactly-once guard in `call_tool` and add the unexpected-exception branch.
- Apply the owner's decision on `applied_audit_failed` for applied Git writes, with its response and retry consequences.
- Tests: one record per authenticated call for every rejection and exception branch, including an unexpected exception and a failing post-snapshot.

## Constraints
- The audit event contract and the closed vocabularies do not change; the existing per-server decision in `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` changes only with the owner's approval.

## Acceptance Criteria
- Every authenticated call, including an unexpected exception, emits exactly one audit record.
- No dispatch branch can return before the guard emits.
- The completion-audit failure behavior for applied Git writes is the one the owner chose and is tested.
- Audit records contain no raw arguments, payload text, credentials or remote URLs.

## Testing Expectations
- Branch tests for every rejection and exception path; a test that forces the post-snapshot or the dispatch to raise an unexpected exception; full validation per `rules/toolchain.md`.

## Documentation Impact
Yes: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` (git-mcp audit-write policy) and `docs/22_mcp/mcp_04_05_git.md`.

## Out of Scope
- The audit payload fields and identity helpers (already done), the Audit Writer, other servers' emission.

## Dependencies
- Depends on issues/20261207-121306_gitreview002_git-write-outcome-evidence.md for the outcome vocabulary; repository-root identity is final after issues/20261207-121310_gitreview006_git-policy-config-contract.md.

## Unresolved Questions
- 不明: the owner's decision on `applied_audit_failed` for Git (recommended: follow the other write servers, because an applied write with a missing record should not read as plain success).
- `Needs confirmation`: whether `_sanitize_for_audit` is acceptable for `requested_target` or a hash is required.

## AI Implementation Instruction
- Do not change the audit contract or other servers; stop and ask before changing the audit-failure policy.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121309
- **Related target files**: `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/audit.py`, `scripts/mcp_servers/git/repository_state.py`
