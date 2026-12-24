## Goal
Remove the stale count from the module docstring (`REQ-003`).

## Scope
**Release unit**: count-free wording
- Docstring lines 2 and 4 only.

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
`tools/check_db_separation.py`

### Procedure
- Line 2: 'SQLite six-store separation boundaries' becomes 'SQLite store separation boundaries'.
- Line 4: 'Statically verifies that the six logical databases' becomes 'Statically verifies that the logical databases'.

### Method
- Use Edit with enough surrounding text to be unique.

### Details
- The matrix-consistency Plan edits the `_QUALIFIED_RE` pattern of this file on other lines.

## Compatibility considerations
- Documentation (and one docstring) only; Decision Detail and invariant numbers are unchanged, so cross references by ID stay valid. The ADR title is cited as text by the index, guide, and two Related ADRs lines, all changed in this release unit.

## Security considerations
N/A: documentation only; no approval text is written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_db_separation.py -q`
- `uv run ruff check tools/check_db_separation.py` and `uv run mypy tools/check_db_separation.py`
- `uv run python tools/check_db_separation.py`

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
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-24 | 2026-12-24 |  |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261224-095254_adrrev006_adr008-remove-store-count.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-100631_adrrev006_adr008-remove-store-count.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-103134
- **Related target files**: `tools/check_db_separation.py`
