# Decide the ADR-012 scope of the git_add/git_commit protected-HEAD check (MCP-005)

## Priority
Medium

## Summary
Record the maintainer decision on whether the protected-branch check that `git_add` and `git_commit` apply to the current HEAD is an architectural requirement of ADR-012, then align ADR-012, the MCP-005 Known Issue, the approval record, the tests, and the coverage evidence with that decision so that MCP-005 closes through an explicit recorded decision.

## Background
Filed from the local note `memo-issue.md` (consolidated issue 010, "Resolve MCP-005 protected-branch enforcement scope"). The eleven sibling issues of that note were filed as `adrr001` to `adrr011`; this one was not filed then. Confirmed against current master on 2026-11-30:
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` INV-03 names only `git_checkout`, `git_push`, and `git_pull`; its Known Deviations section carries MCP-005 as "recorded pending a maintainer decision; not resolved".
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 1 holds MCP-005 with Status open, Severity Medium, Type design-gap, and a Recommended Action that offers two outcomes: add an Invariant through the ADR Approval Ledger (with its index row and citation count handled in a separate Plan), or record the check as out of scope. No approval is written there.
- `verify_authorization()` in `scripts/mcp_servers/git/repository_state.py` already treats the current HEAD as the destination for `git_add` and `git_commit` and rejects a protected one.
- `TestHeadDestinationProtection` in `tests/mcp_servers/git/test_repository_state.py` pins that behavior at the `verify_authorization()` level (added by `issues/done/20261123-104601_gov002_git-protected-head-tests.md`). Its docstring states that no Invariant mandates the check.
- A comparable decision flow was already run for ADR-002 INV-04 (`issues/done/20261129-170031_adrr013_adr002-inv04-gate-promotion.md` and `issues/done/20261129-183033_adrr017_adr002-approval-record-bullet.md`); it is a precedent for how an Invariant promotion and its approval record are filed here.

## Problem
A safety-relevant enforcement runs in production code and is regression-tested, but no Invariant mandates it. The stronger-than-documented behavior is not an approved requirement, so it can be removed or weakened later without any ADR-level failure, and the ADR, the Known Issue ledger, and the code disagree about the intended scope.

## Reason for Change
The Known Issue has stayed open since the adrchk021 re-verification and is waiting only on a maintainer decision. Implementation and tests are not approval, so the gap cannot close until the decision is recorded. Nothing makes the change time-sensitive; priority follows the maintainability and documentation/code mismatch criteria, not an observed incident.

## Implementation Intent
Decision first, implementation second. Resolve the scope through an explicit maintainer decision rather than treating the code or its tests as approval.
- If the check is approved as an Invariant: extend the ADR-012 protected-branch Invariant (or add a new one) to cover `git_add` and `git_commit` through the ADR Approval Ledger, record the approval, and make the verification matrix cite a live-path test for each newly covered tool.
- If the check is declared out of scope: record that statement in ADR-012, then either remove the behavior or justify keeping it as non-mandated defense in depth, and keep the tests consistent with that outcome.
- In both cases close MCP-005 with a recorded resolution and keep generated sections (ADR index, manifests) regenerated from their canonical sources.
Preserve every behavior outside the two named tools.

## Target Files or Areas
- docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md
- docs/00_governance/governance_03_issue-and-uncertainty-management.md
- scripts/mcp_servers/git/repository_state.py
- scripts/mcp_servers/git/write_protection_pipeline.py
- tests/mcp_servers/git/test_repository_state.py
- tests/mcp_servers/git/test_git_security_compliance.py
- ADR index and Approval Ledger sources, and the invariant coverage manifest that the ADR generators read (exact files: Unknown until the decision is made)

## Required Changes
- Obtain and record the maintainer decision: add `git_add`/`git_commit` to the ADR-012 protected-branch Invariant, or mark them out of scope.
- If approved: amend ADR-012 (Invariant text, verification matrix rows, Known Deviations), write the Approval Ledger record, and update the ADR index row and any citation or coverage counts through the repository generators.
- If out of scope: state that in ADR-012, then remove the behavior or document why it stays, and adjust the pinning tests accordingly.
- Add a live-path test (through the tool-call authorization path, not only `verify_authorization()`) for every operation the decision covers.
- Close MCP-005 in governance_03 Part 1 with the chosen resolution, and remove the matching Known Deviations entry from ADR-012.

## Constraints
- The decision belongs to the maintainer; an implementer MUST NOT invent an approval, an Invariant number, or an approval-record wording.
- Generated files are regenerated from canonical sources, never hand-edited.
- Do not change protected-branch behavior for `git_checkout`, `git_pull`, or `git_push`.
- Follow `skills/DESIGN.md` Docs content policy: describe the policy, not config values such as branch names.

## Acceptance Criteria
- [ ] A maintainer decision on the scope is recorded in a durable location named in the ADR-012 approval record.
- [ ] ADR-012 and the implementation describe the same scope for `git_add` and `git_commit`.
- [ ] Every operation the decision covers has at least one live-path test cited by the ADR-012 verification matrix.
- [ ] MCP-005 is closed in governance_03 Part 1 with the recorded decision as its resolution, and ADR-012 no longer lists it as an open deviation.
- [ ] ADR checkers and generator `--check` runs pass with no drift.

## Testing Expectations
- Run `tests/mcp_servers/git/` (focused first), then the ADR-cited invariant tests and `uv run python tools/generate_reference_table.py --check`.
- Run the ADR structure and reference checkers and `uv run python tools/generate_adr_authority.py --check` after the ADR edit.
- Run `uv run python tools/check_docs_consistency.py --domain mcp` after the documentation edits.
- If the behavior is removed, add a regression test that pins the intended new behavior.

## Documentation Impact
Documentation must be updated: ADR-012 (Invariant or out-of-scope statement, verification matrix, Known Deviations, Approval record), governance_03 Part 1 (MCP-005 resolution), and the ADR index and coverage manifest as generated outputs. Record intent, boundaries, and the decision's rationale; do not copy code detail or configuration values.

## Out of Scope
- Any change to the INV-03 behavior of `git_checkout`, `git_pull`, or `git_push`.
- Other Known Issues in governance_03 and other ADRs' Invariants.
- Changes to the Git MCP postcondition lifecycle or audit records.

## Dependencies
- Requires the maintainer's decision on the scope before any ADR or code edit; this issue is a decision gate, not an implementation to start blindly.
- Related, not blocking: `issues/done/20261123-104601_gov002_git-protected-head-tests.md` (added the current pinning tests) and `issues/done/20261129-183033_adrr017_adr002-approval-record-bullet.md` (precedent for an approval record). No open issue or in-flight plan under `issues/` or `plans/` touches these files (checked on 2026-11-30).

## Unresolved Questions
- `不明`: whether the maintainer approves adding `git_add`/`git_commit` to the Invariant or declares them out of scope.
- `不明`: whether the Invariant should extend INV-03 or be a new numbered Invariant (affects the index row and citation counts).
- `不明`: whether a live-path test for a protected HEAD through the tool-call authorization path already exists for `git_add`/`git_commit`; the pinning tests found are at the `verify_authorization()` level, and the compliance suite results were not fully inspected.
- `不明`: the exact generated files (index, coverage manifest) that need regeneration.

## AI Implementation Instruction
Read the listed files and their direct callers, tests, and generated outputs before editing. If the maintainer decision or approval record is missing, stop before implementation and report exactly what is missing. Do not invent approvals or Invariant numbers. Keep changes minimal and limited to `git_add`/`git_commit` scope. Update canonical sources first and regenerate outputs with repository tools. Add tests before declaring completion, run focused tests first, then the ADR and documentation checks, and report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-092947
- **Related target files**: `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `scripts/mcp_servers/git/repository_state.py`, `scripts/mcp_servers/git/write_protection_pipeline.py`, `tests/mcp_servers/git/test_repository_state.py`, `tests/mcp_servers/git/test_git_security_compliance.py`
