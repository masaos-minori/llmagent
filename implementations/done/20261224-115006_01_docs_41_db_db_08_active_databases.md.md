## Goal
Remove the store count from the scoped-term sentence (`REQ-001`).

## Scope
**Release unit**: N/A: not part of a release unit
- Line 33, the final clause of the paragraph that defines the two classification axes.

## Assumptions
- The clause is the only count in this document (`rg -n -i "seven|six|five" docs/41_db/db_08_active_databases.md`).

- The four-platform-database enumeration is a defined term and stays untouched; `db_07` line 85 counts attributes and stays untouched.

## Design decisions
- State the contrast by reference: the term is narrower than the store inventory of this document.

## Alternatives considered
- Keeping the numerals and updating them: rejected in the Plan Design (the maintenance hazard remains).

## Implementation
### Target file
`docs/41_db/db_08_active_databases.md`

### Procedure
- Replace `it is narrower than the inventory of the seven stores in this document.` by `it is narrower than the full store inventory in this document.`

### Method
- Use Edit with the clause as old text.

### Details
- Run `rg -n -i "seven stores" docs/41_db/db_08_active_databases.md`; expect no hit.

## Compatibility considerations
- Documentation only. No tool or test reads these sentences; the defined term `platform database` and its enumerated list stay unchanged.

## Security considerations
N/A: documentation only; no approval text is touched.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_structure.py "docs/**/*.md"`
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- The sentence names no store count and keeps its meaning.

## Out of Scope
- The four-database enumeration in the same sentence.

- The `platform database` definition, ADR text, and Approval Record history.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261224-115427 | 20261224-115427 | Documentation edits applied; ADR checkers and validation gates pass |
| 2 | Run the documentation checkers named in `rules/tool-gates.md` | Completed | 20261224-115427 | 20261224-115427 | Documentation edits applied; ADR checkers and validation gates pass |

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
- **Source issue**: issues/20261224-113002_adrfu001_db-remove-store-counts.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261224-113921_adrfu001_db-remove-store-counts.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261224-115006
- **Related target files**: `docs/41_db/db_08_active_databases.md`
