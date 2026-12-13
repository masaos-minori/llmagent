## Goal
- Expose the `Reason for Modification` cell on `TargetRow` through the shared table parser, so the overlap tool reads
  it through the single canonical parser instead of parsing the header itself (REQ-001; AC-1).

## Scope
**Release unit**: red tests, shared field, and option

- In scope: `tools/_workitem_markdown.py` — the `TargetRow` fields (lines 75-83), the `_DEFAULT_COLUMNS` template
  positions (line 40), and the column resolution and construction in `target_rows()` (lines 255-301).
- Out of scope: every other shared-base function (`parse_table()`, `table_data_range()`, `split_cells()`), the other
  consumers listed in `tools/TOOL_DESCRIPTIONS.md` row 100, and the overlap tool itself (row 3).

## Assumptions
- `target_rows()` is the only `Implementation Target Files` table parser and every consumer tool reads it (fourteen at
  the recorded revision; re-verified at HEAD `fab008110`: ten modules import it), so exposing the cell here is the
  recommended option the Plan adopts (UNK-01); a local parse in the overlap tool would duplicate the header resolution
  this module already owns.
- No consumer enumerates the dataclass fields (re-confirmed at HEAD `fab008110`: `view_workitem.py`'s `asdict`/`fields`
  apply only to its own `Item`): the remaining consumers read named attributes, `tools/check_plan_target_rows.py`
  32-35 builds its own dict from `seq`/`path`/`tests`/`requirement`, and `tools/view_workitem.py` 325,358 serializes its
  own `Item`, so a field with a default changes no existing output.
- The only construction site is line 292, inside this module, so the field is added at one place.
- Module size is 11009 B against `DEFAULT_LIMIT` 32768 B with no baseline row.

## Design decisions
- `reason: str = ""` is the contract: an empty string for a row without the cell, so a caller never has to handle a
  missing column.
- Header lookup takes precedence over the template position; template position 2 is the fallback, matching the pattern
  already used for `responsibility`, `requirement`, and `tests`.

## Alternatives considered
- Adding the reason position to `_DEFAULT_COLUMNS` only, without header resolution: rejected, a plan whose header names
  the columns differently would resolve to the wrong column, and the existing three columns already resolve by header.

## Implementation
### Target file
`tools/_workitem_markdown.py`

### Procedure
- Add the field `reason` (new) to `TargetRow` with the default `""`, after the existing fields.
- Add the reason position to `_DEFAULT_COLUMNS` as template position 2, keeping the existing entries.
- In `target_rows()`, resolve the reason column by the header name `reason for modification` with the template position
  as the fallback, using the same `columns` and `positions` mechanism the other three columns use, and pass the resolved
  cell into the `TargetRow` construction.
- Do not change the path resolution, the placeholder-cell skip, or the seven-column guard absence.

### Method
- One added entry in the existing `columns` mapping rather than a new lookup path, so the fallback rule stays in one
  place.

### Details
- Field order keeps `seq` and `line_index` first, then the cell fields. `reason` carries the only default, and a
  dataclass requires defaulted fields after non-defaulted ones, so `reason` is last in the field list and the positional
  construction at line 292 appends the reason cell last.

## Compatibility considerations
- Consumers read named attributes only, so no consumer output changes; the corpus test in
  `tests/tools/test_workitem_markdown.py` line 286 reads every plan in the corpus through this parser and must still
  pass unchanged.
- The `plan-target-overlaps` hook runs the overlap tool with default arguments, which does not print row cells, so the
  hook behavior is unchanged.
- `tools/TOOL_DESCRIPTIONS.md` row 100 must name the newly exposed column in the same change (row 7 of this Plan).

## Security considerations
- N/A: table parsing only, no shell, no path writes.

## Rollback considerations
- Revert the commit; the field disappears and the overlap tool's print path loses its source, so the overlap tests must
  be re-run after a revert.

## Validation plan
- `uv run pytest tests/tools/test_workitem_markdown.py` — the reason-cell test is red before this change and green after it
- `uv run ruff format tools/_workitem_markdown.py`, `uv run ruff check tools/_workitem_markdown.py`,
  `uv run mypy tools/_workitem_markdown.py`, `uv run bandit tools/_workitem_markdown.py`
- Mutation check: revert the field and confirm its test fails
- Coverage: `uv run pytest tests/tools/ --cov=tools --cov-report=term` (this module is 100% at HEAD) and
  `uv run diff-cover coverage.xml --compare-branch=HEAD --fail-under=90`
- `uv run python tools/check_tool_descriptions_sync.py` and `uv run python tools/run_validation_gates.py`

## Completion criteria
- `TargetRow` exposes the reason cell resolved by header and by template position 2, the default is an empty string, and
  every existing consumer and test still passes.

## Out of Scope
- Printing the cells (row 3) and the catalog text (row 7).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `reason` field, the template position, and the header-resolved lookup | Completed | 2026-12-13 | 2026-12-13 | reason field last (dataclass default order); `_DEFAULT_COLUMNS` reason: 2; header `reason for modification` |
| 2 | Run the module test, the tool sequence, the mutation check, and the gates | Completed | 2026-12-13 | 2026-12-13 | 39 passed; ruff/mypy/bandit clean; mutation (constructor arg removed) -> only the two reason tests fail; module 100% covered |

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
- **Requirement ID**: `REQ-001` (`Reason for Modification` exposed on `TargetRow` in the shared parser)
- **Source issue**: issues/20261211-104225_ovlap001_show-overlap-row-details.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261212-192638_ovlap001_show-overlap-row-details.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261213-020357
- **Related target files**: `tools/_workitem_markdown.py`
