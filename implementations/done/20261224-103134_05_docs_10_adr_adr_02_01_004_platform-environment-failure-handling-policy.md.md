## Goal
Update the Related ADRs line for ADR-008 (`REQ-002`).

## Scope
**Release unit**: count-free wording
- Line 375 only.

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
`docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`

### Procedure
- Replace 'ADR-008: Seven SQLite Stores: Separation and Lifecycle' by 'ADR-008: SQLite Stores: Separation and Lifecycle'.

### Method
- Use Edit with enough surrounding text to be unique.

### Details
- Line 362 is a history amendment bullet and stays.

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261224-095254_adrrev006_adr008-remove-store-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100631_adrrev006_adr008-remove-store-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103134
- **Related target files**: `docs/10_adr/adr_02_01_004_platform-environment-failure-handling-policy.md`
