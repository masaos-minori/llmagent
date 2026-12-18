## Goal
- Shorten two tool outputs that the reader skips (the changed-file list of `tools/run_validation_gates.py` and the long cells of `tools/check_plan_target_rows.py`) with a full-output option that prints the previous text, and make the rows tool report a table row whose cell count differs from the header, which is the cause of the fragment seen on the flowrev018 Plan, with no change to exit codes or to what any gate checks.

## Priority
Low

## Scope
- **In-Scope**: the changed-file line of the gate summary (the first five paths and a count of the rest by default, every path under the existing `--verbose`); the Related Tests and path cells of `check_plan_target_rows.py` cut at 100 characters by default and printed in full with a new `--full` option; one new report line for a target-table row whose cell count differs from the header; unit tests; the `--verbose` help text; the tool rows of `tools/TOOL_DESCRIPTIONS.md`; the explanation of the flowrev018 fragment (recorded in Background and in the new warning's text).
- **Out-of-Scope**: which gates run; exit codes of both tools; editing the archived flowrev018 Plan or any other Plan; changing `tools/_workitem_markdown.py` `parse_table` or `target_rows`; other tools' output (UNK-01).
- **Dependencies**: N/A: none.

## Background
- `tools/_validation_gate_report.py` `_print_header` (lines 25-32) prints `", ".join(changed)` on one line whenever `changed` is not empty; for a 122-path change set the Issue measured about 13 KB per run. `--failures-only` already prints the count only (`_print_count_header`, line 47). The renderer, not `tools/run_validation_gates.py`, owns the line; `run_validation_gates.py` only passes `verbose` and `failures_only` through (`_run_gates`, line 401) and holds the `--verbose` help text (line 473).
- `tools/check_plan_target_rows.py` `main` (line 43) prints `row {seq} {path} | tests: {tests}` with the whole cell and takes `sys.argv[1]` without a parser.
- Reproduced (Step 2 of this Plan): `plans/done/20261216-211257_flowrev018_replace-connection-escape-hatch.md` row 13 (`tests/agent/workflow/test_workflow_engine.py`) has 8 cells against a 7-column header: its `Repository Evidence` cell contains `` `rg "_db|get_connection" scripts/agent/workflow/workflow_engine.py` `` and the pipe inside the code span is read as a cell separator (GitHub-flavored Markdown ends a cell at an unescaped pipe even in a code span). `parse_table(..., mismatch="keep")` keeps the row with the extra cell, so the `Related Tests` index (5) lands on the fragment `get_connection" scripts/agent/workflow/workflow_engine.py` finds nothing); the helper does ...`. So it is not a backtick parsing quirk: it is a malformed cell in the Plan, accepted silently by the parser. Rows of the other 13 rows have 7 cells. The cell count of every row is known to `parse_table` but not reported.
- Consumers of `check_plan_target_rows.py`: `skills/plan-to-implementation-procedure/workflow.md` line 247 (read by the agent), `tools/propose_step_mapping.py` (the companion rule only, by name in a docstring; it imports no symbol), and its test; no tool parses its output.

## Problem
- Output the reader skips costs tokens on every cycle, and a row whose cells are shifted by a stray pipe prints a wrong cell without a warning.

## Reason for Change
- Both tools run at every cycle; a silent wrong cell can mislead the companion decision.

## Implementation Intent
- Compact default and full option for both tools; the rows tool recomputes the cell counts with the shared parser and reports a mismatch, leaving the parse and the exit code as they are.

## Requirements
- `REQ-001`: By default the gate summary header prints the changed-file count and at most the first five paths followed by `... and N more (pass --verbose for the full list)`; a change set of five paths or fewer prints exactly the previous line.
- `REQ-002`: With `--verbose` the header prints every path, so the output equals the previous verbose output; `--failures-only` keeps printing no list; exit codes and gate selection are unchanged.
- `REQ-003`: `check_plan_target_rows.py` prints a Related Tests cell or path longer than 100 characters cut to 97 characters plus `...`, and prints it in full with `--full`; the companion computation, the counts, and the exit code use the full text and are unchanged.
- `REQ-004`: `check_plan_target_rows.py` prints one `warning: row {seq} has {n} cells, the header has {h}` line (naming the unescaped-pipe cause) for each target-table row whose cell count differs from the header, after the row lines; the exit code stays 0 and a well-formed Plan prints no new line.
- `REQ-005`: The `--verbose` help text and the index and detail rows of both tools in `tools/TOOL_DESCRIPTIONS.md` describe the new behavior; `uv run python tools/check_tool_descriptions_sync.py` passes.
- `REQ-006`: Unit tests cover REQ-001 to REQ-004; the new functions are at complexity B or lower and `main` of `check_plan_target_rows.py` does not exceed its current C (15).

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `tools/_validation_gate_report.py` | Modify: print a compact changed-file line unless `verbose`; update the module docstring | `_print_header` prints every path (lines 25-32) | `REQ-001`, `REQ-002`, `REQ-006`; AC-1, AC-2 | `_print_header` at lines 25-32, `render_summary` at 86-110 passes `verbose`; `radon cc`: `_render_failures_only` C (11), `render_summary` B (7), `_print_header` A (2); vulture and bandit report nothing (checked in Step 5) | `tests/tools/test_run_validation_gates.py` | Verified |
| `tools/run_validation_gates.py` | Modify: the `--verbose` help text names the full file list | The help at line 473 says only "Print every gate row, including gates whose command needs a runtime argument" | `REQ-005`; AC-5 | `--verbose` argument at lines 473-478; `radon cc`: `run_gate` C (17) (pre-existing, not touched); vulture reports the unused `SOURCE_TOOLCHAIN` import at line 57 and bandit 3 low findings, all pre-existing (checked in Step 5) | N/A: help text only, covered by the test file of the row above | Verified |
| `tests/tools/test_run_validation_gates.py` | Modify: add tests for the compact line, the five-path boundary, `--verbose`, and `--failures-only` | The pinned header test (`test_default_summary_text_is_pinned`, line 1341) uses one path and stays valid; no test covers a long list | `REQ-006`; AC-1, AC-2, AC-6 | `test_default_summary_text_is_pinned` at line 1341, `test_verbose_summary_prints_every_row` at line 1204, `_mixed_results` helper (checked in Step 3) | itself | Verified |
| `tools/check_plan_target_rows.py` | Modify: add `argparse` (path, `--full`), cell truncation, and the cell-count warning; move row printing into helpers so `main` stays at C (15) or lower | `main` (line 43) prints cells in full, reads `sys.argv[1]`, and never checks cell counts | `REQ-003`, `REQ-004`, `REQ-006`; AC-3, AC-4, AC-6 | `main` at line 43 (`radon cc`: C (15)), `parse_rows` at line 30 via `target_rows`; `parse_table(mismatch="keep")` keeps the 8-cell row 13 of the flowrev018 Plan (reproduced in Step 2) | `tests/tools/test_check_plan_target_rows.py` | Verified |
| `tests/tools/test_check_plan_target_rows.py` | Modify: add tests for truncation, `--full`, and the warning | The module pins per-row lines of short cells (line 70) and monkeypatches `sys.argv` (line 37) | `REQ-006`; AC-3, AC-4, AC-6 | `test_each_row_is_printed_with_a_one_indexed_seq` at line 70 and the `argv` fixture at line 37 (checked in Step 3) | itself | Verified |
| `tools/TOOL_DESCRIPTIONS.md` | Modify: update the index and detail rows of `run_validation_gates.py` (lines 248, 413) and `check_plan_target_rows.py` (lines 178, 409), and the `_validation_gate_report.py` row (line 105) | The rows describe the previous output | `REQ-005`; AC-5 | Rows at the cited lines; `tools/check_tool_descriptions_sync.py` guards the file (checked in Step 3) | `tools/check_tool_descriptions_sync.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/_workitem_markdown.py` | `section_bounds`, `parse_table`, and `target_rows` define the cell parsing the warning reuses; not modified | `REQ-004` |
| `plans/done/20261216-211257_flowrev018_replace-connection-escape-hatch.md` | The archived Plan whose row 13 reproduces the fragment; not modified (archived Plans are out of scope) | `REQ-004` |
| `skills/plan-to-implementation-procedure/workflow.md` | Names `check_plan_target_rows.py` at line 247 as the step the agent runs; not modified | `REQ-003` |
| `tools/propose_step_mapping.py` | Documents the same companion rule; imports nothing from the tool; not modified | `REQ-003` |

## Acceptance Criteria
- AC-1 (`REQ-001`): With six or more changed paths the header shows the count, five paths, and the remaining count with the `--verbose` hint; with five or fewer it equals the previous line.
- AC-2 (`REQ-002`): `render_summary(..., verbose=True)` prints all paths and equals the previous output, `--failures-only` prints none, and the existing tests pass without edits to their assertions.
- AC-3 (`REQ-003`): A 200-character Related Tests cell prints as 97 characters plus `...` by default, in full with `--full`, and the companion lines and counts are identical in both modes.
- AC-4 (`REQ-004`): A Plan with one 8-cell row prints one warning line naming that row's seq, the cell counts, and the pipe cause, and still exits 0; a well-formed Plan prints exactly the previous output; running it on the flowrev018 Plan prints the warning for row 13.
- AC-5 (`REQ-005`): The help text and the rows describe the changes and the sync check exits 0.
- AC-6 (`REQ-006`): The new tests fail when the compact line, the truncation, or the warning is removed; the new functions are at B or lower and `main` is at C (15) or lower.

## Tests
- `REQ-001`, `REQ-002`: `render_summary` with 0, 5, 6, and 130 paths in default, verbose, and failures-only modes, and the CLI path of `--verbose`.
- `REQ-003`: a Plan whose Related Tests cell is long, default and `--full`; companion output equal in both.
- `REQ-004`: a Plan with a pipe inside a code span of one cell (8 cells) and a well-formed Plan; exit code 0 in both.
- `REQ-005`: the sync checker.

## Documentation Impact
- `N/A: no docs/*.md describes these tools`; the changes are the help text, the module docstrings, and the tool rows (`REQ-005`).

## Assumptions
- The Issue's "verbose option" for the file list reuses the existing `--verbose` (it already means "print everything the default hides"), so no new flag is added to the gate runner; `--full` is added to the rows tool because it has no verbose option.
- The Issue's "first few paths" is set to five, a module constant; the 100-character cell cut is a constant of the rows tool.
- The fragment is explained and reported, not "fixed" in the parser: changing `parse_table` would change every consumer (`target_rows` is used by about 15 tools) and the Issue forbids changing what a checker detects. The warning is a new report line, the exit code stays 0, and the archived Plan stays as it is.
- Step 3a of `plan-to-implementation-procedure` may see the warning and correct a live Plan (write `\|` in the cell); this Plan does not change that workflow text.
- Overlap judgment (Step 8b): the Plans for wfimp009 and wfimp011 also edit `tools/TOOL_DESCRIPTIONS.md` and the Plan for wfimp011 edits `skills/*` text; they edit other rows. Compatible.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | Whether other tools print long file lists | `rg` for `", ".join(` over `tools/` with changed, files, or paths in the line found one (`_validation_gate_report.py:31`); other print forms were not searched | The implementation step repeats the search for `"\n".join(` and loops that print one path per line and reports candidates as a separate Issue | False |
| UNK-02 | Whether any Plan other than flowrev018 has a row with a cell-count mismatch | Only the flowrev018 Plan was inspected | The implementation step runs the new tool over `plans/` and `plans/done/` and records the count of warnings | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `tools/_validation_gate_report.py` | Modify | Low: one caller (`run_validation_gates.py`) and its tests | 1 | High (100% single author) | not applicable (not rsynced) |
| `tools/run_validation_gates.py` | Modify | Low: help text only | 7 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_run_validation_gates.py` | Modify | Low: one test module | 5 | High (100% single author) | not applicable (rsynced) |
| `tools/check_plan_target_rows.py` | Modify | Low: read by the agent in one workflow step; no tool parses its output | 4 | High (100% single author) | not applicable (not rsynced) |
| `tests/tools/test_check_plan_target_rows.py` | Modify | Low: one test module | 2 | High (100% single author) | not applicable (rsynced) |
| `tools/TOOL_DESCRIPTIONS.md` | Modify | Low: five table rows | 139 | High (100% single author) | not applicable (not rsynced) |

## Design
- Path B: 6 target rows. No public or runtime interface of `scripts/` changes and no schema changes; the CLIs keep their arguments (one option added to the rows tool) and exit codes.
- Architecture: both tools stay under `tools/`; `check_plan_target_rows.py` adds imports of `section_bounds` and `parse_table` from `tools/_workitem_markdown.py` (already imported there for `target_rows`), so no new dependency edge. `lint-imports` covers `scripts/` and is unaffected.
- Dependency graphing: callers of `render_summary` are `tools/run_validation_gates.py:80` (import) and the tests; callers of `main` of the rows tool are the CLI and its test; no symbol is renamed. Consumer scan: not applicable. Historical analysis: churn per file in Affected areas.
- Chosen approach: `_print_header` takes `verbose`, builds the line with a helper `_changed_line(changed, verbose)`; the rows tool gets `_clip(text, full)`, `_cell_count_warnings(text)` (uses `section_bounds` and `parse_table(mismatch="keep", contiguous=False)` like `target_rows`), and `_print_rows(rows, full)` so `main` loses branches.
- Alternatives not chosen: (a) a new `--show-files` flag: a second flag for the same "show everything" meaning; (b) making `parse_table` raise or drop mismatched rows: changes every consumer; (c) sanitizing the pipe in the parser: guesses the author's intent.
- Predictable fallout check (checked in Step 3): module size: `_validation_gate_report.py` 4280 B, `run_validation_gates.py` 18402 B, `check_plan_target_rows.py` 2681 B, all far below 32768 B, so no split row and no baseline row; no covered instruction file changes, so no skill-size row; pinned counts: `test_default_summary_text_is_pinned` (one path) and the header tests at lines 1079-1087 use one path and stay valid; tool inventory: no tool added or removed, five rows change; generated blocks: none.
- Validation baseline (checked in Step 5): `radon cc`: `check_plan_target_rows.py` `main` C (15); `_validation_gate_report.py` `_render_failures_only` C (11); `run_validation_gates.py` `run_gate` C (17), all pre-existing; `vulture --min-confidence 80`: nothing for the two small tools, one pre-existing finding for `run_validation_gates.py` (`SOURCE_TOOLCHAIN` import, line 57); `bandit`: nothing for the two small tools, three low findings for `run_validation_gates.py` (B404, B603), pre-existing; diff-cover reads `scripts/` only: `N/A: no scripts/ change`.

## Implementation steps
1. **Phase 1: Compact gate summary**
   - [ ] In `tools/_validation_gate_report.py`, print the compact changed-file line unless `verbose` and update the docstring (`REQ-001`, `REQ-002`; `tools/_validation_gate_report.py`)
2. **Phase 2: Help text**
   - [ ] In `tools/run_validation_gates.py`, extend the `--verbose` help text (`REQ-005`; `tools/run_validation_gates.py`)
3. **Phase 3: Gate summary tests**
   - [ ] In `tests/tools/test_run_validation_gates.py`, add the tests and confirm they fail against the unchanged renderer (`REQ-006`; `tests/tools/test_run_validation_gates.py`)
4. **Phase 4: Rows tool**
   - [ ] In `tools/check_plan_target_rows.py`, add the parser, the truncation, the `--full` option, and the cell-count warning (`REQ-003`, `REQ-004`; `tools/check_plan_target_rows.py`)
5. **Phase 5: Rows tool tests**
   - [ ] In `tests/tools/test_check_plan_target_rows.py`, add the tests and confirm they fail against the unchanged tool (`REQ-006`; `tests/tools/test_check_plan_target_rows.py`)
6. **Phase 6: Documentation and verification**
   - [ ] Update the five tool rows (`REQ-005`; `tools/TOOL_DESCRIPTIONS.md`), run the validation plan commands, and run the rows tool over `plans/` and `plans/done/` to record the warning count (UNK-02); no deploy step: no `scripts/` or `config/` file changes

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome |
|---|---|---|---|
| `tests/tools/test_run_validation_gates.py` | Unit | `uv run pytest tests/tools/test_run_validation_gates.py -v` | Existing tests pass without assertion edits; new tests pass and fail when the compact line is removed |
| `tests/tools/test_check_plan_target_rows.py` | Unit | `uv run pytest tests/tools/test_check_plan_target_rows.py -v` | Same, for truncation, `--full`, and the warning |
| `tools/check_plan_target_rows.py`, `tools/_validation_gate_report.py`, `tools/run_validation_gates.py` | Static | `uv run ruff format` and `uv run ruff check` on the five Python files, `uv run mypy` on the three tools, `uv run bandit`, `uv run radon cc -s`, `uv run vulture --min-confidence 80` | No new findings against the baseline in Design; new functions B or lower |
| `tools/check_plan_target_rows.py` | Smoke on live data | `uv run python tools/check_plan_target_rows.py plans/done/20261216-211257_flowrev018_replace-connection-escape-hatch.md` and over every Plan under `plans/` and `plans/done/` | One warning for flowrev018 row 13; row and companion lines equal to the previous output otherwise; exit 0 |
| `tools/TOOL_DESCRIPTIONS.md` | Consistency | `uv run python tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py` (after `git add -N` of any new file) | Exit 0 |

## Risks
- **Risk**: A reader who relies on the full changed-file line misses a path → **Mitigation**: the line states the number of hidden paths and the flag; the full list is one flag away and the git status is authoritative.
- **Risk**: The truncated cell hides the part of a Related Tests cell that matters → **Mitigation**: the companion computation uses the full text, and `--full` prints it; the cut is at 100 characters, above the median cell.
- **Risk**: The new warning is read as a failure → **Mitigation**: the exit code stays 0 and the text names the cause and the fix (`\|`).
- **Risk**: `main` of the rows tool grows in complexity → **Mitigation**: the helpers take the new branches; the validation plan checks `radon`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Compact summary in `tools/_validation_gate_report.py` | Completed | — | 20261218-151321 |  |
| 2 | Help text in `tools/run_validation_gates.py` | Completed | — | 20261218-151321 |  |
| 3 | Tests in `tests/tools/test_run_validation_gates.py` | Completed | — | 20261218-151321 |  |
| 4 | Rows tool in `tools/check_plan_target_rows.py` | Completed | — | 20261218-151321 |  |
| 5 | Tests in `tests/tools/test_check_plan_target_rows.py` | Completed | — | 20261218-151321 |  |
| 6 | Tool rows and verification | Completed | — | 20261218-151321 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261218-143837_01_tools__validation_gate_report.py.md | 1 | Procedure | Completed | — | — |
| implementations/20261218-143837_02_tools_run_validation_gates.py.md | 2 | Procedure | Completed | — | — |
| implementations/20261218-143837_04_tools_check_plan_target_rows.py.md | 4 | Procedure | Completed | — | — |
| implementations/20261218-143837_06_tools_TOOL_DESCRIPTIONS.md.md | 6 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261217-195123_wfimp012_tool-output-verbosity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261218-131358
- **Evidence revision**: 5363e7fda7dcbdabdbf3743b70284d43c0e66c6f
- **Related target files**: `tools/_validation_gate_report.py`, `tools/run_validation_gates.py`, `tests/tools/test_run_validation_gates.py`, `tools/check_plan_target_rows.py`, `tests/tools/test_check_plan_target_rows.py`, `tools/TOOL_DESCRIPTIONS.md`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Issue: Required Changes (compact default), Acceptance Criteria (a few lines); `tools/_validation_gate_report.py:25-32` | `tools/_validation_gate_report.py` | 1 | AC-1, AC-2 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-002 | Issue: Acceptance Criteria (verbose prints the previous output), Constraints (exit codes unchanged); `tools/run_validation_gates.py:401` | `tools/_validation_gate_report.py` | 1 | AC-1, AC-2 | `tests/tools/test_run_validation_gates.py` | Confirmed by repository evidence |
| REQ-006 | Issue: Testing Expectations (unit tests for the compact and verbose outputs) | `tools/_validation_gate_report.py` | 1 | AC-1, AC-2 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-005 | Issue: Documentation Impact (the tool rows); `tools/TOOL_DESCRIPTIONS.md:178,248,409,413` | `tools/run_validation_gates.py` | 2 | AC-5 | N/A | Confirmed by repository evidence |
| REQ-006 | Issue: Testing Expectations (unit tests for the compact and verbose outputs) | `tests/tools/test_run_validation_gates.py` | 3 | AC-1, AC-2, AC-6 | `tests/tools/test_run_validation_gates.py` | Explicit in issue |
| REQ-003 | Issue: Required Changes (truncate cells, full on request); `tools/check_plan_target_rows.py:43-60` | `tools/check_plan_target_rows.py` | 4 | AC-3, AC-4, AC-6 | `tests/tools/test_check_plan_target_rows.py` | Confirmed by repository evidence |
| REQ-004 | Issue: Required Changes (reproduce and explain the fragment), Implementation Intent (fix the parse or report it); row 13 of the flowrev018 Plan has 8 cells | `tools/check_plan_target_rows.py` | 4 | AC-3, AC-4, AC-6 | `tests/tools/test_check_plan_target_rows.py` | Derived from confirmed evidence |
| REQ-006 | Issue: Testing Expectations (unit tests for the compact and verbose outputs) | `tools/check_plan_target_rows.py` | 4 | AC-3, AC-4, AC-6 | `tests/tools/test_check_plan_target_rows.py` | Explicit in issue |
| REQ-006 | Issue: Testing Expectations (unit tests for the compact and verbose outputs) | `tests/tools/test_check_plan_target_rows.py` | 5 | AC-3, AC-4, AC-6 | `tests/tools/test_check_plan_target_rows.py` | Explicit in issue |
| REQ-005 | Issue: Documentation Impact (the tool rows); `tools/TOOL_DESCRIPTIONS.md:178,248,409,413` | `tools/TOOL_DESCRIPTIONS.md` | 6 | AC-5 | N/A | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261218-143837 -->
