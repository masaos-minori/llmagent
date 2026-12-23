## Goal
- Repair the two stale citations of Merge Condition Validation that REQ-001's renumbering moves (amendment of 2026-12-23).

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`
### Procedure
- In `## Temporary Exception Process`, edit both quoted headings `### 20. Merge Condition Validation`.
### Method
- Edit in place.
### Details
- Replace 20 with 22 in both places (the introduction and `### Recording an Exception`).

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- `rg -n "20\. Merge Condition" docs` returns no line.

## Out of Scope
- Renaming check titles, changing checker behavior, reordering items 1-16.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |
| 2 | Run the documentation checkers (`uv run python tools/run_validation_gates.py`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261223-003415_gov001_manual-check-numbering.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072857_gov001_manual-check-numbering.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093507
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
