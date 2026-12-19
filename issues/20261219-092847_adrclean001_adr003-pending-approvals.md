# Obtain or record owner approval for the three pending ADR-003 decision amendments (AAL-021, AAL-022, AAL-023)

## Priority
Medium

## Summary
ADR-003 states Decision Details 15, 16, and 17 as current behavior, while its Approval section and the governance Approval Ledger still mark the three related amendments as pending with no approver and no date. Obtain the repository owner's decision on each item and make the ADR text, its Approval section, and the ledger agree. Without approval, leave each item explicitly blocked; do not promote it.

## Background
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` carries three `Current Decision Approval (pending)` entries: the severity correction of Decision Detail 15 (a Drift finding aborts startup), Decision Detail 16 (Security Posture exclusion from `RuntimeToolRegistry` and its startup consequence), and Decision Detail 17 (dynamic health hints are advisory error metadata). Each entry says there is no approval record (Explicit in docs).
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` Active Items lists AAL-021, AAL-022, and AAL-023 for ADR-003 with `Approver: Not recorded` and `Date: Not recorded` (Explicit in docs).
- The runtime already behaves as the three decisions describe: the startup drift check is fatal in `scripts/agent/services/routing_drift.py` and `scripts/agent/services/mcp_tool_discovery.py`, and `RuntimeToolRegistry` is the routing source (Strongly implied by code; not re-traced in this issue). Behavior is evidence of what runs, not of what the owner approved.
- Checked and excluded: the ADR-008 amendment of 2026-12-06 is already approved by the repository owner (its Approval entry cites a maintainer statement), and the ADR-012 `dry_run` amendment of 2026-12-12 is approved; neither is part of this issue (Explicit in docs).
- Related archived work: `issues/done/20261210-093032_adrstat001_audit-writer-status-drift.md` corrected unrelated status wording and left pending amendments untouched.

## Problem
Normative ADR-003 text and its approval evidence disagree: an implementer cannot tell whether Decision Details 15-17 are binding decisions or proposals. Removing the pending markers without approval would falsify governance evidence; leaving them indefinitely keeps the contradiction.

## Reason for Change
The three entries have been open without an owner decision while the code already depends on them, so later ADR edits keep having to work around an unresolved approval state. No runtime defect is claimed; this is a governance-evidence gap. Timing is not urgent, and it is Medium because it is a non-critical documentation and ledger mismatch.

## Implementation Intent
Treat this as a decision-recording task. Put one decision question per item to the repository owner, with the exact decision text and the code evidence. On approval, record it in the way the ADR governance defines (task-level approval decision or Approval Record), and update the ADR Approval section and the ledger entry together. On rejection or silence, keep the item pending and add the blocker. Preserve Alternatives Considered, Approval Records, and Withdrawn history.

## Target Files or Areas
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
- `docs/10_adr/adr_01_index.md`
- `config/adr_authority.toml`
- `docs/22_mcp/mcp_03_02_tool-registry.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, and `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` (documents that restate the routing, drift, or posture decisions; check only)

## Required Changes
- For each of AAL-021, AAL-022, and AAL-023, state the decision text, the code and test evidence, and the question put to the owner.
- Record the owner's answer in the ADR-003 Approval section and the governance ledger in the same change, or record the blocker when no answer exists.
- Fix the documents that restate Decision Details 15-17: the ADR index row for ADR-003 INV-04, the routing statement in `mcp_03_02_tool-registry.md`, the routing-fallback item in ADR-004, and the posture row in ADR-014. List each as aligned with the recorded status or intentionally kept, and word each restatement so it does not present a pending item as an approved rule.
- Regenerate any generated index or authority section from its source generator if the change touches one; do not hand-edit a guarded block.
- Re-run the ADR checkers and report the commands and results.

## Constraints
- MUST NOT mark an item approved without an owner statement; the code behavior alone is not approval.
- MUST NOT remove Approval Records, Alternatives Considered, or Withdrawn history.
- MUST NOT change Decision or Invariant wording beyond what an approved decision states.
- No implementation, configuration value, or line-number citation is added to the ADR (`skills/DESIGN.md` Shared Vocabulary).

## Acceptance Criteria
- Each of the three items has an explicit status (approved with evidence, or blocked with a stated reason) in both the ADR and the ledger, and the two agree.
- `uv run python tools/check_adr_authority.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_structure.py` report no ERROR, and `uv run python tools/run_validation_gates.py` passes for the changed files.
- No pending item is turned into an accepted rule without a recorded owner decision.
- Every document that restates Decision Details 15-17 is listed as aligned or intentionally kept, and none states a pending item as approved.

## Testing Expectations
Not required: documentation and ledger only. Run the ADR checkers and the validation gate named above.

## Documentation Impact
Yes. Approval status, decision ownership, and blockers are recorded in ADR-003 and the governance ledger, and the restating documents (ADR index, MCP tool-registry document, ADR-004, ADR-014) are aligned with that status. No new design content is added.

## Out of Scope
- Changing runtime behavior, tests, or `scripts/`.
- The ADR-008 and ADR-012 amendments, which are already approved.
- Editorial cleanup of ADR-003 beyond the three approval entries.

## Dependencies
N/A: none. No open issue or plan under `issues/` or `plans/` covers these entries.

## Unresolved Questions
- Does the owner approve Decision Details 15, 16, and 17 as written? (不明: no approval evidence exists in the repository.)
- Which approval form does the governance policy require for each (task-level decision or formal Approval Record)? (Needs confirmation against `docs/00_governance/governance_01_documentation-policy.md`.)

## AI Implementation Instruction
Do not invent an approval, an approver, or a date. If the owner has not answered, finish only the decision write-up and mark the items blocked. Change only the files listed. Stop and report any conflict between the ADR text and the ledger that this issue did not anticipate.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261219-092847
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_01_index.md`, `config/adr_authority.toml`
