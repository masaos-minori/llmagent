## Goal
Generate the table skeleton when the section has no data row and apply an optional column map (`REQ-002`).

## Scope
**Release unit**: traceability-write

## Assumptions
- `insert_rows` replaces only the `REQ-001` placeholder row and raises `no placeholder row to replace` otherwise (lines 154-171); `build_rows` returns rows with empty Source and Status cells (lines 127-150); `main` has `plan`, `--insert`, and the dry-run argument (lines 174-205).
- The seven-column header is the one of `templates/requirement-traceability.md`.

## Design decisions
- When the section holds no data row and no table, `insert_rows` writes the header, the separator, and the rows after the section's introductory line; when it holds the placeholder row, behavior is unchanged; any other row still refuses.
- `--columns FILE` is read once by `load_columns` (new) and applied to the generated rows by `apply_columns` (new) before insertion: only an empty Source or Status cell, or a test cell equal to `N/A`, is filled.

## Alternatives considered
N/A: the Plan fixed the approach.

## Implementation
### Target file
`tools/generate_requirement_traceability.py`

### Procedure
1. Add `load_columns(path: Path) -> dict[str, dict[str, str]]` (JSON object keyed by Requirement ID with optional `source`, `status`, `test`); refuse a non-object or unreadable file with `Refusal`.
2. Add `apply_columns(rows: list[str], columns: dict[str, dict[str, str]]) -> list[str]` that parses each generated row's cells and fills the allowed ones.
3. Extend `insert_rows` to handle a section with no table (skeleton) before the placeholder logic.
4. Add `--columns` to `_parse_args` and apply it in `main` before `insert_rows`.

### Method
- Keep each function short; reuse the row layout of `build_rows` (`| REQ | source | `path` | steps | AC | tests | status |`).

### Details
- New symbols: `load_columns` (new), `apply_columns` (new). Size 8041 bytes before; measure after.

## Compatibility considerations
N/A: no change to existing behavior beyond the stated addition; defaults, flags, and exit codes of existing paths stay as they are.

## Security considerations
N/A: no input from outside the repository or privilege change.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run pytest tests/tools/test_generate_requirement_traceability.py -q`; mutation check: drop the column application and confirm the fill tests fail; ruff, mypy, bandit on the file; size gate.

## Completion criteria
- A bare heading gets a complete table; a column map fills empty cells only; existing behavior is unchanged (`REQ-002`).

## Out of Scope
- Source and Status content; the other tools.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add `load_columns` (new) and `apply_columns` (new) | Completed | 20261211-125237 | 20261211-125237 | Files: tools/generate_requirement_traceability.py |
| 2 | Extend `insert_rows` and the argument parser | Completed | 20261211-125237 | 20261211-125237 |  |
| 3 | Run the tests and the mutation check | Completed | 20261211-125237 | 20261211-125237 | 19 passed; mutation check: dropping apply_columns made test_columns_fill_only_empty_cells fail |
| 4 | Run ruff, mypy, bandit, and the size gate | Completed | 20261211-130158 | 20261211-130158 | ruff, mypy, bandit and the size gate pass; release-unit: row maps to the validation-sequence row and stayed In Progress until the end-of-unit full suite (evidence-write and traceability-write combined): 19233 passed, 1 skipped; coverage xml and diff-cover --fail-under=90 exit 0 (N/A: no scripts/ change) |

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
- **Source issue**: issues/20261211-104223_planfin001_plan-finalize-helpers.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261211-105528_planfin001_plan-finalize-helpers.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261211-111215
- **Related target files**: `tools/generate_requirement_traceability.py`
