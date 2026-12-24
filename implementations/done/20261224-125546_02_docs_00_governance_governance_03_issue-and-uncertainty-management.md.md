## Goal
Register the ADR-009 wording amendment in the approval ledger (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5 Active Items, after any existing entry.

## Assumptions
- The ID must equal the one cited by document 01.

- No document outside ADR-009 cites an ADR-009 Decision number (checked at plan time).
- The ledger ID is the next unused number after those already added (AAL-052 is used by the ADR-017 Plan, so this Plan uses AAL-053 unless the file shows otherwise).

## Design decisions
- Copy the layout of the existing entry; approver and date `Not recorded`.

## Alternatives considered
- Renumbering Decision Details: rejected in the Plan Design (no benefit while the invariant gap remains).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add `#### AAL-053` with ADR `ADR-009`, Decision `Decision Details 4, 5, and 10 are reworded without changing any rule or invariant, and the invariant numbering note is added.`, Approver and Date `Not recorded`, Scope `Decision Details 4, 5, 10 and the INV-09 note`.

### Method
- Insert after the last `#### AAL-` entry, before `## Resolution Rules`.

### Details
- Never renumber.

## Compatibility considerations
- Documentation only; INV IDs, titles, and Approval Record bullets stay.

## Security considerations
N/A: no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists and is cited by document 01.

## Out of Scope
- Other entries.

- Normalization behavior, schema, INV statements, and Approval Record bullets other than the one new pending bullet.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Applied; ADR checkers and gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | — | — | Applied; ADR checkers and gates pass |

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
- **Source issue**: issues/20261224-122336_adrimp004_adr009-decision-cleanup.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-122820_adrimp004_adr009-decision-cleanup.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-125546
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
