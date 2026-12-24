## Goal
- Implement `REQ-001` (add ADR-019 to the NC-015 dated-records evidence list) for the target file.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- Compatible overlap (Plan Step 8b): the co-targeted Frozen Plan `govdoc002_aal044-dangling-plan-reference` edited a different section (Part 5, AAL-044 at :444); that Plan is now archived as Superseded (its target entry was approved and removed upstream in `74536a322`), so no overlap remains — this file has no other active Frozen Plan target.
- The exact target wording follows the issue's Required Changes example, preserving the sentence's serial-comma style (Plan Assumptions).
- `Last Reviewed` stays at 2026-12-09 (Plan Assumptions: the issue marks the update optional).

## Design decisions
- Single-clause edit inside the NC-015 Evidence field: "ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record" becomes "ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and ADR-019 carry a dated record". The Question's undated-ADR list is untouched (ADR-019 is dated and does not belong there); no new NC entry — the drift is corrected, not deferred (Plan Design).

## Alternatives considered
- N/A: the Plan's Implementation Intent fixes the approach (add to the dated-record enumeration); deferring to the next quarterly review was rejected as leaving the auditability entry stale.

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
1. Edit the NC-015 Evidence line (currently :304) to add `ADR-019` to the dated-record enumeration, leaving the rest of the sentence and every other NC field unchanged.

### Method
- Single-line text edit inside the NC-015 block (:297-313); no tool or test parses this prose (`grep -rn "NC-015" tests/` = no matches, verified in the Plan).

### Details
- Current Evidence line (:304): "- **Evidence:** The base `### Approval Record` of each of these ADRs states a task-level approval decision with the approval date `Not recorded` and cites only the ADR Acceptance Evidence Standard, which is the rule and not an instruction. ADR-003, ADR-015, ADR-016, ADR-017, and ADR-018 carry a dated record; whether those trace to an original instruction beyond their record text cannot be verified from the repository."
- Target: the second sentence becomes "ADR-003, ADR-015, ADR-016, ADR-017, ADR-018, and ADR-019 carry a dated record; whether those trace ... unchanged."
- ADR-019's dated record re-verified at procedure time: `docs/10_adr/adr_02_01_019_platform-small-file-merge-policy.md:184` "- **Approval Date**: 2026-12-20" (the upstream `74536a322` edit only changed the AAL-049 pending bullet, not the base Approval Record).

## Compatibility considerations
- N/A: prose inside an NC entry's Evidence field; the NC-inventory gate (`tools/check_needs_confirmation_inventory.py`) parses entry field structure, which is unchanged.

## Security considerations
- N/A: documentation wording only.

## Rollback considerations
- N/A: revert the commit (one-line restore).

## Validation plan
- `grep -n "carry a dated record" docs/00_governance/governance_03_issue-and-uncertainty-management.md` — expected: the NC-015 Evidence line now includes ADR-019; the Question line does not mention it.
- `uv run python tools/check_needs_confirmation_inventory.py` — expected: "No issues found.", rc=0 (baseline recorded in the Plan).
- `uv run python tools/check_workitem_structure.py` — expected: no finding names this file.
- `uv run python tools/run_validation_gates.py` — expected: all gates pass.

## Completion criteria
- NC-015's Evidence line lists ADR-019 among the dated-record ADRs; Question, Status, Assigned To, Last Reviewed, Priority, Related NC, Resolution Target, and Blocking are unchanged (`git diff` shows exactly one modified line in this file); all Plan gates pass.

## Out of Scope
- NC-015's Question list; all other NC fields; ADR-019 or other ADRs; other NC entries; `governance_01` (Reference Files only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the NC-015 Evidence line to add ADR-019 | Completed | 20261224-130453 | 20261224-130453 | Files: docs/00_governance/governance_03_issue-and-uncertainty-management.md Step 5: N/A: docs/00_index.md task-scope mappings reference governance_03 as a known-issues pointer only; the NC-015 Evidence detail change does not affect any mapping row; Step 6 skipped per Step 5; run_validation_gates all Pass after the edit |
| 2 | Run grep check, NC-inventory/workitem-structure gates, validation gates | Completed | 20261224-130453 | 20261224-130453 | No new tests; existing gates cover the change grep: :304 Evidence now includes ADR-019, Question line unchanged; check_needs_confirmation_inventory: No issues found; check_workitem_structure: No findings; run_validation_gates: all Pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: `REQ-001` — add ADR-019 to the NC-015 dated-records evidence list
- **Source issue**: issues/20261224-114613_govdoc003_nc015-evidence-missing-adr019.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-123940_govdoc003_nc015-evidence-missing-adr019.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-125922
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
