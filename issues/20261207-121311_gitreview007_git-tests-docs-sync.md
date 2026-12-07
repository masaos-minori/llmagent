# Replace obsolete Git MCP tests and synchronize the Git MCP documentation

## Priority
Low

## Summary
Some Git MCP tests pin behavior that the preceding Issues replace, and at least one Git MCP document already contradicts the code. Make the tests an executable specification of the approved contracts and the documents describe the same behavior. Seventh of seven Issues from the Git MCP review note; it runs after the others.

## Background
Evidence labels follow `skills/DESIGN.md`. Re-verified at HEAD `60ba3f4b6`.

- `Explicit in code`: tests pin behavior to be replaced: the networked preview (`tests/mcp_servers/git/test_format_output.py` around lines 438-450), closed-handle snapshots (`tests/mcp_servers/git/test_git_write_postconditions.py`), `autouse` fixtures in `tests/mcp_servers/git/test_mcp_git.py` and `test_git_security_compliance.py`, schema-invalid `refspec` arguments (`test_git_security_compliance.py` around lines 933 and 1075), and `[DENIED]` text assertions in several test modules.
- `Documentation only`, contradicting the code: `docs/22_mcp/mcp_04_05_git.md` says a disabled-tool or schema-validation rejection is not audited and that the audit `target` is the resolved canonical repository path; the code audits every rejection and records `path_identifier()` output. The document also describes the free-form `[DENIED]` strings as the current state, which is accurate today and changes with the policy Issue.
- Corrected against the review note: the documents no longer present per-tool approval-risk maps as active configuration; `docs/23_agent/agent_08_04_configuration-mcp-approval-obs.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md` and `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md` mention `tool_safety_tiers` and `approval_risk_rules` only as removed keys rejected at load, so that review item is already satisfied. All twelve documents the review note lists exist.
- Not re-verified: the remaining items about conditional assertions, placeholder tests and global-state isolation need a pass over the Git test modules when this Issue is planned.

## Problem
Tests would block the corrections or assert intermediate behavior, and documents describe states that are not current.

## Reason for Change
Documentation and tests must describe the final contracts, not intermediate ones. It is Low because it is a synchronization pass that follows the other Issues, although the already-stale audit statements can be fixed earlier.

## Implementation Intent
- Replace characterization tests of removed behavior with direct positive and negative tests of the approved contracts.
- Remove conditional or missing assertions, schema-invalid arguments and global-state leakage; inspect real audit payloads.
- Synchronize the documents for: no-network preview, fast-forward-only pull, key-required idempotency and uncertain-write retry refusal, outcome attribution and fail-closed postconditions, requested-remote push verification, bounded timeout termination and reconciliation, exactly-once audit and non-sensitive identity, config-load and request-time policy stages, canonical identities, generated schemas and stable codes; correct stale comments and docstrings; regenerate generated documents through their generators.

## Target Files or Areas
- All tests under `tests/mcp_servers/git/` and the shared dispatch, approval, audit, dedup, execution-mode and write-outcome tests Git uses
- `docs/22_mcp/mcp_01_tool_ownership_matrix.md`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `docs/22_mcp/mcp_05_03_fail-open-fail-closed-and-risk-tiers.md`, `docs/22_mcp/mcp_06_01_configuration-file-inventory.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

## Required Changes
- Replace or delete the unsafe characterization tests; improve test quality as listed; add the missing positive and negative tests for each preceding Issue.
- Update each document for the contracts above and correct the already-stale audit statements in `docs/22_mcp/mcp_04_05_git.md`.

## Constraints
- Documentation follows `skills/DESIGN.md` "Docs content policy" and is current-specification-only English; generated guard blocks are not edited by hand.

## Acceptance Criteria
- No test preserves behavior intentionally removed by the preceding Issues; every approved contract has direct positive and negative coverage; tests are deterministic and order-independent.
- The documents match the preview, pull, push, timeout, dedup, outcome, audit, schema and error behavior; the audit schema and physical log destination are not conflated.
- Markdown, link and generated-reference checks pass.

## Testing Expectations
- All Git MCP, shared dispatch, dedup, approval, audit and documentation checks; a search for obsolete terms; generator drift checks.

## Documentation Impact
Yes: the documents listed under Target Files or Areas.

## Out of Scope
- Any new behavior; the behavior changes belong to the preceding Issues.

## Dependencies
- Depends on issues/20261207-121305_gitreview001_git-pull-preview-ff.md, issues/20261207-121306_gitreview002_git-write-outcome-evidence.md, issues/20261207-121307_gitreview003_git-push-timeout-reconcile.md, issues/20261207-121308_gitreview004_git-dedup-uncertain-retry.md, issues/20261207-121309_gitreview005_git-audit-exactly-once.md and issues/20261207-121310_gitreview006_git-policy-config-contract.md; the stale audit statements in `docs/22_mcp/mcp_04_05_git.md` may be fixed earlier on their own.

## Unresolved Questions
- `Needs confirmation`: the conditional-assertion, placeholder-test and global-state items of the review note, to be inventoried when this Issue is planned.

## AI Implementation Instruction
- Edit tests and documents only to match behavior the preceding Issues delivered; do not change production code here.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261207-121311
- **Related target files**: `tests/mcp_servers/git/`, `docs/22_mcp/mcp_04_05_git.md`, `docs/22_mcp/mcp_05_01_access-control-and-allowlists.md`, `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
