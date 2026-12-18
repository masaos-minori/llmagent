## Goal
- `REQ-001`, `REQ-002`: print the changed-file line of the default summary as the first five paths and `... and N more (pass --verbose for the full list)`, and every path under `verbose`, without changing `--failures-only`, exit codes, or gate selection.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_print_header` (lines 25-32), one new helper `_changed_line` (new), one constant, the call in `render_summary` (line 103), the module docstring, and the companion test file below.
- Not in scope: `_print_count_header`, `_render_failures_only`, `_print_rows`, any gate.

## Assumptions
- A change set of five paths or fewer prints exactly the previous line (`REQ-001`), so `test_default_summary_text_is_pinned` (one path) stays valid.
- `verbose` reaches `render_summary` already (line 91 of the file before the change); only `_print_header` lacks it.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` listed three changed files (`skills/plan-to-implementation-procedure/workflow.md` by the wfimp009 change, `tests/agent/workflow/test_workflow_engine.py`, and `tools/TOOL_DESCRIPTIONS.md`); none carries a claim of this Plan except the Plan's own text about row 13 of the flowrev018 Plan, which was reproduced. The shifted test line numbers (1203 to 1204, 1340 to 1341) were corrected in the Plan.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plan for wfimp014 also targets `tools/TOOL_DESCRIPTIONS.md` and edits other rows. Compatible; document 06 edits the five rows by content, not by line number.
- UNK-02 resolved (2026-12-18): a scan of `plans/` and `plans/done/` with `parse_table(mismatch="keep")` finds 63 Plans with at least one target-table row whose cell count differs from the header, all in `plans/done/` (older Plans written with 5 or 6 columns, and Plans with an unescaped pipe: flowrev018 row 13 has 8 cells); none in `plans/`. The new warning therefore fires on archived Plans only, and the message says it can be a legacy column set.
- The shifted evidence also holds for the gate renderer: `_print_header` is called only from `render_summary`; the failures-only branch uses `_print_count_header` and prints no list.
- The only text that relies on the full list in the default output is the last sentence of the `run_validation_gates.py` detail row ("use the default output to compare the list with the staged set"); document 06 changes it to name `--verbose`.

## Design decisions
- The helper is pure (`list[str]`, `bool` to `str`), so the test needs no capture of stdout for the boundary cases.
- The separator before the count is a space, not a comma: the sentence reads `a, b, c, d, e ... and 2 more (...)`.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--brief` option, cutting only the Related Tests cell, a `parse_table` change) and why they were not chosen.

## Implementation
### Target file
`tools/_validation_gate_report.py`

### Procedure
1. Complete the companion tests first and run them: the compact-line tests fail against the current renderer.
2. Add `_MAX_LISTED_PATHS` (new) and `_changed_line` (new) after `HIDE_REASON`, extend `_print_header` with `verbose: bool = False`, and pass `verbose` from `render_summary`.
3. Update the module docstring and the `_print_header` docstring.
4. Re-run the tests: all pass.
5. Run `uv run ruff format`, `uv run ruff check --fix`, `uv run mypy tools/_validation_gate_report.py`, `uv run bandit`, `uv run radon cc -s`, `uv run vulture --min-confidence 80` on the file.

### Method
```python
# Paths the default header names before it counts the rest.
_MAX_LISTED_PATHS = 5


def _changed_line(changed: list[str], verbose: bool) -> str:
    """The changed-file list: every path under ``verbose``, else the first five and a count."""
    if verbose or len(changed) <= _MAX_LISTED_PATHS:
        return ", ".join(changed)
    shown = ", ".join(changed[:_MAX_LISTED_PATHS])
    rest = len(changed) - _MAX_LISTED_PATHS
    return f"{shown} ... and {rest} more (pass --verbose for the full list)"
```
- `_print_header(changed, mode, base, verbose=False)`: replace `print(", ".join(changed))` with `print(_changed_line(changed, verbose))`.
- `render_summary`: `_print_header(changed, mode, base, verbose)`.
- Docstring: add that the default header names the first five changed paths and the count of the rest, and `verbose=True` names every path.

### Details
- `_print_count_header` and `_render_failures_only` are not touched, so `--failures-only` prints no list (`REQ-002`).
- The tests that pin `changed files: N` lines (the `changed files: N` assertions) use at most two paths and stay valid.

### Companion test files
- `tests/tools/test_run_validation_gates.py`
  - Procedure: After `test_default_summary_text_is_pinned`, add tests that call `report.render_summary(_mixed_results(), paths, "fast", "master"[, True][, False, True])`: exactly five paths print the full `", ".join` line; seven paths print the first five, then `... and 2 more (pass --verbose for the full list)`, and neither of the last two paths; the same seven paths with `verbose=True` print all seven and no `... and`; `failures_only=True` with seven paths prints `changed files: 7` and no path.
  - Validation: `uv run pytest tests/tools/test_run_validation_gates.py -v`: the seven-path default test fails before the code change and everything passes after it; the existing pinned test is unchanged.

## Compatibility considerations
N/A: exit codes and gate selection are unchanged; only the text of two outputs changes, and each has an option that prints the previous text.

## Security considerations
N/A: both tools read repository text and print it; nothing is executed or written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/tools/test_run_validation_gates.py -v`: all pass.
- Static checks as in Procedure step 5: no finding; `_changed_line` (new) is A or B and `_print_header` stays A.
- Mutation check: restore `print(", ".join(changed))` temporarily and confirm the compact-line tests fail.

## Completion criteria
- Five or fewer paths print the previous line; six or more print five paths and `... and N more (pass --verbose for the full list)`; `verbose=True` prints every path; `--failures-only` is unchanged.
- The companion tests fail on the previous renderer and pass on the new one.

## Out of Scope
- Every file other than the target and its companion test; the other Plans that edit the same files (see Assumptions).
- `_print_count_header`, `_render_failures_only`, gate selection, exit codes.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Write the companion tests and confirm the compact-line tests fail | Completed | 20261218-151311 | 20261218-151311 | Files: tools__validation_gate_report.py.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Add the constant, `_changed_line` (new), the `verbose` parameter, and the `render_summary` call; update the docstrings | Completed | 20261218-151311 | 20261218-151311 | Done with the change; checks recorded in the last row |
| 3 | Run the static checks and the mutation check | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; _changed_line A (3), _print_header A (2) |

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-006`
- **Source issue**: issues/20261217-195123_wfimp012_tool-output-verbosity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131358_wfimp012_tool-output-verbosity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143837
- **Related target files**: `tools/_validation_gate_report.py`, `tests/tools/test_run_validation_gates.py`
