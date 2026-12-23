## Goal
- Implement REQ-001: move the Test Taxonomy Check under Automated Checks and renumber.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_04_documentation-checks.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_04_documentation-checks.md`
### Procedure
- Move the whole `### 23. Test Taxonomy Check` section to the end of `## Automated Checks`, directly above `## Manual Checks`, as number 17.
- Renumber the manual headings from the highest number down (22 to 23, then 21 to 22, down to 17 to 18).
- Update the numbering sentence under `## Manual Checks`.
### Method
- Edit in place.
### Details
- Numbering after the move: Test Taxonomy 17, Canonical Source Verification 18, Evidence Label Validation 19, ADR Section Header Compliance 20, Area Dependency Graph Validation 21, Merge Condition Validation 22, Cross-Area Reference Validation 23.
- The sentence reads: Numbering continues from `## Automated Checks` above (items 1-17); the manual checks are items 18-23.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- Headings run 1 to 23 in order and the sentence matches.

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
- **Related target files**: `docs/00_governance/governance_04_documentation-checks.md`
