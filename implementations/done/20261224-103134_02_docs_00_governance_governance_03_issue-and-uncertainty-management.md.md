## Goal
Register the ADR-008 count-removal amendment in the ledger (`REQ-001`).

## Scope
**Release unit**: count-free wording
- Part 5, after the last entry.

## Assumptions
- Line numbers are those at procedure time; locate each fragment by its text.

- Release unit `count-free wording`: land all 11 documents in one commit; a partial landing leaves mixed titles and `check_adr_reference.py` may flag the mismatch.
- Scope definition: 'the stores listed in the Recovery Policy Matrix'; the enumerated '(four) platform databases' wording is left as is (UNK-01 non-blocking, owner decision).
- Sequencing: apply after the approvals Plan (it also edits the ADR-008 document and the ledger, on different lines).
- Approval Record history bullets (2026-12-03, 2026-12-04) keep their historical words and are not edited.

## Design decisions
- Replace each count by a reference to the Recovery Policy Matrix, never by another number.

## Alternatives considered
- Changing the numbers: rejected in the Plan Design (recreates the hazard). Code-only renaming of the title: rejected (the title is approved decision text, so it uses the pending form).

## Implementation
### Target file
`docs/00_governance/governance_03_issue-and-uncertainty-management.md`

### Procedure
- Add `#### AAL-NNN` (next free ID at edit time; it MUST equal the one cited by document 01) with ADR `ADR-008`, Decision 'ADR-008 states the store scope by the Recovery Policy Matrix and removes the store counts', Approver and Date `Not recorded`, Scope 'title, Summary, DD-25, DD-26, INV-19, verification table'.

### Method
- Use Edit with enough surrounding text to be unique.

### Details
- Keep Markdown table column counts and link targets unchanged.

## Compatibility considerations
- Documentation (and one docstring) only; Decision Detail and invariant numbers are unchanged, so cross references by ID stay valid. The ADR title is cited as text by the index, guide, and two Related ADRs lines, all changed in this release unit.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_adr_reference.py`, `uv run python tools/check_adr_structure.py`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- No store count or ordinal remains in this file outside the excluded history bullets.

## Out of Scope
- Other files of this Plan.

- Archived plans and issues, the audit-column cells, the `four platform databases` wording, and the `fifth platform domain` ordinal (a domain ordinal, not a store count).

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
- **Requirement ID**: `REQ-001`
- **Source issue**: issues/20261224-095254_adrrev006_adr008-remove-store-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100631_adrrev006_adr008-remove-store-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103134
- **Related target files**: `docs/00_governance/governance_03_issue-and-uncertainty-management.md`
