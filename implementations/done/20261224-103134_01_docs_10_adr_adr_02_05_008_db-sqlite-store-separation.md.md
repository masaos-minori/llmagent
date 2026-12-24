## Goal
Remove the store counts from ADR-008 and record the change as a pending amendment (`REQ-001`).

## Scope
**Release unit**: count-free wording
- Front matter title (line 2), H1 (26), Summary (41), DD-25 (142), DD-26 (143), INV-19 (284), the verification table (331 and the INV-19 cell), and a pending bullet.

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
`docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`

### Procedure
- Title and H1: replace 'Seven SQLite Stores' by 'the SQLite Stores' so both read 'ADR-008: Separation and Lifecycle Policy for the SQLite Stores'.
- Summary (line 41): 'canonicalizes seven SQLite stores and their lifecycle policy' becomes 'canonicalizes the SQLite stores listed in the Recovery Policy Matrix and their lifecycle policy'.
- DD-25 and INV-19: 'the seven stores never share a physical path' becomes 'no two stores of the Recovery Policy Matrix share a physical path'.
- DD-26: 'All seven SQLite stores must have' becomes 'Every store of the Recovery Policy Matrix must have'; 'the six stores other than `eventbus.sqlite`' becomes 'the stores other than `eventbus.sqlite`'.
- Verification table: 'the six configured store paths' becomes 'the configured store paths', 'the path check covers the six configured paths' becomes 'the path check covers the configured paths', 'INV-19 (the seven stores, including' becomes 'INV-19 (the stores of the matrix, including', and 'all six stores are covered' becomes 'all registered stores are covered'.
- Append `- **Current Decision Approval (pending)**: ADR-008 title, Summary, DD-25, DD-26, INV-19, and the verification table state the store scope by the Recovery Policy Matrix and no longer repeat a store count; the change awaits maintainer approval, the approver, date, and scope are not recorded, and it is tracked by AAL-NNN.` to the Approval Record.

### Method
- Use Edit with enough surrounding text to be unique.

### Details
- Leave lines 428 and 429 (history bullets) untouched.
- Run `uv run python tools/check_adr_preservation.py` once and record its output in the work report (UNK-02); use its expected-change option only if the owner approved.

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
- **Related target files**: `docs/10_adr/adr_02_05_008_db-sqlite-store-separation.md`
