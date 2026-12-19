## Goal
- Obtain the repository owner's decision on the three pending ADR-003 amendments (AAL-021, AAL-022, AAL-023) and make the ADR-003 text, its Approval section, and the governance ledger agree; without an owner statement, leave each item explicitly blocked with its reason and do not promote it. The documents that restate Decision Details 15-17 are reworded so none presents a pending item as an approved rule.

## Priority
Medium

## Scope
- **In-Scope**: one decision write-up per item (decision text, code and test evidence, the question put to the owner); recording the owner's answer in the ADR-003 `### Approval Record` and the ledger in the same change, or the blocker when no answer exists; rewording the four restating documents
- **Out-of-Scope**: runtime behavior, tests, and `scripts/`; the ADR-008 and ADR-012 amendments (already approved); editorial cleanup of ADR-003 beyond the three approval entries; wording of any Decision or Invariant beyond what an approved decision states
- **Dependencies**: N/A: none (no open Issue or Plan covers these three entries; the capability-contract Issue edits ADR-003 later and orders itself after this Plan)
  - **Depends on**: N/A: none

## Background
Measured on 2026-12-19 against the checkout:
- `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` carries three `Current Decision Approval (pending)` bullets (lines 489-491) for Decision Detail 15 (a Drift finding aborts startup, `AAL-021`), Decision Detail 16 (Security Posture exclusion from `RuntimeToolRegistry` and its startup consequence, `AAL-022`), and Decision Detail 17 (dynamic health hints are advisory error metadata, `AAL-023`); each says no approval record exists. The Decision Details themselves are numbered items 15, 16, and 17 in the Decision section.
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md` lists `AAL-021`, `AAL-022`, and `AAL-023` under Active Items (lines 538-562) with `Approver: Not recorded` and `Date: Not recorded`. Its Rules (line 530 onward) say an implementer MUST NOT write approval text or an entry for a past approval, and that an entry is removed once its approval is recorded in the ADR's `### Approval Record`.
- `docs/00_governance/governance_01_documentation-policy.md` "ADR Acceptance Evidence Standard" (line 297) defines the two accepted forms (named Approval Record, or task-level approval decision) and states that a commit, merge, Git history, or the state of the repository is never approval evidence. Its Change Protocol line (355) says the approval is recorded as an `### Approval Record` bullet, the pending bullet and its ledger entry are removed in the same change, and the affected documents are updated.
- Runtime behavior matches the three decisions: `scripts/agent/services/mcp_tool_discovery.py` reports duplicate and drift findings as `FATAL`. That is evidence of what runs, not of what the owner approved (checked in Step 2).
- Restating documents found in Step 3: `docs/10_adr/adr_01_index.md` line 201 (the `ADR-003 INV-04 (Decision Detail #15)` verification row); `docs/22_mcp/mcp_03_02_tool-registry.md` ("A detected drift at startup is FATAL and aborts startup (no toggle)" under Drift validation); `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` line 117 (cites Decision Detail #15 as the definition of the permitted static-registry use); `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` line 141 (cites Decision Detail #16 for the exclusion of an unaccepted posture). `config/adr_authority.toml` assigns routing and registry authority to ADR-003 and is evidence only.

## Problem
Normative ADR-003 text states Decision Details 15-17 as current behavior while its approval evidence says they are pending, so an implementer cannot tell whether they are binding decisions or proposals. Removing the pending markers without approval would falsify governance evidence; leaving them indefinitely keeps the contradiction.

## Reason for Change
The three entries have been open without an owner decision while the code already depends on them, so later ADR edits keep working around an unresolved approval state. No runtime defect is claimed; this is a governance-evidence gap, Medium because it is a non-critical documentation and ledger mismatch.

## Implementation Intent
A decision-recording task. Put one decision question per item to the owner with the exact decision text and the code evidence. On approval, record it in the form the governance defines (task-level approval decision or named Approval Record), remove the pending bullet and the ledger entry together, and update the affected documents. On rejection or silence, keep the item pending and add the blocker. Preserve Alternatives Considered, Approval Records, and Withdrawn history.

## Requirements
- `REQ-001`: for each of `AAL-021`, `AAL-022`, and `AAL-023`, a write-up states the decision text, the code and test evidence, and the question put to the owner; it is recorded in the procedure's Execution Status Notes and the final report, and quotes the ADR-003 Decision Detail verbatim.
- `REQ-002`: the owner's answer is recorded in the ADR-003 `### Approval Record` and the ledger in the same change, or the blocker is recorded when no answer exists; no approver, date, or approval text is written without an owner statement, and each of the three items has an explicit status (approved with evidence, or blocked with a stated reason) in both documents, and the two agree.
- `REQ-003`: each of the four restating documents is listed as aligned with the recorded status or intentionally kept, and is reworded where it presents a pending item as an approved rule; no implementation, configuration value, or line-number citation is added.
- `REQ-004`: Approval Records, Alternatives Considered, and Withdrawn history are preserved, and no generated block is hand-edited.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify: record the owner's decision in `### Approval Record` and remove each approved item's pending bullet, or keep the bullet and add the blocker | The three pending bullets (lines 489-491) contradict the Decision Details 15-17 stated as current | `REQ-001`, `REQ-002`, `REQ-004`; AC-1, AC-2, AC-4 | Lines 489-491 hold the pending bullets citing `AAL-021` to `AAL-023`; Decision items 15, 16, 17 state the decisions; `uv run python tools/check_adr_structure.py` requires each pending bullet to cite a ledger entry (checked in Step 3) | `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_authority.py`; no pytest names this text | Verified |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify: remove the ledger entry of each approved item, or keep it and record the blocker | The ledger must agree with the ADR; entries stay `Not recorded` until the maintainer states them | `REQ-002`; AC-1, AC-2 | Active Items `AAL-021` to `AAL-023` at lines 538-562 with `Approver: Not recorded`; Rules at line 530 onward (checked in Step 3) | `tools/check_adr_structure.py` (every cited ID has an entry); `tools/run_validation_gates.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: reword the `ADR-003 INV-04 (Decision Detail #15)` verification row only if it presents the pending decision as approved; otherwise record it as intentionally kept | A verification row restating Decision Detail 15 must match the recorded status | `REQ-003`; AC-3 | Line 201 states that startup Drift validation uses the static `ToolRegistry` as input, Confirmed with four tests (checked in Step 3) | `tools/check_adr_invariant_matrix.py` (cited test paths exist) | Verified |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify: reword the Drift validation startup statement only if it presents Decision Detail 15 as an approved rule; otherwise record it as intentionally kept | The document restates the fatal-drift behavior | `REQ-003`; AC-3 | "A detected drift at startup is FATAL and aborts startup (no toggle)" under `### Drift validation` (checked in Step 3) | `tools/check_docs_structure.py`, `tools/run_validation_gates.py` | Verified |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Modify: reword the item that cites Decision Detail #15 only if it presents the pending decision as approved; otherwise record it as intentionally kept | ADR-004 item 23 relies on Decision Detail 15 for the permitted static-registry use | `REQ-003`; AC-3 | Line 117 ends "defined by ADR-003 Decision Detail #15" (checked in Step 3) | `tools/check_adr_structure.py`, `tools/check_adr_preservation.py` | Verified |
| `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | Modify: reword the posture row only if it presents Decision Detail 16 as approved; otherwise record it as intentionally kept | ADR-014 restates the posture exclusion | `REQ-003`; AC-3 | Line 141 states "a server whose posture is not accepted has no `RuntimeToolRegistry` entry (ADR-003 Decision Detail #16)" (checked in Step 3) | `tools/check_adr_structure.py`, `tools/check_adr_preservation.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Acceptance Evidence Standard and Change Protocol define the accepted approval forms and the same-change rule | `REQ-002` |
| `config/adr_authority.toml` | Assigns routing and registry authority to ADR-003; confirms which ADR owns the decisions (evidence only, not changed) | `REQ-003` |
| `scripts/agent/services/mcp_tool_discovery.py` | Code evidence for the fatal findings of Decision Detail 15 and the registry exclusion | `REQ-001` |
| `scripts/agent/services/routing_drift.py` | Code evidence for the startup drift check | `REQ-001` |
| `tests/agent/shared/test_startup_validation_pipeline.py` | Test evidence cited by the INV-04 row | `REQ-001` |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-002`): each of `AAL-021` to `AAL-023` has a write-up and an explicit status (approved with evidence, or blocked with a stated reason) in both the ADR and the ledger, and the two agree.
- AC-2 (`REQ-002`, `REQ-004`): no item is marked approved without a recorded owner statement; Approval Records, Alternatives Considered, and Withdrawn history are unchanged.
- AC-3 (`REQ-003`): each of the four restating documents is listed as aligned or intentionally kept, and none states a pending item as approved.
- AC-4 (all): `uv run python tools/check_adr_authority.py`, `tools/check_adr_preservation.py`, and `tools/check_adr_structure.py` report no ERROR, and `uv run python tools/run_validation_gates.py` passes for the changed files.

## Tests
- No test is added or changed: documentation and ledger only (the Issue's Testing Expectations).
- The ADR checkers and `uv run python tools/run_validation_gates.py` (AC-4) are the verification.

## Documentation Impact
Yes. Approval status, decision ownership, and blockers are recorded in the ADR-003 document and the governance ledger (`REQ-002`); the ADR index, the MCP tool-registry document, ADR-004, and ADR-014 are aligned with the recorded status (`REQ-003`). No new design content is added. `docs/00_index.md` is not changed.

## Assumptions
- Plan Step 8b overlap judgment: this Plan is the first of four Plans that edit ADR documents; the sequencing against the others is recorded in their `Depends on` bullets, not here.
- An owner statement for each item is given in the form `governance_01` accepts; this Plan does not choose the form (`UNK-02`).
- The four restating documents cite the decisions rather than state them as new rules, so the likely result is `intentionally kept` for most; the procedure records the judgment per document.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner approves Decision Details 15, 16, and 17 as written | No approval evidence exists in the repository | The procedure presents the three questions and stops for the owner's answer; with no answer the items stay pending with the blocker recorded, and the same files change either way | False |
| UNK-02 | Which approval form (task-level decision or named Approval Record) the governance requires for each item | Confirmation against `governance_01` "ADR Acceptance Evidence Standard" | Both forms are allowed there; the owner's statement picks one and the procedure records it in that form | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | Modify | Medium: normative ADR for routing authority; approval section only | 9 | High (100% single author) | not applicable (rsynced) |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low: ledger entries only | 61 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low: one verification row at most | 29 | High (100% single author) | not applicable (rsynced) |
| `docs/22_mcp/mcp_03_02_tool-registry.md` | Modify | Low: one sentence at most | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | Modify | Low: one item at most | 13 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | Modify | Low: one table row at most | 5 | High (100% single author) | not applicable (rsynced) |

## Design
- Decision write-up first, edits second: the three questions use the Decision Detail text verbatim and name the code and test evidence, so the owner decides on facts, not on running behavior. Each item is independent: an answer for one does not promote the others.
- Approval path per item: add the `### Approval Record` bullet in the minimal form of `governance_01` (decision approved, approver role, date, result), remove the item's pending bullet and its ledger entry in the same change. Blocked path: keep both and add the stated reason to the ledger entry's wording; the ADR text is not changed.
- Restating documents: reword a restatement only where it presents the pending decision as an approved rule (for example by citing the ADR-003 decision as pending until `AAL-021` closes); otherwise list it as intentionally kept in the final report. No implementation, configuration value, or line-number citation is added to any ADR (`skills/DESIGN.md` Shared Vocabulary).
- Architecture analysis: `N/A: no Python target file`. Dependency graphing: the six rows are documents; the order is ADR-003, ledger, then the four restating documents. Historical analysis: churn is in the `Affected areas` table. Operational dependency inspection: `N/A: no service, port, database, or package`. Consumer scan: `not affected` (no symbol, schema, or constant changes). Predictable fallout (checked in Step 3): module size `not affected` (no code); skill size `not affected` (no covered file); pinned counts, no test pins this text; tool inventory `not affected`; generated blocks, none touched (the `adr_01_index.md` row is not inside a guarded block).

## Implementation steps
1. **Phase 1: Decision write-up (read-only)**
   - [ ] For `AAL-021`, `AAL-022`, and `AAL-023`, state the decision text, the code and test evidence, and the question, and record them in the procedure notes (`REQ-001`; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
2. **Phase 2: Owner decision and records**
   - [ ] Put the three questions to the owner; record each answer in the ADR-003 `### Approval Record` and remove the approved pending bullet, or keep it and record the blocker; stop and report when no answer exists (`REQ-002`, `REQ-004`; `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`)
   - [ ] Remove each approved ledger entry, or keep it with the blocker, in the same change (`REQ-002`; `docs/00_governance/governance_03_issue-and-uncertainty-management.md`)
3. **Phase 3: Restating documents**
   - [ ] Review the four restating documents against the recorded status, reword where a pending item reads as approved, and list each as aligned or intentionally kept (`REQ-003`; `docs/10_adr/adr_01_index.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`)
4. **Phase 4: Verification**
   - [ ] Run the three ADR checkers and `tools/run_validation_gates.py`, and confirm `git diff --name-only` lists only the six target files. No deploy step: no `scripts/` or `config/` file changes (`REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| ADR-003 and the governance ledger | ADR structure and ledger agreement | `uv run python tools/check_adr_structure.py` | no ERROR (AC-4) |
| ADR documents | Preservation of decisions and approval records | `uv run python tools/check_adr_preservation.py` | no ERROR (AC-2, AC-4) |
| ADR documents | Authority assignment | `uv run python tools/check_adr_authority.py` | no ERROR (AC-4) |
| all six rows | Whole-diff gate | `uv run python tools/run_validation_gates.py` | every applicable gate passes (AC-4) |
| all six rows | Diff scope | `git diff --name-only` | only the six target files (AC-4) |

- Validation baseline (checked in Step 5): `N/A: no Python target`.

## Risks
- **Risk**: an item is marked approved without an owner statement (likelihood: low; impact: falsified governance evidence) → **Mitigation**: `REQ-002` and AC-2 forbid it, the procedure stops when no answer exists, and `AI Implementation Instruction` of the Issue forbids inventing an approver or date.
- **Risk**: removing a pending bullet without its ledger entry (or the reverse) fails `tools/check_adr_structure.py` → **Mitigation**: both are edited in the same step and AC-1 requires them to agree.
- **Risk**: rewording a restatement changes a Decision or Invariant → **Mitigation**: only the restating sentence is reworded, and `tools/check_adr_preservation.py` runs as AC-4.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write up the decision text, evidence, and question for AAL-021, AAL-022, and AAL-023 | Completed | — | 20261219-211309 |  |
| 2 | Record the owner's answers in ADR-003 and the ledger, or the blockers | Completed | — | 20261219-211309 |  |
| 3 | Review and reword the four restating documents | Completed | — | 20261219-211309 |  |
| 4 | Run the ADR checkers and the validation gates and confirm the diff scope | Completed | — | — | All six procedures verified: ADR checkers, check_adr_preservation, run_validation_gates.py Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-204139_1_docs_10_adr_adr_02_02_003_agent-runtime-tool-registry-routing-authority.md.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261219-204139_2_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 2 | Procedure | Completed | — | — |
| implementations/20261219-204139_3_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-204139_4_docs_22_mcp_mcp_03_02_tool-registry.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-204139_5_docs_10_adr_adr_02_01_004_platform-environment-failure-handling-policy.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-204139_6_docs_10_adr_adr_02_02_014_agent-control-plane-responsibility-boundaries.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-092847_adrclean001_adr003-pending-approvals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-203704
- **Evidence revision**: 82604abfe4513f67a2ed55254741e440f6fc26d0
- **Related target files**: `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md`, `docs/00_governance/governance_03_issue-and-uncertainty-management.md`, `docs/10_adr/adr_01_index.md`, `docs/22_mcp/mcp_03_02_tool-registry.md`, `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`, `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 |  | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1, 2 | AC-1, AC-2, AC-4 | N/A |  |
| REQ-002 |  | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1, 2 | AC-1, AC-2, AC-4 | N/A |  |
| REQ-004 |  | `docs/10_adr/adr_02_02_003_agent-runtime-tool-registry-routing-authority.md` | 1, 2 | AC-1, AC-2, AC-4 | N/A |  |
| REQ-002 |  | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 2 | AC-1, AC-2 | N/A |  |
| REQ-003 |  | `docs/10_adr/adr_01_index.md` | 3 | AC-3 | N/A |  |
| REQ-003 |  | `docs/22_mcp/mcp_03_02_tool-registry.md` | 3 | AC-3 | N/A |  |
| REQ-003 |  | `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md` | 3 | AC-3 | N/A |  |
| REQ-003 |  | `docs/10_adr/adr_02_02_014_agent-control-plane-responsibility-boundaries.md` | 3 | AC-3 | N/A |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-204139 -->
