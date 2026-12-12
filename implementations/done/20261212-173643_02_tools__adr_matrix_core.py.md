## Goal

Fix the matrix parser in `tools/_adr_matrix_core.py`: `_split_row` splits only on unescaped
pipes (REQ-001), and rows whose cell count differs from the header are returned to the caller
instead of being dropped (REQ-002).

## Scope
**Release unit**: matrix-gaps

Modifies only `tools/_adr_matrix_core.py`. Row 3 surfaces the returned rows as findings;
row 1's fixtures pin the behavior.

## Assumptions
- The verified consumers are `tools/check_adr_invariant_matrix.py` and the lazy import in
  `tools/generate_reference_table.py` (`ADR_INDEX`, `_matrix_rows`, `_read_lines`, `_split_row`,
  lines 950-958, re-verified 20261212): `generate_reference_table.py` reuses `_matrix_rows` and
  `_split_row` directly, so the escaped-pipe fix improves its view too and no consumer may see a
  changed `_matrix_rows` return shape.
- `check_adr_invariant_matrix.py` is imported (not shelled out) by
  `tools/generate_reference_table.py`, so this file and row 3 land in the same change set (Plan
  `compute_plan_dependency_order.py` output).

## Design decisions
- Split with `re.split(r'(?<!\\)\|', ...)` inside `_split_row` (lines 87-88): the escaped pipe
  stays inside the cell text; cell stripping behavior is otherwise unchanged (AC-1).
- Add one module-level helper `malformed_table_rows()` (new) that, for a table's header and data
  rows, returns `(line_no, cell_count, header_count)` for every data row whose count differs from
  the header. `_body_automated_tests_rows` (line 134 filter) and `_index_evidence` (lines 192-196
  skip) keep yielding only well-shaped rows to their existing consumers; the helper is the new
  path row 3 consumes, so REQ-002 reporting never changes `_matrix_rows` or `_split_row` callers.

## Alternatives considered
- Return malformed rows from `_body_automated_tests_rows` itself: rejected — its consumers index
  columns positionally and would crash or misread; the Plan requires the existing findings to stay
  identical (AC-2).
- Reporting inside `_matrix_rows`: rejected — `tools/generate_reference_table.py` consumes it and
  must not gain findings (Plan Assumption, consumer scan).

## Implementation
### Target file
`tools/_adr_matrix_core.py`

### Procedure
1. Rewrite `_split_row` (lines 87-88) to split on unescaped pipes only.
2. Add `malformed_table_rows()` (new) covering the index matrix tables and the body
   `### Automated Tests` tables, mirroring how `_first_table_after` (lines 109-121) locates tables.
3. Keep `_body_automated_tests_rows` and `_index_evidence` yielding only header-length rows
   (behavior-preserving for existing findings: empty-`Implementation` and missing-column stay as is).
4. Stay within the 32768-byte gate (file is 10926 bytes, no baseline row).

### Method
- Keep the module standard-library-only (current import contract); no new dependencies.
- Type the helper's return as a list of tuples so row 3 can build `Issue` objects directly.

### Details
- `_index_evidence`'s `len(cells) < 2` skip (lines 192-196) stays as a defensive guard; malformed
  rows are additionally visible through `malformed_table_rows()` (new) so the checker can name the
  line.
- `malformed_table_rows()` (new) must count cells exactly as `_split_row` counts them after the
  REQ-001 fix, so an escaped pipe never creates a false malformed finding.

## Compatibility considerations
- `tools/TOOL_DESCRIPTIONS.md` stays unchanged: its rows describe output fields and callers, not
  cell-splitting internals (Plan Reference Files).
- `generate_reference_table.py --check` must report no drift after the change (live-corpus run).

## Security considerations
- N/A: pure text parsing of repository-owned Markdown.

## Rollback considerations
- Revert this file's commit together with rows 1 and 3 (release unit matrix-gaps).

## Validation plan
| Step | Command | Expected outcome |
|---|---|---|
| 1 | `uv run pytest tests/tools/test_check_adr_invariant_matrix.py -q` | row 1 fixtures pass |
| 2 | `uv run python tools/check_adr_invariant_matrix.py` | exit 0 on the live corpus |
| 3 | `uv run python tools/generate_reference_table.py --check` | no drift |
| 4 | `uv run ruff check tools/_adr_matrix_core.py` and `uv run mypy tools/_adr_matrix_core.py` and `uv run bandit -q tools/_adr_matrix_core.py` | no findings |
| 5 | mutation check: revert `_split_row` or the helper and confirm the matching row 1 fixture fails | expected failure |

## Completion criteria
- `_split_row(r"| a \| b | c |")` returns two cells (AC-1).
- A short, a long, and a missing-header-column row are returned by `malformed_table_rows()` (new)
  with their line numbers, and existing findings are byte-identical (AC-2).
- Live corpus stays clean and the reference generator reports no drift.

## Out of Scope
- Emitting `Issue` objects (row 3) and the missing/empty-matrix finding (row 3).
- `tools/check_adr_preservation.py` and the history-cleanup marker (Plan Out-of-Scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite `_split_row` to split on unescaped pipes | Completed | 20261212-181439 | 20261212-181439 | REQ-001, AC-1 landed in release unit matrix-gaps (commit 9b2f63a9b) |
| 2 | Add `malformed_table_rows()` helper and keep existing consumers unchanged | Completed | 20261212-181439 | 20261212-181439 | REQ-002, AC-2 landed in release unit matrix-gaps (commit 9b2f63a9b) |
| 3 | Add tests via row 1 fixtures and run the validation sequence (`rules/toolchain.md`) | Completed | 20261212-181439 | 20261212-181439 | landed in release unit matrix-gaps (commit 9b2f63a9b) |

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
- **Requirement ID**: `REQ-001` (escaped-pipe cell split), `REQ-002` (malformed rows surfaced)
- **Source issue**: `issues/20261210-092951_adrval001_adr-validator-gap-hardening.md`
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261211-101139_adrval001_adr-validator-gap-hardening.md`
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261212-173643
- **Related target files**: `tools/_adr_matrix_core.py`
