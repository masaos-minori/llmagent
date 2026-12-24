## Goal
Register the Decision Detail 16 amendment in the approval ledger (`REQ-001`). DEFERRED with document 01.

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5, after the last entry.

## Assumptions
- The ID is the next free `AAL-NNN` read from the file at edit time and MUST equal the one cited by document 01.

- ORDER GATE: apply only after the AAL-022 approval is recorded by the open procedures of the earlier approval Plan, so Decision Detail 16 is not edited while its first approval is pending; the AAL-045 to 050 approval Plan is ordered before this one.
- Cross-plan: the ledger is also edited by the approval Plans, which remove other entries; this Plan adds one new entry with the next free `AAL-NNN` read at edit time.

## Design decisions
- Copy the layout of the last entry; approver and date `Not recorded`.

## Alternatives considered
- Editing startup code or the posture gate: rejected in the Plan Design (no behavioral defect; the wording is silent, not wrong).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add `#### AAL-NNN` with ADR `ADR-003`, Decision `Decision Detail 16 states that an unreachable or not-ready server is also excluded from RuntimeToolRegistry and that ADR-004's availability rules decide the startup consequence`, Approver and Date `Not recorded`, Scope `Decision Detail #16`.

### Method
- Insert after the last `#### AAL-` entry, before `## Resolution Rules`.

### Details
- Never renumber existing entries; other Plans remove entries, so read the last ID at edit time.

## Compatibility considerations
- Documentation only; ADR-004 stays the single authority for the abort consequence.

## Security considerations
N/A: documentation only; the pending bullet carries no approver or date.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists and is cited by document 01.

## Out of Scope
- Other entries.

- Startup code, the posture gate logic, other Decision Details, and any approval wording.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied in session 2026-12-24; checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied in session 2026-12-24; checkers and gates pass |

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
- **Source issue**: issues/20261224-113005_adrfu004_adr003-dd16-wording.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-114722_adrfu004_adr003-dd16-wording.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115320
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
