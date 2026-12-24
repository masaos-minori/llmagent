# Obtain the owner's decision on ten pending ADR approvals (AAL-021 to 023, 044 to 050)

## Priority
Medium

## Summary
Ten decision-text changes await the repository owner's approval. Collect one statement (approver role, date, reference, and the AAL numbers approved or rejected) and apply it to the ADRs and the ledger.

## Background
- The ledger `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Part 5 lists AAL-021, 022, 023 (ADR-003 Decision Details 15 to 17), AAL-044 (ADR-008 audit column), and AAL-045 to 050 (ADR-012, ADR-008, ADR-001, ADR-006, ADR-019, ADR-008 amendments written on 2026-12-24).
- The owner decision for AAL-021 to 023 was requested on 2026-12-19 and not given (ledger sentence in Part 5).
- Review result for AAL-021 to 023 and AAL-044: the approved text matches the implementation and tests (Explicit in code / Verified by test, cited, not re-run): drift is always FATAL in `scripts/agent/services/mcp_tool_discovery.py` with `tests/agent/test_startup_severity_classification.py`; `allowed_server_keys` in `scripts/agent/services/mcp_health.py` with `tests/agent/test_mcp_health_posture.py`; `availability_hint` in `scripts/shared/transport_dto.py` is optional; `scripts/audit_store/maintenance_backup.py` uses `connection.backup()` and verifies identity row, hash chain, and stream heads.
- The open Plan procedures that carry the edits are `implementations/20261224-102849_01_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md` (Blocked), `implementations/20261224-102849_02_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md`, `implementations/20261224-102849_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md`, and `implementations/20261224-102849_04_docs_10_adr_adr_01_index.md.md` (Blocked).
- Adversarial verification (2026-12-24, issue-to-plan): the ten pending bullets and ten ledger entries match (`rg -n "Current Decision Approval \(pending\)" docs/10_adr` and `rg -c "^#### AAL-" docs/00_governance/governance_03_issue-and-uncertainty-management.md`). The open procedures above already carry the AAL-021 to 023 and AAL-044 edits; this issue adds AAL-045 to 050 and the owner input, so its Plan must reuse those procedures instead of duplicating them.

## Problem
Until the owner states approval, ten decision-text changes stay in pending form and the ledger keeps the blocked sentence; the pending state accumulates with each ADR amendment.

## Reason for Change
Pending approvals are tracked instead of treated as approved, but an unanswered request of 2026-12-19 shows the backlog does not shrink on its own. Nothing is broken today; the cost is governance noise and delayed closure.

## Implementation Intent
Recommended: approve AAL-021, 022, 023, and 044 as written, because text and implementation agree. Decide AAL-045 to 050 on their merits (each is a narrowing or wording correction written on 2026-12-24). Then, per approved entry, replace the pending bullet by the minimal approval form of `governance_01` (Acceptance Evidence Standard) using the owner-stated role, date, and reference, and remove the ledger entry. Per rejected entry, revert the decision text and remove the entry. The implementer writes no approval text and no date the owner did not state.

## Target Files or Areas
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
- `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`
- `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`
- `docs/10_adr/adr_01_index.md` (the ADR-003 INV-04 "approval pending, AAL-021" marker)
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

## Required Changes
- Collect the owner statement (approver as a role, date, reference, AAL numbers, approve or reject).
- Apply it to the eight files above, finishing the Blocked implementation procedures named in Background.
- Remove the blocked sentence in Part 5 once AAL-021 to 023 are resolved.

## Constraints
- Approvals are recorded by role, never by a personal name.
- `tools/check_adr_preservation.py` always errors on Approval changes and is not a gate; review the diff by hand.

## Acceptance Criteria
- `rg -n "Current Decision Approval \(pending\)" docs/10_adr` lists none of the ten ledger IDs after the decision.
- Part 5 of the ledger has no entry for a resolved ID.
- `uv run python tools/check_adr_structure.py`, `uv run python tools/check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Testing Expectations
Documentation checks only; re-run the cited tests of AAL-021 to 023 and 044 once before approving (not run in this review).

## Documentation Impact
Eight documents change in the Approval Record and ledger form only.

## Out of Scope
- Any change to the decision text beyond reverting a rejected one.
- The wording clarification of Decision Detail 16 (separate issue).

## Dependencies
- depends on the open procedures `implementations/20261224-102849_01_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md` to `implementations/20261224-102849_04_docs_10_adr_adr_01_index.md.md`: this issue supplies the owner input they wait for.
- blocks issues/20261224-113005_adrfu004_adr003-dd16-wording.md (order: this issue first).

## Unresolved Questions
- The owner's decision, approver role, date, and reference for each of the ten entries are 不明.
- Whether `/opt/llm` runs the behavior the ADRs describe is Needs confirmation (the host cannot reach the deployment).

## AI Implementation Instruction
Do not write approval text, approvers, or dates that the owner did not state. Apply only the owner's statement. Stop and ask if a statement is incomplete.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261224-113006
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
