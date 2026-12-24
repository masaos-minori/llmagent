## Goal
- Make the AAL-044 ledger Decision text self-contained by replacing the dangling relative reference "that this plan makes true" with wording that states the four amended `audit.sqlite` cells directly, mirroring the ADR-008 pending-approval bullet, so the ledger entry resolves on its own.

## Priority
Low

## Scope
- **In-Scope**: Rewrite the AAL-044 `Decision` field in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` to remove the relative "this plan" reference while keeping the entry within the AAL-NNN ledger format and all other fields unchanged.
- **Out-of-Scope**: AAL-044's ID, ADR reference, Approver, Date, and Scope fields; AAL-021/022/023 or any other ledger entry; ADR-008 (its :414 bullet is already self-contained and is the wording model, not a target).
- **Dependencies**: N/A: none

## Background
- **Resolution (superseded, verified 20261224)**: upstream commit `74536a322` ("docs: record the owner approvals of AAL-021 to 023, 044 to 050 and add the DD-16 amendment") recorded the owner approval of AAL-044 and removed the ledger entry from `governance_03` (the `governance_01:314` rule removes an entry once its pending change is approved); `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md:414` now reads "Current Decision Approval (amendment, 2026-12-24) ... Was AAL-044." The dangling "this plan" reference no longer exists anywhere in `governance_03` (`grep -c "this plan"` = 0). The defect this Plan targeted is resolved; no implementation is needed. The Plan is archived as Superseded without procedure documents (precedent: `plans/done/20260825-142646_plan.md`).
- `docs/00_governance/governance_03_issue-and-uncertainty-management.md:440-447` — the AAL-044 entry as it stood at Plan time (now removed upstream): ID AAL-044, ADR ADR-008, Decision "The four `audit.sqlite` cells of the Recovery Policy Matrix that this plan makes true: recovery source, manual restore, backup method, and physical integrity verification.", Approver/Date "Not recorded", Scope "`audit.sqlite` column of the Recovery Policy Matrix". At Plan time the entry sat at :440-447 and "this plan" occurred exactly once in the file, at :444 (verified then; the entry and its single occurrence are both gone after `74536a322`).
- The dangling phrase was introduced by commit `e31ce577a` ("feat(auditops003): add audit store query, export, backup, and restore surface") — a relative reference that was only meaningful in that plan's authoring context (`git log -S "this plan makes true"` names exactly this commit).
- The mirrored authoritative text was `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md:414`: "**Current Decision Approval (pending)**: The four amended `audit.sqlite` cells of the Recovery Policy Matrix, listed above (recovery source, manual restore, backup method, and physical integrity verification, including that verification of a copy does not use the installation marker rule), is a decision-text change awaiting maintainer approval; the approver and date are not recorded, and it is tracked by AAL-044." — self-contained and citing the ledger entry back. (Since superseded: the same line now records the approval — "Current Decision Approval (amendment, 2026-12-24) ... Was AAL-044" — per `74536a322`.)
- `docs/00_governance/governance_01_documentation-policy.md:333-337` (ADR Pending Amendment Form) requires pending decision text to appear as an ADR Approval Record bullet stating the changed text and citing its `AAL-NNN` ledger entry; the ledger entry is the `governance_03` mirror and must therefore resolve on its own.

## Problem
The AAL-044 Decision field refers to "this plan", but `governance_03` contains no plan reference and the entry names no plan file, so a reader of the ledger (or of the `issue-to-plan` workflow that consumes it) cannot resolve the reference. An approver reading AAL-044 alone cannot tell which decision artifact is being approved without cross-referencing ADR-008.

## Reason for Change
Ledger entries are the audit record for pending ADR decision approvals. A dangling relative reference inside an audit record defeats that purpose; the fix is a one-line, behavior-free wording change that makes the entry self-contained per the ADR Pending Amendment Form's expectation that the pending text be stated in the mirror.

## Implementation Intent
Rewrite the AAL-044 Decision field to state the four amended `audit.sqlite` cells directly, without the relative "this plan" reference, matching the ADR-008:414 bullet wording. No semantic change to what is being approved; no other field or entry changes.

## Requirements
- `REQ-001`: Replace the AAL-044 Decision field text in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` with self-contained wording naming the four cells (recovery source, manual restore, backup method, physical integrity verification) and the approval context, with no relative reference ("this plan" / "the plan"); keep the AAL-NNN ledger format and all other fields (ID, ADR, Approver, Date, Scope) unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify the AAL-044 `Decision` field (:444) to remove the dangling "this plan" reference | The ledger entry is an audit record whose Decision text must resolve on its own; "this plan" has no antecedent in `governance_03` or the entry | `REQ-001`; `AC-1`, `AC-2` | `governance_03:444` "Decision: The four `audit.sqlite` cells ... that this plan makes true: ..." (only "this plan" occurrence in the file, verified); introduced by `e31ce577a`; ADR-008:414 is the self-contained model bullet; `governance_01:333-337` defines the pending-amendment form the entry mirrors | N/A: no unit test reads ledger Decision prose; verification is via the structure gates in the Validation plan | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md` | The :414 pending-approval bullet is the authoritative, self-contained wording the rewrite must stay consistent with; it is NOT modified | `REQ-001`, `AC-2` |
| `docs/00_governance/governance_01_documentation-policy.md` | :333-337 ADR Pending Amendment Form defines the contract the ledger entry mirrors (stated text + `AAL-NNN` citation) | `REQ-001` |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The AAL-044 Decision field contains no relative reference ("this plan" / "the plan" — verified by `grep -n "this plan" docs/00_governance/governance_03_issue-and-uncertainty-management.md` returning no AAL-044 line) and names the four cells explicitly: recovery source, manual restore, backup method, and physical integrity verification.
- `AC-2` (`REQ-001`): The rewritten text is consistent with the ADR-008:414 pending-approval bullet (same four cells, same approval context); AAL-044's ID, ADR, Approver, Date, and Scope fields are unchanged, and no other ledger entry changes (`git diff` shows exactly one modified line).
- `AC-3` (`REQ-001`): The structure gates pass: `uv run python tools/check_adr_structure.py` reports no finding on `governance_03` (warnings on other files are pre-existing), and `uv run python tools/run_validation_gates.py` passes.

## Tests
No new tests: no unit test reads the ledger Decision prose (`grep -rn "AAL-044" tests/` returns no matches). Verification runs the structure gates listed in `AC-3`.

## Documentation Impact
The documentation update IS the Plan's target (row 1). No new Known Issues or NC entry is needed because the defect is removed, not deferred. ADR-008 and `governance_01` need no change (Reference Files only).

## Assumptions
- The rewrite may reference ADR-008's Approval Record as the approval context (the issue's suggested wording does so); this matches the ledger's purpose of tracking an approval recorded in the ADR.
- Compatible overlap (post-freeze check, Step 8b): `docs/00_governance/governance_03_issue-and-uncertainty-management.md` is also targeted by the Frozen Plan `govdoc003_nc015-evidence-missing-adr019`. The two edits are in different sections and lines of the same file (this Plan edits the AAL-044 ledger entry in Part 5 at :444; the other Plan edits the NC-015 Evidence field in Part 4 at :304); the designs do not contradict. Either order of implementation is safe; no shared lines.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
**Wording**: The Decision field becomes, per the issue's Required Changes (mirroring ADR-008:414):
"The four amended `audit.sqlite` cells of the Recovery Policy Matrix (recovery source, manual restore, backup method, and physical integrity verification), pending the approval recorded in ADR-008's Approval Record."
This states the four cells directly, drops the relative reference, and keeps the approval context. The ADR-008 bullet adds "including that verification of a copy does not use the installation marker rule" as a parenthetical detail of the amended cells; the ledger's Scope field already bounds the entry to the `audit.sqlite` column, and the ADR bullet remains the authoritative detail, so the shorter ledger phrasing stays consistent without importing that clause.

**Predictable fallout check (Step 3):** module size — no `scripts/`/`tools/` code changes: not affected. Skill size — no covered instruction file gains text; `governance_03` is under `docs/`, not covered by `check_skill_size.py`: not affected. Pinned counts — no test pins AAL-044 prose (`grep -rn "AAL-044" tests/` = no matches); `check_adr_structure.py` validates AAL entries structurally (ID/ADR fields), and the rewrite keeps the `#### AAL-044` block format intact: not affected. Tool inventory — no tool added or removed: not affected. Generated blocks — `governance_03` Part 5 is hand-written, not generated: not affected.

**Consumer scan**: the change modifies prose in a ledger entry, not a schema, public API, or shared constant; `check_adr_structure.py` and `check_issue_inventory_conformance.py` parse the entry's ID/ADR fields (unchanged), and `check_needs_confirmation_inventory.py` / `check_known_deviation_sync.py` do not read the Decision prose. Recorded as reference-level analysis; no consumer rows needed.

**deploy.sh Impact**: `docs/` is rsynced wholesale (`deploy/deploy.sh:211-212`): not applicable (rsynced); no `scripts/` or `config/` change, so no deploy step.

## Implementation steps
1. **Phase 1: Ledger wording fix**
   - [ ] Edit the AAL-044 `Decision` field in `docs/00_governance/governance_03_issue-and-uncertainty-management.md` (line 444) to the self-contained wording in Design, leaving all other fields and entries untouched (`REQ-001`)
2. **Phase 2: Validation**
   - [ ] Run `grep -n "this plan" docs/00_governance/governance_03_issue-and-uncertainty-management.md` and confirm the AAL-044 line no longer matches (`AC-1`)
   - [ ] Run `uv run python tools/check_adr_structure.py` and confirm no finding names `governance_03` (`AC-3`)
   - [ ] Run `uv run python tools/run_validation_gates.py` and confirm all gates pass (`AC-3`)

### Release units
N/A: no release unit — the single edit validates alone; no checker couples it to another file's content.

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Structural check | `uv run python tools/check_adr_structure.py` | No finding names `governance_03` | Warnings only on other ADR files (`adr_02_02_003`, `adr_02_05_008` Implementation References drift), rc=0, recorded 20261224 |
| Whole repository | Validation gates | `uv run python tools/run_validation_gates.py` | All gates Pass | Not run at plan time (no source change yet); run in Phase 2 |
| `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | Grep check | `grep -n "this plan" docs/00_governance/governance_03_issue-and-uncertainty-management.md` | No match on the AAL-044 Decision line | 1 match at :444 (the defect), recorded 20261224 |

## Risks
- **Risk**: The rewrite accidentally alters adjacent ledger entries or AAL-044's other fields → **Mitigation**: single-line targeted edit; `AC-2` requires `git diff` to show exactly one modified line; the structure gates re-validate the ledger format.
- **Risk**: A checker pins the exact AAL-044 Decision text → **Mitigation**: verified no test references AAL-044 (`grep -rn "AAL-044" tests/` = no matches); `check_adr_structure.py` parses ID/ADR structure, which is unchanged.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the AAL-044 Decision field (remove "this plan" reference) | Superseded | — | — | AAL-044 approved and entry removed upstream (74536a322); defect resolved, no implementation needed |
| 2 | Run grep check, ADR structure check, and validation gates | Superseded | — | — | Validation steps not needed: no change to validate |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-114612_govdoc002_aal044-dangling-plan-reference.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-123643
- **Evidence revision**: 7f87d3954747bd3bb35bfbcc89c2856dbaa697e2
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue Required Changes (self-contained AAL-044 Decision wording); verified at `governance_03:444`, model wording at ADR-008:414 | `docs/00_governance/governance_03_issue-and-uncertainty-management.md` | 1 | AC-1, AC-2, AC-3 | `tools/check_adr_structure.py`, `tools/run_validation_gates.py` | Confirmed by repository evidence |
