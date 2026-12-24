## Goal
Register the ADR-019 amendment in the approval ledger (`REQ-002`).

## Scope
**Release unit**: N/A: not part of a release unit
- Part 5, after the last entry.

## Assumptions
- The ID is read from the file at edit time and MUST equal the one cited by document 01.

- Decisions 3 and 5 are approved decision text; rewording them is a decision-text change, so it is written as a `Current Decision Approval (pending)` bullet tied to a ledger entry, and the 2026-12-20 approval bullets are not edited.
- Cross-plan: the store-count Plan and this Plan both edit the ADR document guide, on different lines (compatible).

## Design decisions
- Copy the layout of the last entry; approver and date `Not recorded`.

## Alternatives considered
- Withdrawing ADR-019 now, or keeping the inventory: rejected in the Plan Design (no benefit measurement; the inventory goes stale at every commit).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add `#### AAL-NNN` with ADR `ADR-019`, Decision 'Decisions 3 and 5 are reworded to drop the named modules and the recorded inventory', Approver and Date `Not recorded`, Scope 'Decision Details 3 and 5'.

### Method
- Insert after the last `#### AAL-` entry, before `## Resolution Rules`.

### Details
- Never renumber existing entries.

## Compatibility considerations
- Documentation only. Invariant IDs INV-01 and INV-02 and the decision numbers stay; no tool or test reads the removed inventory (no consumer found outside archived plans).

## Security considerations
N/A: documentation only; no approval text is written, the approval bullets are untouched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_structure.py`
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`

## Completion criteria
- The entry exists and is cited.

## Out of Scope
- Other entries.

- Withdrawing ADR-019 (UNK-01), any merge or deletion of a module, and the dead-code decisions about `tool_models.py` and `workflow/validate.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 2026-12-24 | 2026-12-24 |  |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Source issue**: issues/20261224-095255_adrrev007_adr019-shrink-register.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100821_adrrev007_adr019-shrink-register.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103241
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
