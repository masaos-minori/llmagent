## Goal
- `REQ-003`, `REQ-004`, `REQ-006`: cut the Related Tests cell and the path at 100 characters unless `--full`, report a target-table row whose cell count differs from the header, and keep `main` at complexity C (15) or lower.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `argparse` with `plan` and `--full`, the helpers `_clip`, `cell_count_mismatches` (new), and the printing helpers moved out of `main`, the module docstring and usage line, and the companion test file below.
- Not in scope: `parse_rows`, `tools/_workitem_markdown.py` (`parse_table`, `target_rows`), the companion rules, exit codes.

## Assumptions
- `target_rows` keeps a mismatched row (`mismatch="keep"`) and reads columns by header name, so `TargetRow.line_index` equals the `TableRow.index` of the same line; the warning maps a table row to its `seq` through that index and ignores a placeholder row that `target_rows` skips.
- The companion computation uses the full cell text; only the printed line is cut (`REQ-003`).
- The warning prints after the row lines and before the companion lines, and the exit code stays 0.
- Existing tests monkeypatch `sys.argv` to `[tool, plan]`; `parse_args(None)` reads `sys.argv[1:]`, so they stay valid.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` listed three changed files (`skills/plan-to-implementation-procedure/workflow.md` by the wfimp009 change, `tests/agent/workflow/test_workflow_engine.py`, and `tools/TOOL_DESCRIPTIONS.md`); none carries a claim of this Plan except the Plan's own text about row 13 of the flowrev018 Plan, which was reproduced. The shifted test line numbers (1203 to 1204, 1340 to 1341) were corrected in the Plan.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plan for wfimp014 also targets `tools/TOOL_DESCRIPTIONS.md` and edits other rows. Compatible; document 06 edits the five rows by content, not by line number.
- UNK-02 resolved (2026-12-18): a scan of `plans/` and `plans/done/` with `parse_table(mismatch="keep")` finds 63 Plans with at least one target-table row whose cell count differs from the header, all in `plans/done/` (older Plans written with 5 or 6 columns, and Plans with an unescaped pipe: flowrev018 row 13 has 8 cells); none in `plans/`. The new warning therefore fires on archived Plans only, and the message says it can be a legacy column set.
- The shifted evidence also holds for the gate renderer: `_print_header` is called only from `render_summary`; the failures-only branch uses `_print_count_header` and prints no list.
- The only text that relies on the full list in the default output is the last sentence of the `run_validation_gates.py` detail row ("use the default output to compare the list with the staged set"); document 06 changes it to name `--verbose`.

## Design decisions
- `main(argv=None)` parses arguments, then calls small helpers (`_named_by` (new), `_print_rows`, `_print_warnings` (new), `_print_companions` (new), `_print_duplicates` (new)), which brings `main` well below its current C (15) (`REQ-006`).
- `cell_count_mismatches` (new) is a separate public function returning `(seq, cells, header_cells)` tuples so the test and the UNK-02 scan call it without printing.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--brief` option, cutting only the Related Tests cell, a `parse_table` change) and why they were not chosen.

## Implementation
### Target file
`tools/check_plan_target_rows.py`

### Procedure
1. Complete the companion tests first and run them: the truncation, `--full` flag, and warning tests fail against the current tool.
2. Add `import argparse`, extend the `tools._workitem_markdown` import with `TARGET_FILES_HEADING`, `parse_table`, `section_bounds`, add `_MAX_CELL_CHARS` (new), `_clip`, and `cell_count_mismatches` (new).
3. Split `main` as Method says and add `--full`.
4. Update the module docstring (Usage line with `[--full]`, the warning, the cut).
5. Re-run the tests, then the static checks (`ruff`, `mypy tools/check_plan_target_rows.py`, `bandit`, `radon cc -s`: `main` at C (15) or lower, new functions at B or lower, `vulture`).

### Method
```python
_MAX_CELL_CHARS = 100


def _clip(text: str, full: bool) -> str:
    """The cell text; past 100 characters it is cut to 97 plus ``...`` unless *full*."""
    if full or len(text) <= _MAX_CELL_CHARS:
        return text
    return text[: _MAX_CELL_CHARS - 3] + "..."


def cell_count_mismatches(text: str) -> list[tuple[int, int, int]]:
    """(seq, cells, header cells) of each target row whose cell count differs from the header."""
    lines = text.splitlines()
    bounds = section_bounds(lines, TARGET_FILES_HEADING)
    if bounds is None:
        return []
    table = parse_table(lines, bounds[0] + 1, bounds[1], mismatch="keep", contiguous=False)
    if table is None:
        return []
    seq_by_line = {row.line_index: row.seq for row in target_rows(lines)}
    return [
        (seq_by_line[row.index], len(row.cells), len(table.header))
        for row in table.rows
        if len(row.cells) != len(table.header) and row.index in seq_by_line
    ]
```
- Row line: `print(f"row {row['seq']} {_clip(row['path'], full)} | tests: {_clip(row['tests'], full)}")`.
- Warning line: `print(f"warning: row {seq} has {cells} cells, the header has {header}; an unescaped \"|\" in a cell splits it, and a Plan written with an older column set has fewer cells")`.
- Arguments: `parser.add_argument("plan", help="plans/<plan>.md")` and `parser.add_argument("--full", action="store_true", help="print the Related Tests and path cells without the 100-character cut")`.
- `main` order: parse, read the file, `rows = parse_rows(text)`, `named_by = _named_by(rows)`, print `rows: N`, the row lines, the warnings, the companion lines and counts, the duplicates; `return 0`.

### Details
- Keep the printed text of the unchanged lines byte-identical for short cells (`rows: N`, `companion: ...`, `companion test rows:`, `documents to generate:`, `duplicate rows:`): the pinned tests and the generators' users read them.
- The 8-cell row 13 of the flowrev018 Plan (`plans/done/20261216-211257_flowrev018_replace-connection-escape-hatch.md`) is the live check: the tool prints the warning for row 13 only.

### Companion test files
- `tests/tools/test_check_plan_target_rows.py`
  - Procedure: Add a helper that runs `tool.main()` with extra arguments, and tests: a Related Tests cell of 150 characters (a backticked test path followed by filler) prints as 97 characters plus `...` and a companion is still detected from the full text; the same plan with `--full` prints the whole cell; a path cell over 100 characters is cut the same way; a row with 8 cells against the 7-cell header prints `warning: row 2 has 8 cells, the header has 7` and the run returns 0; a well-formed plan prints no `warning`; a placeholder row (`N/A`) with a different cell count prints none; `cell_count_mismatches` (new) returns `[(2, 8, 7)]` for that plan.
  - Validation: `uv run pytest tests/tools/test_check_plan_target_rows.py -v`: the new tests fail before the code change (unknown `--full`, no warning, no cut) and all pass after it; the existing tests are unchanged.

## Compatibility considerations
N/A: exit codes and gate selection are unchanged; only the text of two outputs changes, and each has an option that prints the previous text.

## Security considerations
N/A: both tools read repository text and print it; nothing is executed or written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_check_plan_target_rows.py -v`.
- `uv run python tools/check_plan_target_rows.py plans/done/20261216-211257_flowrev018_replace-connection-escape-hatch.md | rg warning`: one line for row 13; exit 0.
- `uv run python tools/check_plan_target_rows.py plans/20261218-131358_wfimp012_tool-output-verbosity.md | rg -c warning`: no output (zero).
- Static checks as in Procedure step 5.

## Completion criteria
- Cells over 100 characters print as 97 characters plus `...` by default and in full with `--full`; the counts and companions are unchanged.
- A row with a different cell count prints the warning; a well-formed Plan prints none; the exit code stays 0.
- `main` is C (15) or lower; new functions are B or lower; the companion tests fail on the previous tool and pass on the new one.

## Out of Scope
- Every file other than the target and its companion test; the other Plans that edit the same files (see Assumptions).
- `tools/_workitem_markdown.py`, other tools' output (UNK-01), editing the archived Plans.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the companion tests and confirm the new tests fail | Completed | 20261218-151311 | 20261218-151311 | Files: tools_check_plan_target_rows.py.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Add `_clip`, `cell_count_mismatches` (new), the `--full` option, and the helpers split out of `main`; update the docstring | Completed | 20261218-151311 | 20261218-151311 | Done with the change; checks recorded in the last row |
| 3 | Run the live check on the flowrev018 Plan and the static checks | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; mutation checks fail as expected; flowrev018 row 13 warned, main A (1) |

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
- **Requirement ID**: `REQ-003`, `REQ-004`, `REQ-006`
- **Source issue**: issues/20261217-195123_wfimp012_tool-output-verbosity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131358_wfimp012_tool-output-verbosity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143837
- **Related target files**: `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`
