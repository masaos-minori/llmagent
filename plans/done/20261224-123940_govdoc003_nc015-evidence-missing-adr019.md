## Goal
- Add ADR-019 to the NC-015 dated-records evidence list in `governance_03` so the open, maintainer-owned auditability entry reflects the current ADR inventory (ADR-019 carries a dated approval record and was added after NC-015's last review).

## Priority
Low

## Scope
- **In-Scope**: Edit the NC-015 Evidence line in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` to include ADR-019 in the dated-record enumeration.
- **Out-of-Scope**: NC-015's Question (ADR-019 is dated, so it must NOT join the undated-ADR list), Status, Assigned To, Last Reviewed (left at 2026-12-09 — see Assumptions), Priority, Related NC, Resolution Target, Blocking; ADR-019 or other ADRs; other NC entries.
- **Dependencies**: N/A: none

## Background
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md:297-313` — the NC-015 entry (re-verified at current line numbers after upstream commit `203759bc9`): Question (:303) lists the undated ADRs (001, 002, 004-010, 012-014); Evidence (:304) states "ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record"; Status: open; Assigned To: maintainer; Last Reviewed: 2026-12-09.
- `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` carries "- **Approval Date**: 2026-12-20" (re-verified) and was added in commit `c3ed60da0` (2026-12-20 10:55:26 +0900, re-verified), after NC-015's Last Reviewed of 2026-12-09 — ordinary drift, a new ADR landing after the last review.
- The other listed ADRs' dated records re-verified individually (`grep -m1 "Approval Date"`): ADR-015 => 2026-09-19, ADR-016 => 2026-10-29, ADR-017 => 2026-11-12, ADR-018 => 2026-12-03, ADR-019 => 2026-12-20. The Evidence list is complete except for the missing ADR-019.

## Problem
NC-015's Evidence sentence misstates the set of ADRs carrying a dated approval record: it omits ADR-019, which landed 11 days after the entry's Last Reviewed. The entry's actionable scope (confirming the instructions behind undated ADRs) is unaffected — ADR-019 is dated and correctly excluded from the Question list — but for an auditability-focused entry the supporting evidence must reflect the current inventory.

## Reason for Change
NC-015 is an open, maintainer-owned auditability entry consumed by the NC-inventory workflow; a stale evidence list weakens its audit value. The omission is ordinary post-review drift and is cheap to correct now rather than at the next quarterly review.

## Implementation Intent
Add ADR-019 to the dated-records enumeration in NC-015's Evidence line, keeping the Question and all other fields unchanged. No new NC entry: the drift is corrected, not deferred.

## Requirements
- `REQ-001`: Edit the NC-015 Evidence line in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` to read "ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and ADR-019 carry a dated record" (adding ADR-019 to the enumeration), leaving the rest of the sentence and every other NC field unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the NC-015 Evidence line (:304) to add ADR-019 to the dated-record list | The Evidence list omits ADR-019, whose dated approval record (2026-12-20) postdates the entry's Last Reviewed (2026-12-09) | `REQ-001`; `AC-1`, `AC-2`, `AC-3` | `governance_03:304` "ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record" (re-verified current); ADR-019 Approval Date 2026-12-20 in `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md`, added by `c3ed60da0` (2026-12-20); all five dated records re-verified by grep (checked in Step 2/3) | `tools/check_needs_confirmation_inventory.py` (NC-inventory gate; baseline passes), `tools/check_workitem_structure.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md` | The ADR being added to the list; its Approval Record (Approval Date: 2026-12-20) is the evidence the Evidence line must reflect. NOT modified | `REQ-001`, `AC-1` |
| `docs/00_governance/governance_01_documentation-policy.md` | The NC-015 Source File (ADR Acceptance Evidence Standard) whose rule the entry cites; confirms the dated-record concept. NOT modified | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): NC-015's Evidence line lists ADR-019 among the dated-record ADRs: "ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and ADR-019 carry a dated record" (verified by grep on the file).
- `AC-2` (`REQ-001`): NC-015's Question still lists only the undated ADRs (001, 002, 004-010, 012-014) with no ADR-019; Status, Assigned To, Last Reviewed, Priority, Related NC, Resolution Target, and Blocking are unchanged (`git diff` shows exactly one modified line).
- `AC-3` (`REQ-001`): `uv run python tools/check_needs_confirmation_inventory.py` and `uv run python tools/check_workitem_structure.py` pass, and `uv run python tools/run_validation_gates.py` passes.

## Tests
No new tests: no unit test reads the NC-015 Evidence prose (`grep -rn "NC-015" tests/` returns no matches). Verification runs the gates listed in `AC-3`; the NC-inventory gate validates the entry's field structure, which is unchanged.

## Documentation Impact
The documentation update IS the Plan's target (row 1). No new Known Issues or NC entry is needed because the drift is corrected, not deferred. ADR-019 and `governance_01` need no change (Reference Files only).

## Assumptions
- `Last Reviewed` stays at 2026-12-09: the issue marks the Last Reviewed update as optional, and the issue's AI Implementation Instruction directs a single minimal edit to the Evidence line only. The maintainer refreshes Last Reviewed at the next scheduled review.
- The exact target wording follows the issue's Required Changes example ("ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and ADR-019 carry a dated record"), preserving the sentence's serial-comma style.
- Compatible overlap (post-freeze check, Step 8b): `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is also targeted by the Frozen Plan `govdoc002_aal044-dangling-plan-reference`. The two edits are in different sections and lines of the same file (this Plan edits the NC-015 Evidence field in Part 4 at :304; the other Plan edits the AAL-044 ledger entry in Part 5 at :444); the designs do not contradict. Either order of implementation is safe; no shared lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
**Wording**: The Evidence sentence's dated-record clause changes from "ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record" to "ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and ADR-019 carry a dated record". The remainder of the sentence ("whether those trace to an original instruction beyond their record text cannot be verified from the repository") is unchanged. The Question's undated-ADR list is untouched: ADR-019 is dated and does not belong there.

**Predictable fallout check (Step 3):** module size — no `scripts/`/`tools/` code changes: not affected. Skill size — no covered instruction file gains text; `governance_03` is under `docs/`, not covered by `check_skill_size.py`: not affected. Pinned counts — no test pins NC-015 prose (`grep -rn "NC-015" tests/` = no matches); `check_needs_confirmation_inventory.py` validates the NC entry structure (ID/Status/fields present), which is unchanged: not affected. Tool inventory — no tool added or removed: not affected. Generated blocks — `governance_03` Part 4 is hand-written, not generated: not affected.

**Consumer scan**: the change modifies prose inside an NC entry's Evidence field, not a schema, public API, or shared constant; the NC-inventory checker parses entry fields structurally (unchanged), and no code consumes the Evidence sentence. Recorded as reference-level analysis; no consumer rows needed.

**deploy.sh Impact**: `docs/` is rsynced wholesale (`deploy/deploy.sh:211-212`): not applicable (rsynced); no `scripts/` or `config/` change, so no deploy step.

## Implementation steps
1. **Phase 1: Evidence list update**
   - [ ] Edit the NC-015 Evidence line in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (line 304) per the Design wording, adding ADR-019 and leaving all other fields untouched (`REQ-001`)
2. **Phase 2: Validation**
   - [ ] Run `grep -n "carry a dated record" docs/00_governance/governance_03_issue-and-uncertainty-management.md` and confirm the NC-015 line now includes ADR-019 and the Question line does not mention it (`AC-1`, `AC-2`)
   - [ ] Run `uv run python tools/check_needs_confirmation_inventory.py` and `uv run python tools/check_workitem_structure.py` and confirm both pass (`AC-3`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and confirm all gates pass (`AC-3`)

### Release units
N/A: no release unit — the single edit validates alone; no checker couples it to another file's content.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Structural check (NC-inventory gate) | `uv run python tools/check_needs_confirmation_inventory.py` | No issues found, rc=0 | "No issues found.", rc=0, recorded 20261224 |
| Plan/workitem files | Structural check | `uv run python tools/check_workitem_structure.py` | No finding names this Plan or `governance_03` | 9 findings, all scaffold artifacts of this unfilled Plan file at scaffold time; the filled Plan passes at freeze |
| Whole repository | Validation gates | `uv run python tools/run_validation_gates.py` | All gates Pass | Not run at plan time (no source change yet); run in Phase 2 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Grep check | `grep -n "carry a dated record" docs/00_governance/governance_03_issue-and-uncertainty-management.md` | NC-015 Evidence line includes ADR-019 | Current line lists 003/015/016/017/018 only (the defect), recorded 20261224 |

## Risks
- **Risk**: The edit accidentally touches the Question's undated-ADR list or another NC entry → **Mitigation**: single-line targeted edit; `AC-2` requires `git diff` to show exactly one modified line; the NC-inventory gate re-validates entry structure.
- **Risk**: A checker pins the exact NC-015 Evidence text → **Mitigation**: verified no test references NC-015 (`grep -rn "NC-015" tests/` = no matches); the NC-inventory gate parses field presence, not prose content.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the NC-015 Evidence line (add ADR-019) | Completed | — | 20261224-131556 |  |
| 2 | Run grep check, NC-inventory and workitem-structure gates, validation gates | Completed | 20261224-131556 | 20261224-131556 | grep/inventory/workitem/gates all pass; recorded in procedure 20261224-125922_01 rows; procedure archived to implementations/done/ |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-125922_01_docs_00_governance_governance_03_issue-and-uncertainty-management.md.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-114613_govdoc003_nc015-evidence-missing-adr019.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-123940
- **Evidence revision**: 7f87d3954747bd3bb35bfbcc89c2856dbaa697e2
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (add ADR-019 to the NC-015 dated-record list); verified at `governance_03:304`; ADR-019 dated record re-verified | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1, AC-2, AC-3 | `tools/check_needs_confirmation_inventory.py`, `tools/check_workitem_structure.py`, `tools/run_validation_gates.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-125922 -->
