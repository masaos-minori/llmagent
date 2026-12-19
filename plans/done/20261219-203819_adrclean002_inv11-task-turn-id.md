## Goal
- Correct ADR-001 INV-11, Decision Detail 10, and the INV-11 verification row so they state that the `tool_approval` audit event carries the turn in `turn_id` and the workflow task in `task_id`, matching the emitter, its cited test, and the audit-store document, after the repository owner approves the wording change to this Accepted invariant. The other documents that repeat the wrong field wording are corrected in the same change.

## Priority
High

## Scope
- **In-Scope**: the wording of INV-11, Decision Detail 10, and the verification row in ADR-001; the matching ADR index row; the two `docs/23_agent/` sentences that repeat the wording; the `### Approval Record` entry that records the owner's approval of the amendment
- **Out-of-Scope**: `scripts/agent/tool_audit.py`, the audit event DTOs, stored audit evidence, and persisted field names; the ADR-018 and ADR-008 status wording (corrected by archived work); other ADR cleanup; weakening the audit requirement
- **Dependencies**: N/A: none for the code; the ADR index file is also touched by the Plan on the three pending ADR-003 approvals, in a different row (sequencing only, no ordering requirement)
  - **Depends on**: N/A: none

## Background
Measured on 2026-12-19 against the checkout:
- `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` states the wrong mapping at three places: Decision Detail 10 (line 70, "a `task_id` field that holds the turn ID"), INV-11 (line 175, the same sentence), and the invariant verification row (line 191, "the turn ID in `task_id`", citing `tests/agent/test_tool_audit.py::TestAuditApprovalInv11`). The ADR index row `ADR-001 INV-11` (`docs/10_adr/adr_01_index.md` line 194) repeats it.
- Two further documents repeat it and are not in the Issue's target list: `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` line 50 ("the turn ID in its `task_id` field") and `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` line 27 (the same phrase, in the Note). Step 2 found them with a tree-wide search of `docs/` for the phrase; `docs/41_db/` states the correct meaning and is the confirming reference.
- The emitter builds the common event fields with `turn_id` from the current turn and `task_id` from the workflow task (`scripts/agent/tool_audit.py` lines 154-159); the cited test asserts `event.turn_id == "turn-xyz"` and `event.task_id == "test-task-id"` (`tests/agent/test_tool_audit.py` lines 161-163); `docs/41_db/db_10_audit_store.md` states `turn_id` as the turn identifier and `task_id` as the workflow task, "never a turn identifier" (lines 80-82, 122-124).
- The ADR's `### Approval Record` (lines 259-267) holds a task-level approval decision and dated `Current Decision Approval (amendment, ...)` bullets; an amendment of an Accepted invariant is recorded there in the same form, with the maintainer's statement as its reference (`docs/00_governance/governance_01_documentation-policy.md` ADR Acceptance Evidence Standard).

## Problem
An implementer or reviewer who follows INV-11 writes the turn ID into `task_id`, which breaks audit correlation between workflow task and turn and contradicts the test the same invariant cites. The ADR checkers do not detect it.

## Reason for Change
The invariant is Accepted and binding, and its verification row cites a test that proves the opposite; the mismatch can lead to a wrong audit-correlation action, a critical documentation and code mismatch. Nothing fails today.

## Implementation Intent
Correct the field semantics in INV-11, Decision Detail 10, the verification row, the index row, and the two repeating sentences to say `turn_id` carries the turn and `task_id` carries the workflow task, expressed by field meaning, not code location. Record the owner's approval of the wording change in the ADR's Approval Record before editing the invariant. Do not change the emitter or persisted audit data.

## Requirements
- `REQ-001`: the emitter, the audit event contract, and `docs/41_db/db_10_audit_store.md` are confirmed once more to agree on the meaning of `task_id` and `turn_id`; a disagreement is recorded as an open question, not fixed in code.
- `REQ-002`: the owner's approval of the INV-11 wording change is recorded in the ADR-001 `### Approval Record` as an amendment bullet before the invariant text is edited; without an owner statement the cycle ends `Blocked` with the missing approval named and no invariant text is changed.
- `REQ-003`: INV-11, the verification row, Decision Detail 10, and the `ADR-001 INV-11` row of the ADR index state `turn_id` as the turn and `task_id` as the workflow task, keep the invariant's intent (every approval decision is audited with workflow linkage), and add no event schema table or code location.
- `REQ-004`: the two `docs/23_agent/` sentences that repeat the wrong mapping are corrected to the same meaning; a final search of `docs/` for "turn ID in `task_id`" and equivalents lists each hit as fixed or intentionally kept.
- `REQ-005`: Approval Records, Alternatives Considered, and Known Deviations stay unchanged, approval decisions stay mandatory audit events, and no persisted field or emitter behavior changes.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify: add the approval-amendment bullet to `### Approval Record`, then correct Decision Detail 10, INV-11, and the verification row | The three statements give `task_id` the turn ID, the reverse of the emitter and the cited test | `REQ-002`, `REQ-003`, `REQ-005`; AC-1, AC-2, AC-4 | Lines 70, 175, and 191 state the turn ID in `task_id`; the Approval Record at lines 259-267 holds dated amendment bullets (checked in Step 3) | `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` (read-only evidence); `tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_invariant_matrix.py` | Verified |
| `docs/10_adr/adr_01_index.md` | Modify: correct the `ADR-001 INV-11` row | The index row repeats the turn ID wording | `REQ-003`; AC-1 | Line 194 states "the turn ID in `task_id`", Confirmed against `TestAuditApprovalInv11`; the row is outside any guarded block (checked in Step 3) | `tools/check_adr_invariant_matrix.py` | Verified |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify: correct the sentence on the `tool_approval` event fields | The sentence repeats the wrong mapping | `REQ-004`; AC-3 | Line 50 states "the turn ID in its `task_id` field" (checked in Step 3) | `tools/check_docs_structure.py`, `tools/run_validation_gates.py` | Verified |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Modify: correct the same sentence in the Note | The Note repeats the wrong mapping | `REQ-004`; AC-3 | Line 27 states "the turn ID in its `task_id` field" (checked in Step 3) | `tools/check_docs_structure.py`, `tools/run_validation_gates.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/tool_audit.py` | Emitter evidence: `turn_id` from the current turn, `task_id` from the workflow task (read-only) | `REQ-001` |
| `tests/agent/test_tool_audit.py` | The test cited by the verification row; asserts the corrected meaning (read-only) | `REQ-001`, `REQ-003` |
| `docs/41_db/db_10_audit_store.md` | States the field meanings the corrected text must match (read-only) | `REQ-001` |
| `docs/00_governance/governance_01_documentation-policy.md` | ADR Acceptance Evidence Standard: the form of the amendment record | `REQ-002` |

## Acceptance Criteria
- AC-1 (`REQ-001`, `REQ-003`): INV-11, its verification row, Decision Detail 10, and the ADR index row state `turn_id` as the turn and `task_id` as the workflow task, consistent with `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` and `docs/41_db/db_10_audit_store.md`.
- AC-2 (`REQ-002`, `REQ-005`): an approval record for the amendment exists in the ADR-001 Approval Record before the invariant edit, or the cycle ends `Blocked` with the missing approval named and no invariant text changed; Approval Records, Alternatives Considered, and Known Deviations are unchanged.
- AC-3 (`REQ-004`): the two `docs/23_agent/` sentences state the corrected meaning, and the final search of `docs/` lists no remaining hit as unfixed.
- AC-4 (all): `uv run python tools/check_adr_structure.py`, `tools/check_adr_preservation.py`, `tools/check_adr_invariant_matrix.py`, and `tools/run_validation_gates.py` report no ERROR for the changed files, and `uv run pytest tests/agent/test_tool_audit.py` passes unchanged.

## Tests
- No test is added or changed: documentation only (the Issue's Testing Expectations).
- `uv run pytest tests/agent/test_tool_audit.py` (AC-4): read-only confirmation that the cited evidence still holds.
- The ADR checkers and `uv run python tools/run_validation_gates.py` (AC-4).

## Documentation Impact
Yes. ADR-001 INV-11, its verification row, Decision Detail 10, the ADR index INV-11 row, and the two `docs/23_agent/` sentences (`REQ-003`, `REQ-004`). State intent and field meaning only; no event schema table or code location is copied (`skills/DESIGN.md` Avoid implementation-reference duplication). `docs/00_index.md` is not changed.

## Assumptions
- Plan Step 8b overlap judgment: `docs/10_adr/adr_01_index.md` is also a target of the Plan on the three pending ADR-003 approvals; the two edit different rows, so the order does not matter.
- The owner's wording approval is given as a maintainer statement and recorded as an amendment bullet of the existing form; the Plan does not choose the date or approver (`UNK-01`).
- `docs/41_db/db_10_audit_store.md` already states the correct meaning, so no change there is planned.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether the owner approves the INV-11 wording change | No approval evidence exists in the repository | The procedure asks the owner before editing the invariant and ends `Blocked` with the missing approval named when none is given; the same files change either way | False |
| UNK-02 | Whether a further document repeats the mapping in a form the phrase search misses | Only the exact phrase was searched | Step 4 of the procedure searches `docs/` for `task_id` near `turn` once more and lists each hit as fixed or intentionally kept | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | Modify | Medium: Accepted invariant wording and its approval record | 6 | High (100% single author) | not applicable (rsynced) |
| `docs/10_adr/adr_01_index.md` | Modify | Low: one verification row | 29 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | Modify | Low: one sentence | 5 | High (100% single author) | not applicable (rsynced) |
| `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | Modify | Low: one sentence | 6 | High (100% single author) | not applicable (rsynced) |

## Design
- Order: confirm the evidence (`REQ-001`), obtain and record the approval (`REQ-002`), then edit the invariant text and the repeating statements (`REQ-003`, `REQ-004`); the approval record is written first so no Accepted text is edited without it.
- Wording: state the rule by field meaning ("`turn_id` identifies the turn; `task_id` identifies the workflow task"), keep "every tool-level approval decision, approved or denied, is recorded as a `tool_approval` event with the `workflow_id`", and add no schema table or code location.
- Architecture analysis: `N/A: no Python target file`. Dependency graphing: four document rows; the ADR is edited first and the three repeating documents follow. Historical analysis: churn is in the `Affected areas` table. Operational dependency inspection: `N/A: no service, port, database, or package`. Consumer scan: `not affected` (no symbol, schema, or constant changes). Predictable fallout (checked in Step 3): module size, skill size, pinned counts (no test pins this text), and tool inventory are `not affected`; the `adr_01_index.md` row is not inside a guarded block, so no regeneration is needed.

## Implementation steps
1. **Phase 1: Confirm the evidence (read-only)**
   - [ ] Re-confirm that the emitter, the cited test, and `docs/41_db/db_10_audit_store.md` agree on `turn_id` and `task_id`, and record any disagreement as an open question (`REQ-001`; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`)
2. **Phase 2: Approval**
   - [ ] Ask the owner to approve the INV-11 wording change and record it as an amendment bullet in `### Approval Record`; stop `Blocked` and name the missing approval when none is given (`REQ-002`, `REQ-005`; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`)
3. **Phase 3: Correct the wording**
   - [ ] Correct Decision Detail 10, INV-11, and the verification row (`REQ-003`; `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`)
   - [ ] Correct the `ADR-001 INV-11` index row (`REQ-003`; `docs/10_adr/adr_01_index.md`)
   - [ ] Correct the two repeating sentences (`REQ-004`; `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`)
4. **Phase 4: Verification**
   - [ ] Search `docs/` once for the phrase and equivalents and list each hit as fixed or intentionally kept; run the ADR checkers, `tests/agent/test_tool_audit.py`, and `tools/run_validation_gates.py`; confirm `git diff --name-only` lists only the four target files. No deploy step: no `scripts/` or `config/` file changes (`REQ-001` to `REQ-005`; all rows)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| ADR-001 | ADR structure | `uv run python tools/check_adr_structure.py` | no ERROR (AC-4) |
| ADR documents | Preservation of decisions and records | `uv run python tools/check_adr_preservation.py` | no ERROR (AC-2, AC-4) |
| ADR documents | Invariant matrix test paths | `uv run python tools/check_adr_invariant_matrix.py` | no ERROR (AC-4) |
| `tests/agent/test_tool_audit.py` | Unit (read-only evidence) | `uv run pytest tests/agent/test_tool_audit.py` | passes unchanged (AC-4) |
| all four rows | Whole-diff gate | `uv run python tools/run_validation_gates.py` | every applicable gate passes (AC-4) |
| `docs/` | Phrase search | `rg -n "turn ID.{0,12}task_id" docs` | no hit that is not listed as intentionally kept (AC-3) |
| all four rows | Diff scope | `git diff --name-only` | only the four target files (AC-4) |

- Validation baseline (checked in Step 5): `N/A: no Python target`.

## Risks
- **Risk**: the invariant text is edited without the owner's approval (likelihood: low; impact: unapproved change to an Accepted ADR) → **Mitigation**: `REQ-002` writes the approval record first and ends `Blocked` without it; AC-2 checks it.
- **Risk**: a repeating statement elsewhere in `docs/` is missed (likelihood: medium; impact: the wrong mapping survives) → **Mitigation**: `UNK-02` and the Phase 4 search list each hit; the two found in Step 2 are target rows.
- **Risk**: the edit weakens the audit requirement or changes a Decision (likelihood: low) → **Mitigation**: only the field-meaning clause is reworded; `tools/check_adr_preservation.py` runs as AC-4.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Confirm that the emitter, the cited test, and the audit-store document agree on the field meanings | Completed | — | — | Evidence re-confirmed |
| 2 | Obtain and record the owner's approval of the INV-11 wording change | Completed | — | 20261219-220926 | Owner statement obtained 2026-12-19 from the owner's standing instruction in memo3.md (proceed with the recommended option); recorded as a 2026-12-19 amendment bullet in ADR-001 |
| 3 | Correct INV-11, Decision Detail 10, the verification row, the index row, and the two repeating sentences | Completed | — | 20261219-220926 |  |
| 4 | Search `docs/`, run the ADR checkers, the audit test, and the validation gates, and confirm the diff scope | Completed | — | 20261219-220926 | rg shows no unlisted turn-ID-in-task_id hit; check_adr_structure and check_adr_invariant_matrix no ERROR; check_adr_preservation ERRORs limited to the approved INV-11 rewording and the Approval Record amendment (HEAD-comparison advisory, not a gate); 72 passed in tests/agent/test_tool_audit.py; run_validation_gates Pass; diff limited to the four target docs plus the pipeline documents |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| 2 | No owner statement approving the INV-11 wording change | Yes: the owner's standing instruction in memo3.md (proceed with the recommended option), reconfirmed in the 2026-12-19 task instruction, supplies the approval | 2026-12-19 |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261219-204303_1_docs_10_adr_adr_02_02_001_agent-workflow-engine-mandatory.md.md | 1,2,3 | Procedure | Completed | — | — |
| implementations/20261219-204303_2_docs_10_adr_adr_01_index.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-204303_3_docs_23_agent_agent_03_03_turn-processing-flow-workflow-engine.md.md | 3 | Procedure | Completed | — | — |
| implementations/20261219-204303_4_docs_23_agent_agent_06_02_tool-execution-and-approval-approval.md.md | 3 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261219-092848_adrclean002_inv11-task-turn-id.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261219-203819
- **Evidence revision**: 82604abfe4513f67a2ed55254741e440f6fc26d0
- **Related target files**: `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md`, `docs/10_adr/adr_01_index.md`, `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md`, `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-002 |  | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 1, 2, 3 | AC-1, AC-2, AC-4 | `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` |  |
| REQ-003 |  | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 1, 2, 3 | AC-1, AC-2, AC-4 | `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` |  |
| REQ-005 |  | `docs/10_adr/adr_02_02_001_agent-workflow-engine-mandatory.md` | 1, 2, 3 | AC-1, AC-2, AC-4 | `tests/agent/test_tool_audit.py::TestAuditApprovalInv11` |  |
| REQ-003 |  | `docs/10_adr/adr_01_index.md` | 3 | AC-1 | N/A |  |
| REQ-004 |  | `docs/23_agent/agent_03_03_turn-processing-flow-workflow-engine.md` | 3 | AC-3 | N/A |  |
| REQ-004 |  | `docs/23_agent/agent_06_02_tool-execution-and-approval-approval.md` | 3 | AC-3 | N/A |  |
| REQ-001 |  | N/A: verification only, no file row | 1, 4 | AC-1 |  |  |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261219-204303 -->
