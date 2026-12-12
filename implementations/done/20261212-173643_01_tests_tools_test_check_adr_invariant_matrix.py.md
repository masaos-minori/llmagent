## Goal

Add failing fixtures to `tests/tools/test_check_adr_invariant_matrix.py` that pin the two
validator gaps the Issue reproduces: `_split_row` splitting on an escaped pipe (REQ-001) and
malformed or missing invariant-matrix rows passing silently (REQ-002). The fixtures stay red
until Plan Phases 2-3 land.

## Scope
**Release unit**: matrix-gaps

Modifies only `tests/tools/test_check_adr_invariant_matrix.py`. Row 2 (`tools/_adr_matrix_core.py`)
and row 3 (`tools/check_adr_invariant_matrix.py`) own the fixes; this row owns the failing fixtures
first (Plan `Implementation steps` Phase 1).

## Assumptions
- The module already builds matrix and body tables as line lists with the `_matrix`, `_body`, and
  `_index` helpers and calls the checker functions directly; new fixtures follow that shape
  (checked 20261212 against the module).
- `_split_row` is imported from `tools._adr_matrix_core` if the module does not already re-export it.
- Plan UNK-01/UNK-02 do not touch this row; the exemption fixtures live in row 6.

## Design decisions
- One fixture per reproduced gap (escaped pipe, short row, long row, missing header column, missing
  or empty index matrix), each with a positive (finding expected) and a negative (no finding) case,
  so a later over-fix is also pinned.
- Fixture content is synthetic table text under the module's existing helpers, not the live
  `docs/10_adr/adr_01_index.md`, so the cases do not drift with corpus edits.

## Alternatives considered
- Assert against the live ADR Index: rejected — the live corpus is clean today (measured 20261212:
  `check_adr_invariant_matrix.py` exits 0), so a clean corpus cannot pin the gap.

## Implementation
### Target file
`tests/tools/test_check_adr_invariant_matrix.py`

### Procedure
1. Add a unit case for AC-1: `_split_row(r"| a \| b | c |")` returns two cells (the escaped pipe
   stays inside a cell), and a case asserting an ordinary `|` still splits.
2. Add fixtures for a short row (fewer cells than the header), a long row (more cells), and a body
   table with a missing header column: each produces exactly one finding naming the row's line
   number, and the well-shaped neighbour row produces none.
3. Add fixtures for a missing index matrix (heading with no table) and an empty index matrix
   (header only): each produces one finding on the index file; a matrix with one valid row does not.
4. Confirm every new fixture fails before Plan Phases 2-3 land and passes after (REQ-007, AC-1, AC-2).

### Method
- Reuse the module's `_matrix`/`_body`/`_index` helpers and existing assertion style
  (issue `file`, `line_no`, `severity`), so the new cases read like the existing ones.
- Name each test after the gap and acceptance criterion (for example
  `test_escaped_pipe_keeps_one_cell_ac1` (new)) so failing output names the criterion.

### Details
- Short-row fixture: header of 3 columns, one data row of 2 cells; assert one finding whose
  `line_no` is the data row. Long-row fixture is its mirror (4 cells).
- Missing-empty-matrix fixtures: keep the matrix heading the checker looks for; the negative case
  adds one valid data row and asserts no finding.
- Existing empty-`Implementation` and missing-column tests stay byte-identical: they are the
  regression baseline for AC-2's unchanged findings.

## Compatibility considerations
- Additive tests only; no existing assertion changes. The new cases fail until rows 2-3 land, so
  rows 1-3 land in one change set (release unit matrix-gaps) and the suite is never red in the
  repository.

## Security considerations
- N/A: synthetic fixture strings only.

## Rollback considerations
- Revert this file's commit; the cases are additive.

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` before rows 2-3 land | only the new cases fail, naming AC-1/AC-2 |
| 2 | `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` after rows 2-3 land | all cases green |
| 3 | `uv run ruff check tests/tools/test_check_adr_invariant_matrix.py` and `uv run mypy tests/tools/test_check_adr_invariant_matrix.py` | clean |
| 4 | mutation check: revert row 2 or row 3 and confirm the matching fixture fails | expected failure |

## Completion criteria
- The escaped-pipe, short-row, long-row, missing-header-column, missing-matrix, and empty-matrix
  fixtures exist with their negative cases and pass after rows 2-3 land (AC-1, AC-2, AC-7).
- Every previously passing test in the module still passes.

## Out of Scope
- Any change to `tools/_adr_matrix_core.py` or `tools/check_adr_invariant_matrix.py` (rows 2, 3).
- Link and quality-exemption fixtures (rows 4, 6).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the escaped-pipe and malformed-row fixtures and confirm they fail | Completed | 20261212-181439 | 20261212-181439 | REQ-001, REQ-002, AC-1, AC-2 landed in release unit matrix-gaps (commit 9b2f63a9b) |
| 2 | Add the missing/empty index-matrix fixtures and confirm they fail | Completed | 20261212-181439 | 20261212-181439 | REQ-002, AC-2 landed in release unit matrix-gaps (commit 9b2f63a9b) |
| 3 | Run the validation sequence (`rules/toolchain.md`) after rows 2-3 land | Completed | 20261212-181439 | 20261212-181439 | landed in release unit matrix-gaps (commit 9b2f63a9b) |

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
- **Requirement ID**: `REQ-001` (escaped-pipe cell split), `REQ-002` (malformed or missing matrix
  reported), `REQ-007` (fixture fails before its fix)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tests/tools/test_check_adr_invariant_matrix.py`
