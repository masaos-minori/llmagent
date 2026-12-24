---
title: "ADR-012: Git MCP Server-Side Write Enforcement"
area: governance
tags:
  - mcp
  - git
  - write-enforcement
related:
  - mcp_04_05_git.md
  - security_02_high-risk-tool-common-policy.md
  - mcp_05_03_fail-open-fail-closed-and-risk-tiers.md
  - adr_02_03_007_mcp-http-adoption-and-stdio-non-support.md
  - adr_02_01_018_platform-audit-writer-process-boundary.md
  - governance_03_issue-and-uncertainty-management.md
  - governance_01_documentation-policy.md
---

# ADR-012: Git MCP Server-Side Write Enforcement

## Keywords

- git mcp
- write protection
- server-side enforcement
- protected branch

## Status

Accepted

## Summary

Agent-side approval confirms user intent; it does not verify that a Git write operation is technically safe. Git MCP enforces protected-branch, Force-Push, Dirty-Worktree, and ref/remote validation independently of Agent-side approval, using constrained argument validation rather than passing caller-supplied strings through to the underlying `git` CLI unchecked.

## Context

### Problem

Approval and technical safety are different concerns: Agent-side approval confirms user intent before a call is made, but it does not itself validate that the call is safe to execute against the target repository. Git MCP's write tools (`git_checkout`/`git_pull`/`git_push`) must therefore enforce their own technical constraints (see Decision Details) independently of Agent-side approval state.

### Constraints

- Git MCP wraps local `git` operations via GitPython; it does not shell out through a shell interpreter (no shell-injection vector), but GitPython still passes argument strings to `git`'s own CLI option parser.
- Approval is enforced client-side in the Agent process (`agent/tool_policy.py`, `tool_approval.py`, and the `RepositoryGateway` write path in `agent/repository_gateway.py` — which guards the Agent-side write path only and does not take over the Git MCP server's technical safety judgments, ADR-014 INV-03); the Git MCP HTTP endpoint itself has no dependency on Agent-side approval state and accepts calls authenticated by the Bearer token required by ADR-007 INV-09.

## Assumptions

- Target environment: single Agent process talking to a locally-run Git MCP server over HTTP.
- Re-evaluate if: Git MCP is exposed to callers other than the single trusted Agent process, or if GitPython is replaced by a different git-invocation mechanism.

## Decision

### Decision Details

1. DD-01: Approval and technical safety are separate layers. Agent-side approval MUST NOT be treated as a substitute for Git MCP's own validation, and Git MCP MUST NOT assume a call it receives was already approved.
2. DD-02: `branch` and `remote` arguments MUST be validated against a safe pattern before being passed to `git`. A branch value MUST be a plain branch name: values containing refspec syntax (a leading `+`, `:`, or a `refs/` prefix), revision syntax (`^`, `~`, `..`, `@{`), whitespace or control characters, and values read as options (a leading `-`) MUST be rejected. A remote value MUST match a remote-name pattern.
3. DD-03: Force Push MUST NOT be reachable through the normal `git_push` operation, either by a parameter or by refspec syntax in an argument. If Force Push is ever required operationally, it MUST be implemented as a separate, more strongly authorized administrative capability with its own approval and audit requirements — not as a mode of the normal tool.
4. DD-04: A protected-branch policy MUST be enforced by Git MCP itself for `git_checkout`/`git_push`/`git_pull` against configured protected branches, independent of any Agent-side branch-name checks (which apply only to `github_*` tools, not local git).
5. DD-05: `git_checkout`/`git_pull` MUST reject execution against a Dirty Worktree unless a documented safe exception applies; Detached HEAD MUST be rejected unless explicitly permitted by policy. The documented safe exception is a `dry_run` request, and it reaches only the tools that declare a `dry_run` argument (`git_add`, `git_commit`, `git_checkout`, `git_push`): `verify_preconditions` skips both the Dirty Worktree and Detached HEAD guards when `dry_run` is true, so a dry run still runs the Stage 3 protected-branch authorization but never rejects on dirty state or detached HEAD. `git_pull` declares no `dry_run` argument and its service path never passes a preview value, so no pull call takes this exception and Stage 5 always decides a pull; a `dry_run` argument sent to `git_pull` is ignored rather than refused, because no request model is registered for a Git tool. Without a `dry_run`, a Dirty Worktree is rejected for `git_checkout` and `git_pull` only, since `git_add`, `git_commit`, and `git_push` are not subject to the Dirty Worktree guard, and a Detached HEAD is rejected for every write tool unless the call sets `allow_detached_head`.
6. DD-06: Postcondition verification MUST confirm the resulting branch/HEAD from the facts captured in the fresh post-operation snapshot before reporting success; a non-zero `git` exit status alone does not guarantee the repository ended up in the intended state. Conflict detection is not a guard of the `git_pull` contract: under the fast-forward-only contract the tool's own apply cannot leave unmerged entries or a merge in progress, so the Stage 7 pull check reads the captured `unmerged_entry_count`, `merge_in_progress`, and `rebase_in_progress` as the verdict on a state the repository already held, and reports a contradiction as `postcondition_mismatch`.
7. DD-07: Audit records for Git MCP write operations MUST include the correct repository identity in the `target` field as the identity `scripts/mcp_servers/audit.py::path_identifier()` produces for the resolved path — the path relative to the authorized root that textually contains it, or the 16 hex characters used for a hashed value when no configured root contains it — because the record contract refuses a raw absolute path in any carried value. The identity computed from the resolved path is kept in the separate `canonical_target` field, and the caller's sanitized pre-resolution path in `requested_target`.
8. DD-08: `RepositoryState` frozen dataclass MUST capture full repository state from a single `git.Repo` query and provide immutable access to all fields.
9. DD-09: Write-protection pipeline MUST enforce stage ordering: Stage 1 (repository path validation) → Stage 2 (write guard) → Stage 4 (state snapshot) → Stage 3 (authorization: protected-branch and ref validity) → Stage 5 (preconditions) → Stage 5b (HEAD-identity re-check immediately before the mutating Git call) → Stage 6 (execution) → Stage 7 (postcondition verification). The stage numbers are labels, not the execution order: Stages 1 and 2 run before the snapshot is taken, and Stage 3 runs first inside the pipeline because it evaluates the snapshot (the destination branch and ref validity); Stages 8 (audit record) and 9 (structured result) run after it completes.
10. DD-10: Audit records for Git MCP write operations MUST include both pre-condition and post-condition snapshots captured by `RepositoryState`.

### Scope

- **Components**: `scripts/mcp_servers/git/git_service.py`, `format_output.py`, `git_server.py`, `git_models.py`, `repository_state.py`, `write_protection_pipeline.py`.
- **Tools**: `git_checkout`, `git_pull`, `git_push` specifically; `git_add`/`git_commit` have no command-specific guard of their own, but the common write-protection check applies to them: it compares the current HEAD branch against the protected branches.

### Out of Scope

- GitHub MCP's existing `protected_branches`/force-push handling (already implemented separately; not part of this decision).
- Redesign of the Agent-side approval risk-tier mapping (out of scope for this ADR).
- Any capability to allow Force Push, even as an administrative feature — this ADR only requires that if such a capability is later added, it MUST NOT be the default `git_push` path.

## Rationale

### 1. Correctness / Security

An MCP server that accepts unvalidated ref-shaped strings and forwards them to an external CLI process is exposed to option-injection regardless of what its own JSON schema appears to allow. Omitting a `force` field from the schema is not a control if the same effect is reachable through `branch`.

### 2. Defense in Depth

Relying solely on Agent-side approval collapses two independent layers (user-intent confirmation and technical safety) into one, so a bypass of the approval UI (or a call made directly against the MCP HTTP endpoint) removes all protection. Server-side enforcement keeps a technical floor regardless of how the call arrived.

### 3. Auditability

A write surface with this risk profile (repository state mutation, potential history rewrite) requires an audit trail that identifies which repository was affected and what state it was in before and after the call.

## Alternatives Considered

### Alternative A: Rely entirely on Agent-side approval and leave Git MCP as a thin wrapper

- **Advantages:** Less code in the MCP server; simpler tool implementation.
- **Disadvantages:** No protection if the approval step is bypassed or the MCP endpoint is reached directly; unvalidated `branch`/`remote` values reaching the underlying `git` CLI remain exploitable regardless of approval-layer changes.
- **Reason for Rejection:** Violates the layered-protection principle already adopted for other high-risk MCP tools (`security_02_high-risk-tool-common-policy.md`); approval is a UX/intent layer, not a technical control.

### Alternative B: Block `git_checkout`/`git_pull`/`git_push` entirely until guards are implemented

- **Advantages:** Removes the exploitable surface immediately.
- **Disadvantages:** Removes legitimate, currently-relied-upon functionality; disproportionate to the risk for a single-operator local-git use case.
- **Reason for Rejection:** A low-cost mitigation (reject option-shaped `branch`/`remote` values, plus the remaining guards) addresses the risk without removing the tools.

## Consequences

### Positive Consequences
- Git MCP's safety posture is independent of Agent-side approval state (INV-04).
- Makes Git MCP's safety posture consistent with the common high-risk-tool policy it is supposed to follow.

### Negative Consequences
- Validation code and protected-branch configuration surface add maintenance burden to the server.
- A safe-ref pattern that is too strict can reject legitimate ref names that happen to resemble options; the pattern requires clear documentation to avoid false rejections.

### Ongoing Risks

- `RepositoryState` frozen-dataclass immutability must continue to hold under all code paths as the module evolves.
- `RepositoryState`'s internal repository reference must not prevent garbage collection.
- Pipeline early-exit paths must not skip required audit entries.
- Option-injection prevention via the safe-ref check must continue to run before any `git.Repo` query is made.

### Operational Consequences
- Operators configuring Git MCP define a protected-branch list, analogous to GitHub MCP's existing configuration.

### Security Consequences
- Closes the option-injection and refspec vectors for ref-shaped arguments: write tools reject structural, revision, `refs/` and `HEAD` forms through the safe-ref allow-list and option-shaped values through the Stage 3 ref-validity precondition; read tools reject values that start with `-` (Explicit in code — `scripts/mcp_servers/git/git_service.py`, `scripts/mcp_servers/git/repository_state.py`).
- Audit records identify the affected repository and capture the pre- and post-condition state: every authenticated call is audited, a disabled-tool or argument-validation rejection included, and the `target` field carries the `scripts/mcp_servers/audit.py::path_identifier()` identity rather than an absolute repository path. (Explicit in code — `scripts/mcp_servers/git/git_server.py`, `scripts/mcp_servers/audit.py`)

## Invariants

- INV-01: `branch`/`remote` values that do not match the safe patterns of ADR-012 DD-02 MUST be rejected.
- INV-02: `git_push` MUST NOT perform a forced update through the normal tool path, including through refspec syntax in an argument.
- INV-03: a write tool MUST be rejected when the branch its operation changes is a configured protected branch, unless a separately approved policy explicitly allows it — the requested branch for `git_checkout`/`git_push`/`git_pull`, and the current HEAD for `git_add`/`git_commit`.
- INV-04: Agent-side approval state MUST NOT be assumed or required by Git MCP's own validation logic — the two checks are independent.
- INV-05: `git_checkout`/`git_pull` MUST reject a Dirty Worktree, and every write tool MUST reject a Detached HEAD, unless the documented safe exception — a `dry_run` on a tool that declares one, which `git_pull` does not — or an explicit `allow_detached_head` policy applies (ADR-012 DD-05).
- INV-06: Postcondition verification MUST run on the live path and MUST NOT be bypassed before reporting success (ADR-012 DD-06).
- INV-07: Audit records MUST include the correct repository identity in the `target` field as the `scripts/mcp_servers/audit.py::path_identifier()` identity, with the identity computed from the resolved path recorded as `canonical_target` (ADR-012 DD-07).
- INV-08: `RepositoryState` MUST be a frozen dataclass that captures full repository state from a single `git.Repo` query and provides immutable access to all fields (ADR-012 DD-08).
- INV-09: The write-protection pipeline MUST enforce stage ordering Stage 1 → 2 → 4 → 3 → 5 → 5b → 6 → 7 (ADR-012 DD-09).
- INV-10: Audit records MUST include both the pre-condition and post-condition snapshots captured by `RepositoryState` (ADR-012 DD-10).

## Failure Policy

### Fail-Fast Conditions
- `branch`/`remote` value matches an option-injection pattern.
- Target branch is on the protected-branch list.

### Fail-Open or Degraded Conditions
- None for the write-guard checks themselves; read-only tools (`git_status`, `git_log`, etc.) are unaffected by this decision.

### Retry Policy
Not applicable.

### Fallback Policy
Not applicable — a rejected write MUST be reported as rejected, not silently downgraded to a no-op.

## Data Ownership and Persistence

Not applicable in the DB sense — this ADR governs a control-flow/validation boundary, not persisted state. The audit record is the relevant persisted artifact, and ADR-012 DD-07 and ADR-012 DD-10 govern its content (repository identity and the pre- and post-condition snapshots). The shared MCP audit helper (`scripts/mcp_servers/audit.py`) appends each call's record through the audit client. Where audit evidence is stored is owned by ADR-018, which is `Accepted` and implemented; it does not change the content rules of this ADR.

## Verification

### Automated Tests

| Test | Verifies | Type | Blocking | Implementation |
|---|---|---|---|---|
| `git_checkout`/`git_pull`/`git_push` reject a `branch`/`remote` value shaped like a CLI option (`test_is_safe_ref`, `test_git_pull_unsafe_remote`, `test_git_show_unsafe_ref`) | INV-01 | Regression | Yes | `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_is_safe_ref`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_pull_unsafe_remote`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_show_unsafe_ref` |
| write tools reject malformed `branch`/`remote` through the `git check-ref-format --branch`-equivalent allow-list (`TestWriteRefAllowlist::test_rejected_branch_forms`, `test_rejected_remote_forms`; `TestGitPushRefRejectionBeforeGit::test_rejected_before_snapshot`); read-tool ref tests (`test_is_safe_ref`, `test_git_show_unsafe_ref`) remain for the option-injection-only check | INV-01 | Regression | Yes | `tests/mcp_servers/git/test_git_service_dispatch.py::TestWriteRefAllowlist::test_rejected_branch_forms`, `tests/mcp_servers/git/test_git_service_dispatch.py::TestWriteRefAllowlist::test_rejected_remote_forms`, `tests/mcp_servers/git/test_git_service_dispatch.py::TestGitPushRefRejectionBeforeGit::test_rejected_before_snapshot`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_is_safe_ref`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_show_unsafe_ref` |
| `git_push` rejects branch values carrying refspec or revision syntax (`+main`, `HEAD:main`, `refs/heads/main`, `main~1`) before any GitPython call (`TestWriteRefAllowlist::test_rejected_branch_forms`; `TestGitPushRefRejectionBeforeGit::test_rejected_before_snapshot`) | INV-01, INV-02 | Regression | Yes | `tests/mcp_servers/git/test_git_service_dispatch.py::TestWriteRefAllowlist::test_rejected_branch_forms`, `tests/mcp_servers/git/test_git_service_dispatch.py::TestGitPushRefRejectionBeforeGit::test_rejected_before_snapshot` |
| push/checkout/pull against a configured protected branch is rejected (`test_check_protected_branch`, `test_git_checkout_protected_branch`, `test_git_push_protected_branch`, `test_git_pull_protected_branch`, `test_write_tools_reject_shipped_protected_branches`; `TestLiveCallToolAuthorization`: `test_checkout_protected_branch_denied`, `test_pull_protected_branch_denied`, `test_push_protected_branch_denied`, `test_checkout_non_protected_branch_allowed`, `test_pull_non_protected_branch_allowed`, `test_push_non_protected_branch_allowed`, `test_checkout_implicit_target_denied`, `test_pull_implicit_target_denied`, `test_push_implicit_target_denied`); a protected destination is also rejected when reached directly through the pipeline (`tests/mcp_servers/git/test_repository_state.py::TestStage3DestinationProtection`; `tests/mcp_servers/git/test_git_service_dispatch.py::TestDestinationBasedProtection`), and checkout away from a protected branch is allowed; `git_add`/`git_commit` decide on the current HEAD, so a protected HEAD is rejected on the live tool-call path and an unprotected HEAD is allowed | INV-03 | Integration | Yes | `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_check_protected_branch`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_checkout_protected_branch`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_push_protected_branch`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_pull_protected_branch`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_write_tools_reject_shipped_protected_branches`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_checkout_protected_branch_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_pull_protected_branch_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_push_protected_branch_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_checkout_non_protected_branch_allowed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_pull_non_protected_branch_allowed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_push_non_protected_branch_allowed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_checkout_implicit_target_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_pull_implicit_target_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_push_implicit_target_denied`, `tests/mcp_servers/git/test_repository_state.py::TestStage3DestinationProtection`, `tests/mcp_servers/git/test_repository_state.py::TestHeadDestinationProtection`, `tests/mcp_servers/git/test_git_service_dispatch.py::TestDestinationBasedProtection`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_add_and_commit_denied_against_protected_head`, `tests/mcp_servers/git/test_git_security_compliance.py::TestLiveCallToolAuthorization::test_non_protected_head_allowed_for_add_and_commit` |
| Git MCP validation does not assume or require Agent-side approval state | INV-04 | Integration | Yes | `tests/mcp_servers/git/test_git_approval_independence.py::TestStageThreeWithoutApprovalState`, `tests/mcp_servers/git/test_git_approval_independence.py::TestGitPackageHasNoApprovalDependency` |
| Dirty Worktree / Detached HEAD are rejected (or explicitly allowed) per policy (`test_git_checkout_dirty_worktree_denied`, `test_git_pull_dirty_worktree_denied`, `test_git_checkout_detached_head_denied`, `test_git_pull_detached_head_denied`, `test_git_checkout_detached_head_allowed`, `test_git_pull_detached_head_allowed`; `TestDryRunAndDetachedHeadLivePath`: `test_dry_run_checkout_skips_dirty_and_detached_precondition`, `test_dry_run_checkout_protected_branch_still_denied`, `test_non_dry_run_detached_head_denied_then_allowed`, `test_push_dry_run_skips_dirty_precondition_pull_does_not`) | INV-05 | Integration | Yes | `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_checkout_dirty_worktree_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_pull_dirty_worktree_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_checkout_detached_head_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_pull_detached_head_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_checkout_detached_head_allowed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestGitSecurityCompliance::test_git_pull_detached_head_allowed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestDryRunAndDetachedHeadLivePath::test_dry_run_checkout_skips_dirty_and_detached_precondition`, `tests/mcp_servers/git/test_git_security_compliance.py::TestDryRunAndDetachedHeadLivePath::test_dry_run_checkout_protected_branch_still_denied`, `tests/mcp_servers/git/test_git_security_compliance.py::TestDryRunAndDetachedHeadLivePath::test_non_dry_run_detached_head_denied_then_allowed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestDryRunAndDetachedHeadLivePath::test_push_dry_run_skips_dirty_precondition_pull_does_not` |
| Postcondition verification runs on the live path and cannot be bypassed (`TestPostConditionBypassPrevention`: `test_checkout_postcondition_cannot_be_bypassed`, `test_pull_postcondition_cannot_be_bypassed`, `test_push_postcondition_cannot_be_bypassed`) | INV-06 | Integration | Yes | `tests/mcp_servers/git/test_git_security_compliance.py::TestPostConditionBypassPrevention::test_checkout_postcondition_cannot_be_bypassed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestPostConditionBypassPrevention::test_pull_postcondition_cannot_be_bypassed`, `tests/mcp_servers/git/test_git_security_compliance.py::TestPostConditionBypassPrevention::test_push_postcondition_cannot_be_bypassed` |
| `RepositoryState` is a frozen dataclass and snapshots capture the required fields (`test_snapshot_frozen_dataclass`, plus the `TestSnapshotCapture` suite) | INV-08 | Unit | Yes | `tests/mcp_servers/git/test_repository_state.py::TestSnapshotCapture::test_snapshot_frozen_dataclass`, `tests/mcp_servers/git/test_repository_state.py::TestSnapshotCapture` |
| audit records include the correct repository identity and pre/post-condition state (`test_audit_record_includes_repo_identity`, `test_audit_record_has_pre_condition`, `test_audit_record_has_post_condition`) | INV-07, INV-10 | Unit | Yes | `tests/mcp_servers/git/test_repository_state.py::TestAuditLogVerification::test_audit_record_includes_repo_identity`, `tests/mcp_servers/git/test_repository_state.py::TestAuditLogVerification::test_audit_record_has_pre_condition`, `tests/mcp_servers/git/test_repository_state.py::TestAuditLogVerification::test_audit_record_has_post_condition` |
| the pipeline stages execute in the documented order for `git_checkout`/`git_pull`/`git_push` (`TestCompletePipelineCoverage`: `test_all_stages_execute_in_order_for_checkout`, `test_all_stages_execute_in_order_for_pull`, `test_all_stages_execute_in_order_for_push`) | INV-09 | Integration | Yes | `tests/mcp_servers/git/test_git_security_compliance.py::TestCompletePipelineCoverage::test_all_stages_execute_in_order_for_checkout`, `tests/mcp_servers/git/test_git_security_compliance.py::TestCompletePipelineCoverage::test_all_stages_execute_in_order_for_pull`, `tests/mcp_servers/git/test_git_security_compliance.py::TestCompletePipelineCoverage::test_all_stages_execute_in_order_for_push` |

## Implementation Notes

See Implementation References for the current file/symbol list.

## Known Deviations

Not applicable.

## Review Triggers

- Git MCP is exposed to any caller other than the single trusted Agent process.
- A legitimate operational need for Force Push is identified (triggers designing the separate administrative capability referenced in ADR-012 DD-03).

## Approval

### Required Reviewers
- Architecture Owner
- Security Reviewer

### Approval Record

- **Approved By**: Task-level approval decision (repository owner; individual reviewer names are not recorded)
- **Approval Date**: Not recorded (individual approval dates are not recorded for a task-level approval decision)
- **Approval Reference**: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard
- **Current Decision Approval**: Task-level approval decision (repository owner instruction) covers the current decision text as of 2026-10-08; individual reviewer names are not recorded.
- **Current Decision Approval (amendment, 2026-12-06)**: Decision Detail #5 defines the documented safe exception (`dry_run`) and the Detached HEAD policy as stated. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-014.
- **Current Decision Approval (amendment, 2026-12-06)**: Decision Detail #9 and INV-09 define Stages 1 to 3 (repository path validation, write guard, authorization) and state the executed order: Stages 1 and 2, then the Stage 4 snapshot, then Stage 3 as the first step inside the pipeline, because authorization evaluates the snapshot; the stage numbers are labels. Approved by the repository owner (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-06 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-015.
- **Current Decision Approval**: Extending INV-03 so that its protected-branch rule covers `git_add` and `git_commit` on the branch they change — the current HEAD — is a decision recorded as a task-level approval decision (repository owner) given on 2026-11-30 as part of the documented task `adrr018_mcp005-head-protection-scope`. No individual reviewer name or approval date is recorded.
- **Current Decision Approval (amendment, 2026-12-04)**: Adding ADR-018 (Audit Writer Process Boundary) to this ADR's Related ADRs and front matter `related`, together with the matching ADR authority model edge, is a decision-metadata change approved by the maintainer. Approval Reference: Maintainer statement, session of 2026-12-04. No decision text of this ADR changes.
- **Current Decision Approval (amendment, 2026-12-12)**: ADR-012 DD-05 limits the documented `dry_run` exception to the tools that declare a `dry_run` argument, so `git_pull` has no preview path and Stage 5 always decides a pull, and a `dry_run` argument sent to `git_pull` is ignored rather than refused. INV-05 follows the same scope. A decision-text change recorded as a task-level approval decision (repository owner) given as part of the documented task `gitreview007_git-tests-docs-sync`; individual reviewer names and approval dates are not recorded.
- **Current Decision Approval (amendment, 2026-12-12)**: ADR-012 DD-06 states the delivered pull contract: conflict detection is not a guard of the `git_pull` contract, and the Stage 7 pull check reports the captured conflict and merge-state facts as `postcondition_mismatch` when they contradict the expected state. A decision-text change recorded as a task-level approval decision (repository owner) given as part of the documented task `gitreview007_git-tests-docs-sync`; individual reviewer names and approval dates are not recorded.
- **Current Decision Approval (amendment, 2026-12-12)**: ADR-012 DD-07 states the `target` identity form `scripts/mcp_servers/audit.py::path_identifier()` produces, with `canonical_target` carrying the identity computed from the resolved path; INV-07 and the Security Consequences audit statement follow the same form. A decision-text change recorded as a task-level approval decision (repository owner) given as part of the documented task `gitreview007_git-tests-docs-sync`; individual reviewer names and approval dates are not recorded. Approval Reference: `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard.
- **Current Decision Approval (amendment, 2026-12-24)**: ADR-012 DD-05 and INV-05 apply the Dirty Worktree guard to `git_checkout` and `git_pull` only. Approved by the maintainer (individual reviewer names are not recorded); reference: Maintainer statement, session of 2026-12-24 (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard). Was AAL-045.

This ADR's `Accepted` status uses the task-level approval decision defined by the governance document above as its acceptance evidence. No formal Approval Record with individual reviewer names and approval dates has been created.

## Related ADRs

- ADR-007: Adoption of HTTP MCP and Non-Support of stdio
- ADR-018: Audit Writer Process Boundary (audit evidence storage; `Accepted`, implemented)

## Implementation References

- `scripts/mcp_servers/git/repository_state.py` — `RepositoryState`, `RepositoryState.snapshot()`
- `scripts/mcp_servers/git/write_protection_pipeline.py` — `WriteProtectionPipeline`, `WriteProtectionPipeline.run()`
- `scripts/mcp_servers/git/git_service.py` — `GitService`, `GitService.get_dispatch_table()`
- `scripts/mcp_servers/git/format_output.py` — `format_checkout()`, `format_pull()`, `format_push()`
- `scripts/mcp_servers/git/git_server.py` — `call_tool()` endpoint, audit logging
- `scripts/mcp_servers/git/git_models.py` — `GitConfig`, request models
- Tests — `tests/mcp_servers/git/test_git_security_compliance.py`, `tests/mcp_servers/git/test_format_output.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_service_dispatch.py`, `tests/mcp_servers/git/test_mcp_git.py`, `tests/mcp_servers/git/test_git_models.py`

## Completion Checklist

Acceptance conditions and their current state.

- [x] The problem to solve is clear
- [x] The Decision is narrowed to one primary design decision
- [x] The Decision is stated in clear terms such as mandatory, prohibited, canonical, or Fallback conditions
- [x] The reasons for adoption are explained from perspectives other than the current implementation
- [x] Substantive alternatives and the reasons for rejecting them are recorded
- [x] Positive Consequences are recorded
- [x] Negative Consequences are recorded
- [x] The impact on Security has been evaluated
- [x] The impact on Operations, Monitoring, and Recovery has been evaluated
- [x] Verifiable Invariants are defined
- [x] Exceptions or out-of-scope cases are clear
- [x] Each Invariant has a corresponding Verification
- [x] Automatable verification does not rely only on Manual Review
- [x] Discrepancies with the current implementation are registered as Known Issues
- [x] The Owner and required Reviewers are defined (the task-level approval decision defined by `docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard is used as acceptance evidence; no individual Approval Record [approver, approval date, approval reference] has been created)
- [x] Review Triggers are recorded
- [x] The ADR is registered in the ADR index and the Document Guides of related areas
