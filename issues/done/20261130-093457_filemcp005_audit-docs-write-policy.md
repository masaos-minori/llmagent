# Align the MCP audit documentation and decide the File write dedicated-audit policy

## Priority
Medium

## Summary
Correct the three-layer audit description in the MCP documentation and obtain an owner decision on whether the File write dedicated audit log is mandatory evidence or best-effort supplemental observability.

## Background
Filed from the local note `memo-issue.md` (Issue 5). Verified against current master on 2026-11-30:
- Confirmed (`Explicit in code`): the File write service appends to its dedicated audit log after the write and its postcondition check, and a write failure of that log is logged but never propagated ("audit failure must not ..."), so the write-side Layer 3 audit is best-effort; the File delete service writes an intent audit before the destructive call (failing closed) and a completion audit afterwards.
- Confirmed (`Explicit in docs`): `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md` already describes these two behaviors for write and delete, and states that dedicated logs carry no `X-Session-Id` or `X-Request-Id` correlation fields.
- `Needs confirmation`: the note's claims that the audit guide contradicts itself about whether MCP server records go to the Agent audit log or to server application logs, that the dedicated field descriptions are wrong, and that generic `ok/error/rejected` outcomes are not separated from classified write outcomes; these were not reproduced in the one section read.
- `Needs confirmation`: the pre-production checklist (`mcp_06_13_pre-production-fail-open-checklist.md`) only lists a writable audit log path; whether it conflicts with a best-effort write audit is not established.

## Problem
The documentation may not give an unambiguous three-layer audit model (Agent Layer 1, MCP application-log Layer 2, dedicated Layer 3), and the policy for the File write Layer 3 failure is an undocumented design choice: Agent audit is mandatory for side effects, File write Layer 3 is best-effort, and File delete uses a stronger intent and completion policy.

## Reason for Change
The policy choice has an operational consequence (an applied write may have no dedicated record) and must be an explicit owner decision, not an implementation accident. Priority Medium: ambiguity in audit authority, without an observed incident.

## Implementation Intent
Establish an unambiguous three-layer model and decide whether File write Layer 3 is mandatory evidence or supplemental observability. Never convert an applied write into an automatically retryable failure. If mandatory, define intent and completion phases and integrate structured outcomes; if supplemental, document the best-effort behavior and remove any conflicting production requirement.

## Target Files or Areas
- docs/22_mcp/mcp_02_03_audit-logging-and-errors.md
- docs/22_mcp/mcp_06_05_reading-audit-logs.md
- docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md
- docs/91_security/security_02_high-risk-tool-common-policy.md
- docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md
- scripts/mcp_servers/file/write_service.py, scripts/mcp_servers/file/write_server.py (only if the decision changes behavior)
- Evidence to read: File write configuration and deployment settings, the audit retention and rotation runbook (location: Unknown), and the File write dedicated-audit failure tests

## Required Changes
- Define the Agent Layer 1, MCP application-log Layer 2, and dedicated Layer 3 destinations, producers, and fields.
- Correct the File write and delete before/after state and target/correlation descriptions where they differ from implementation and tests.
- Separate generic `ok/error/rejected` outcomes from classified write outcomes.
- Obtain the owner decision on the File write Layer 3 failure policy and record it.
- If mandatory: define intent and completion phases and integrate structured outcomes; if supplemental: document best-effort behavior and remove conflicting requirements.
- Define the health and readiness impact, if any, of Layer 2 and Layer 3 failures.

## Constraints
- The decision belongs to the owner; an implementer MUST NOT invent an approval or choose the policy.
- No audit-failure path may cause an unsafe automatic retry.
- Follow `skills/DESIGN.md` Docs content policy.

## Acceptance Criteria
- [ ] Log destinations and producers are described consistently across the documents.
- [ ] File write and delete field descriptions match implementation and tests.
- [ ] The File write dedicated-audit policy is explicit and approved.
- [ ] Implementation, production checklist, health behavior, and documentation agree.
- [ ] No audit-failure path causes unsafe automatic retry.

## Testing Expectations
- Run the cited audit tests and the documentation checks (`uv run python tools/check_docs_consistency.py --domain mcp`).
- Add the implementation tests that the approved policy requires (for example a failing dedicated write audit must not turn an applied write into a retryable error, or must fail closed if the policy is mandatory).

## Documentation Impact
Documentation must be updated: the audit guide, the audit-log reading guide, the File write and delete document, the high-risk common policy, and the pre-production checklist. Record intent, the decision, failure behavior, and operational notes.

## Out of Scope
- Regenerating or modifying the combined `22_mcp_all` document.
- Changing the File delete intent and completion audit policy.
- Agent Layer 1 audit behavior.

## Dependencies
- The owner decision is required before any policy-changing code edit.
- If mandatory outcome propagation is selected, coordinate with issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md; the final `applied_audit_failed` wording follows issues/20261130-093455_filemcp003_applied-audit-failed-outcome.md.
- Edits documents also edited by issues/20261130-093453_filemcp001_file-tool-request-contract.md, issues/20261130-093454_filemcp002_file-protection-docs-correction.md, and issues/20261130-093456_filemcp004_file-posture-config-docs.md; serialize or rebase.
- No open issue or in-flight plan touched these documents when this issue was filed (checked on 2026-11-30).
- Blocks the File write audit migration in `issues/20261201-182228_auditsql003_audit-emission-migration.md`: whether the File write dedicated audit is mandatory evidence or best-effort determines how it moves to the Audit Writer (coordination decision, 2026-12-01).

## Unresolved Questions
- `不明`: whether the owner decides File write Layer 3 is mandatory evidence or best-effort supplemental observability.
- `不明`: whether the audit guide actually contradicts itself on Layer 2 destinations, and whether the generic/classified outcome separation is missing.
- `不明`: the location of the audit retention and rotation runbook and the File write production deployment settings.

## AI Implementation Instruction
Do not start a policy-changing edit until the owner decision is recorded; if it is missing, stop and report what is missing. Verify each documentation claim against code and tests first, and record claims that cannot be reproduced instead of inventing fixes. Keep changes minimal and report changed files, commands, results, and any criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-093457
- **Related target files**: `docs/22_mcp/mcp_02_03_audit-logging-and-errors.md`, `docs/22_mcp/mcp_06_05_reading-audit-logs.md`, `docs/22_mcp/mcp_04_02_file-write-file-delete-shell.md`, `docs/91_security/security_02_high-risk-tool-common-policy.md`, `docs/22_mcp/mcp_06_13_pre-production-fail-open-checklist.md`, `scripts/mcp_servers/file/write_service.py`
