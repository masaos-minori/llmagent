## Goal
- Implement REQ-002: cite the new number of ADR Section Header Compliance.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `docs/00_governance/governance_01_documentation-policy.md`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Change only what the Requirement names; English only.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`docs/00_governance/governance_01_documentation-policy.md`
### Procedure
- In the ADR Section Header Standardization paragraph, replace the section number 18 with 20 (the citation before the section title in quotes).
### Method
- Edit in place.
### Details
- Numbering after the move: Test Taxonomy 17, Canonical Source Verification 18, Evidence Label Validation 19, ADR Section Header Compliance 20, Area Dependency Graph Validation 21, Merge Condition Validation 22, Cross-Area Reference Validation 23.

## Compatibility considerations
N/A: documentation only

## Security considerations
N/A: documentation only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/run_validation_gates.py` reports no new failure; `check_docs_structure.py`, `check_docs_quality.py`, `check_docs_content_policy.py --strict`, and `check_needs_confirmation_inventory.py` show no new finding against a baseline taken before the edit.

## Completion criteria
- The citation reads section 20 "ADR Section Header Compliance".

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261223-003415_gov001_manual-check-numbering.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072857_gov001_manual-check-numbering.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093507
- **Related target files**: `docs/00_governance/governance_01_documentation-policy.md`
