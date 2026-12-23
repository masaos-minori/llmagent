## Goal
- Implement REQ-004: cite the new section number in the code comment.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `tools/check_adr_structure.py`.

## Assumptions
- RACI approval of this governance-class change is given when the implementation is requested.
- Other gov Plans edit other lines of the same files; re-read each target right before editing.

## Design decisions
- Comment only; no behavior change.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tools/check_adr_structure.py`
### Procedure
- Edit the comment above `_REQUIRED_HEADINGS`.
### Method
- Edit in place.
### Details
- Replace the section number 18 with 20.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: comment only

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run python tools/check_adr_structure.py` exits 0.

## Completion criteria
- The comment cites section 20.

## Out of Scope
- Renaming check titles, changing checker behavior, reordering items 1-16.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |
| 2 | Add or update tests per Validation plan | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-095845 | 20261223-095845 | Verified against source at 82b1135f9 (no procedure correction needed); gates Pass |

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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261223-003415_gov001_manual-check-numbering.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-072857_gov001_manual-check-numbering.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093507
- **Related target files**: `tools/check_adr_structure.py`
