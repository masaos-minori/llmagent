## Goal

Make `tools/check_adr_invariant_matrix.py` report each malformed matrix row and a missing or
empty index matrix as a finding with file and line (REQ-002), keeping every existing finding and
the output format unchanged.

## Scope
**Release unit**: matrix-gaps

Modifies only `tools/check_adr_invariant_matrix.py`. Row 2's `malformed_table_rows()` (new) is the
input; row 1's fixtures pin the findings.

## Assumptions
- `collect_issues` (lines 416-461) is the single collection point and the missing-`ADR_INDEX`
  early return (lines 418-420) stays byte-identical.
- Reporting lives in `collect_issues`, not inside `_matrix_rows`, so `tools/generate_reference_table.py`
  (which imports `_matrix_rows`, `_read_lines`, `_split_row`, `ADR_INDEX` at lines 950-958) keeps
  its behavior (Plan Assumption, consumer scan re-verified 20261212).

## Design decisions
- One `Issue` per malformed row with `severity="ERROR"`, `file` set to the checked ADR file's
  relative name, `line_no` set to the row line, and a message naming the expected header cell count
  versus the row's cell count — reusing the existing `(file, line_no, severity, message)` shape
  already documented in `tools/TOOL_DESCRIPTIONS.md`, which therefore stays unchanged.
- Missing or empty index matrix: when the invariant matrix heading exists but yields no header and
  data rows (or a header only), emit one `Issue` on the index file instead of returning silently.

## Alternatives considered
- Warning severity for malformed rows: rejected — a dropped row already proved to hide findings in
  the Issue's reproduction; ERROR matches the existing matrix findings.

## Implementation
### Target file
`tools/check_adr_invariant_matrix.py`

### Procedure
1. In `collect_issues`, call `malformed_table_rows()` (new, from `tools._adr_matrix_core`) for the
   index matrix and each body `### Automated Tests` table and append one `Issue` per returned row.
2. Add the missing-or-empty index-matrix `Issue` at the point where the index matrix is read.
3. Keep the sort order (file, line) and the existing text/JSON output paths unchanged; the findings
   flow through them automatically.

### Method
- Import the helper alongside the existing `tools._adr_matrix_core` imports; no other module changes.
- Keep the file within its current size class (19793 bytes, no baseline row, below the 32768-byte gate).

### Details
- Body tables: only ADR body files that have the `### Automated Tests` heading are scanned, mirroring
  `_body_automated_tests_rows`; a body without the table gains no finding.
- The message must quote the row's line number so the AC-2 fixtures can assert on it.

## Compatibility considerations
- `tools/TOOL_DESCRIPTIONS.md` stays unchanged (Plan Reference Files: its rows do not name these
  behaviors). Pre-commit and CI consume text mode and the JSON mode: both already sort and render
  these `Issue` fields.
- If the live corpus produced a new malformed-row finding it would be reported, not fixed here
  (Plan Risk mitigation); measured 20261212: the checker exits 0 today.

## Security considerations
- N/A: repository Markdown parsing only.

## Rollback considerations
- Revert this file's commit together with rows 1-2 (release unit matrix-gaps).

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` | row 1 fixtures pass |
| 2 | `uv run python tools/check_adr_invariant_matrix.py` | exit 0 on the live corpus |
| 3 | `uv run python tools/generate_reference_table.py --check` | no drift |
| 4 | `uv run ruff check tools/check_adr_invariant_matrix.py` and `uv run mypy tools/check_adr_invariant_matrix.py` and `uv run bandit -q tools/check_adr_invariant_matrix.py` | no findings |
| 5 | mutation check: remove the helper call or the missing-matrix `Issue` and confirm the matching fixture fails | expected failure |

## Completion criteria
- A short row, a long row, and a missing or empty index matrix each produce one `Issue` with file
  and line, and the existing empty-`Implementation` and missing-column findings are unchanged (AC-2).
- The live corpus still exits 0 and the reference generator reports no drift (AC-7).

## Out of Scope
- Parser internals in `tools/_adr_matrix_core.py` (row 2).
- `tools/check_adr_preservation.py` (Reference File, read-only).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Report malformed rows from `malformed_table_rows()` in `collect_issues` | Completed | 20261212-181439 | 20261212-181439 | REQ-002, AC-2 landed in release unit matrix-gaps (commit 9b2f63a9b) |
| 2 | Add the missing-or-empty index-matrix finding | Completed | 20261212-181439 | 20261212-181439 | REQ-002, AC-2 landed in release unit matrix-gaps (commit 9b2f63a9b) |
| 3 | Verify with row 1 fixtures and run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-181439 | 20261212-181439 | landed in release unit matrix-gaps (commit 9b2f63a9b) |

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
- **Requirement ID**: `REQ-002` (malformed or missing matrix reported)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tools/check_adr_invariant_matrix.py`
