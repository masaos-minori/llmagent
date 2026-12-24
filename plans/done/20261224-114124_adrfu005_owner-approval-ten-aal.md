## Goal
- Record the repository owner's decision on the six pending amendments AAL-045 to AAL-050 and close their ledger entries; the four older entries (AAL-021, 022, 023, 044) stay with the open procedures of the earlier approval Plan.

## Priority
Medium

## Scope
- **In-Scope**: Collecting one owner statement for ten ledger IDs; applying the statement for AAL-045 to AAL-050 to ADR-012, ADR-008, ADR-001, ADR-006, ADR-019 and the governance ledger.
- **Out-of-Scope**: Decision text changes other than reverting a rejected amendment; the AAL-021 to 023 and AAL-044 edits (carried by the open procedures of the earlier approval Plan); the Decision Detail 16 wording issue.
- **Dependencies**: The AAL-021 to 023 and AAL-044 edits are carried by the open procedures of the earlier approval Plan; both close their own ledger entries in the same file (compatible overlap, each removes different entries).
  - **Depends on**: plans/done/20261224-100244_adrrev003_owner-approval-aal-backup.md | phase all | its open procedures take the same owner statement for AAL-021, 022, 023, 044; the owner is asked once for all ten IDs.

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
The owner is asked once for all ten IDs. Recommendation to present: approve AAL-021, 022, 023, 044 as written (text and implementation agree); decide AAL-045 to 050 on their merits (each narrows or corrects text written on 2026-12-24). The implementer applies only what the owner states: approver role, date, reference, and approve or reject per ID. An approval is recorded in the ADR Approval Record by role; a rejection reverts the amendment text. The ledger entry of each resolved ID is removed.

## Requirements
- `REQ-001`: The owner statement for AAL-045 to AAL-050 (role, date, reference, approve or reject) is obtained before any edit.
- `REQ-002`: Each approved entry is recorded in its ADR Approval Record from the owner statement and its pending bullet is removed; each rejected entry's amendment is reverted.
- `REQ-003`: The ledger entries AAL-045 to AAL-050 are removed once resolved.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify the Approval Record for AAL-045. | Pending bullet at line 210. | `REQ-002`, `AC-2` | `rg -n "AAL-045" docs/10_adr` (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify the Approval Record for AAL-046 and AAL-050. | Pending bullets at lines 432 and 433. | `REQ-002`, `AC-2` | Same search (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify the Approval Record for AAL-047. | Pending bullet at line 267. | `REQ-002`, `AC-2` | Same search (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify the Approval Record for AAL-048. | Pending bullet at line 369. | `REQ-002`, `AC-2` | Same search (checked in Step 3) | N/A: documentation | Verified |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify the Approval Record for AAL-049. | Pending bullet at line 191. | `REQ-002`, `AC-2` | Same search (checked in Step 3) | N/A: documentation | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify Part 5 by removing the resolved ledger entries AAL-045 to AAL-050. | Resolved entries are removed (Part 5 Rules). | `REQ-003`, `AC-3` | `rg -c "^#### AAL-"` reports ten entries today (checked in Step 3) | N/A: documentation | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-governance.md` | Acceptance Evidence Standard for the recorded approval form. | `REQ-002` |
| `implementations/20261224-102849_03_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md` | Same ledger file; removes AAL-021, 022, 023, 044. | `REQ-003` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): the owner statement names role, date, reference, and approve or reject for each of AAL-045 to AAL-050 before Phase 2 starts.
- `AC-2` (`REQ-002`): `rg -n "AAL-04[5-9]|AAL-050" docs/10_adr` shows no pending bullet; each approval line carries the owner-stated role and date; the diff writes no name, date, or role the owner did not state.
- `AC-3` (`REQ-003`): `rg -n "^#### AAL-04[5-9]|^#### AAL-050" docs/00_governance` has no hit; `uv run python tools/check_adr_structure.py`, `check_adr_reference.py`, and `uv run python tools/run_validation_gates.py` pass.

## Tests
- `REQ-002`, `REQ-003`: documentation checks only; the `rg` searches and the ADR checkers. `tools/check_adr_preservation.py` always errors on Approval changes and is reviewed by hand, not as a gate.

## Documentation Impact
- Five ADR Approval Records and the governance ledger change (`REQ-002`, `REQ-003`); no other document.

## Assumptions
- Approvals are recorded by role, never by personal name.
- A rejected amendment is reverted to the previous approved text from git history.
- Compatible overlap on ADR-008 with the INV-19 citation Plan (Step 8b judgment): that Plan edits the Verification Automated Tests row, this Plan edits only Approval Record bullets; no shared line.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | The owner's decision, approver role, date, and reference for AAL-045 to AAL-050. | No owner statement. | Owner states them; Phase 1 does not start before. | False |
| UNK-02 | Whether `/opt/llm` runs the behavior the amended ADRs describe. | The host cannot reach the deployment. | Owner check; not needed for recording an approval. | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | Modify | Low | N/A | N/A | none |
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | Modify | Low | N/A | N/A | none |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | none |

## Design
- Decision: one owner request for ten IDs; the four older IDs stay with their open procedures to avoid two edits of the same text. Rejected: a second set of procedures for AAL-021 to 044 (duplicate work).
- Path A: documentation only; no interface change (checked in Step 3).
- Consumer scan: not applicable.

## Implementation steps
1. **Phase 1: Owner decision input**
   - [ ] Present the ten IDs with the recommendation and obtain role, date, reference, and approve or reject for each (`REQ-001`; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`).
2. **Phase 2: ADR Approval Records**
   - [ ] Update the Approval Record for AAL-045 ordered by the owner decision (`REQ-002`; `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md`).
   - [ ] Update the Approval Record for AAL-046 and AAL-050 ordered by the owner decision (`REQ-002`; `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`).
   - [ ] Update the Approval Record for AAL-047 ordered by the owner decision (`REQ-002`; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`).
   - [ ] Update the Approval Record for AAL-048 ordered by the owner decision (`REQ-002`; `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md`).
   - [ ] Update the Approval Record for AAL-049 ordered by the owner decision (`REQ-002`; `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`).
3. **Phase 3: Ledger**
   - [ ] Update Part 5 by removing the resolved entries AAL-045 to AAL-050 (`REQ-003`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).
4. **Phase 4: Verification**
   - [ ] Run the ADR checkers and `uv run python tools/run_validation_gates.py`; no deploy step (documentation only; `REQ-003`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`).

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| ADR files and ledger | Documentation checks | `uv run python tools/check_adr_structure.py` and `uv run python tools/run_validation_gates.py` | Pass | Not run on host: no change exists at plan time; hand off to code-implementation |

## Risks
- **Risk**: approval text is written without an owner statement → **Mitigation**: Phase 1 gate; the implementer writes no role, date, or name the owner did not state.
- **Risk**: two Plans edit the same ledger file → **Mitigation**: each removes different entries; apply with `git fetch` and a diff check.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Obtain the owner statement | Completed | — | — |  |
| 2 | Record approvals or revert in the five ADRs | Completed | — | 20261224-121203 |  |
| 3 | Remove resolved ledger entries | Completed | — | 20261224-121203 |  |
| 4 | Verification | Completed | — | — |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-115238_01_docs_10_adr_adr_02_03_012_mcp-git-server-side-write-enforcement.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261224-115238_02_docs_10_adr_adr_02_05_008_db-sqlite-store-separation.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-115238_03_docs_10_adr_adr_02_02_001_agent-workflow-engine-mandatory.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-115238_04_docs_10_adr_adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-115238_05_docs_10_adr_adr_02_01_019_platform-small-file-merge-policy.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261224-115238_06_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 3,4 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-113006_adrfu005_owner-approval-ten-aal.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-114124
- **Evidence revision**: c5de57c46ca23cb3a6bf13f01b1abb5879c2a22e
- **Related target files**: {paths} — the full list of `File Path` values from
  `Implementation Target Files` above, once `Frozen`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_03_012_mcp-git-server-side-write-enforcement.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_04_006_eventbus-sqlite-persistence-and-sse-delivery.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-002 | Issue Required Changes, Implementation Intent | `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | 2 | AC-2 | N/A: documentation only | Confirmed by repository evidence |
| REQ-003 | Issue Required Changes, Acceptance Criteria | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1, 3, 4 | AC-3 | N/A: documentation only | Confirmed by repository evidence |
| REQ-001 | Issue Required Changes, Acceptance Criteria | N/A: verification only, no file row | 1 | AC-1 | N/A: documentation only | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-115238 -->
