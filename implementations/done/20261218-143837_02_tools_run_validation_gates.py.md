## Goal
- `REQ-005`: extend the `--verbose` help text to say it also prints every changed path in the header.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `help=` string of the `--verbose` argument (lines 473-478).
- Not in scope: any other argument, the gate table, `run_gate` (C, 17, pre-existing).

## Assumptions
- No test pins the help text (checked with `rg -n "Print every gate row" tests tools`); the document verifies that again before editing.

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` listed three changed files (`skills/plan-to-implementation-procedure/workflow.md` by the wfimp009 change, `tests/agent/workflow/test_workflow_engine.py`, and `tools/TOOL_DESCRIPTIONS.md`); none carries a claim of this Plan except the Plan's own text about row 13 of the flowrev018 Plan, which was reproduced. The shifted test line numbers (1203 to 1204, 1340 to 1341) were corrected in the Plan.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plan for wfimp014 also targets `tools/TOOL_DESCRIPTIONS.md` and edits other rows. Compatible; document 06 edits the five rows by content, not by line number.
- UNK-02 resolved (2026-12-18): a scan of `plans/` and `plans/done/` with `parse_table(mismatch="keep")` finds 63 Plans with at least one target-table row whose cell count differs from the header, all in `plans/done/` (older Plans written with 5 or 6 columns, and Plans with an unescaped pipe: flowrev018 row 13 has 8 cells); none in `plans/`. The new warning therefore fires on archived Plans only, and the message says it can be a legacy column set.
- The shifted evidence also holds for the gate renderer: `_print_header` is called only from `render_summary`; the failures-only branch uses `_print_count_header` and prints no list.
- The only text that relies on the full list in the default output is the last sentence of the `run_validation_gates.py` detail row ("use the default output to compare the list with the staged set"); document 06 changes it to name `--verbose`.

## Design decisions
- Keep the existing sentence and append one clause, so the help still starts with the previous words.

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--brief` option, cutting only the Related Tests cell, a `parse_table` change) and why they were not chosen.

## Implementation
### Target file
`tools/run_validation_gates.py`

### Procedure
1. `rg -n "Print every gate row" tests tools docs --glob '!plans/**' --glob '!implementations/**'`: only the argument itself (and `tools/TOOL_DESCRIPTIONS.md` prose, document 06) may match.
2. Replace the help string as Method says.
3. Run `uv run python tools/run_validation_gates.py --help` and confirm the text prints.

### Method
New `help` value (exact, formatted as `ruff format` leaves it):
```python
help="Print every gate row, including gates whose command needs a runtime "
"argument (the default summary hides them and prints one count line), and "
"every changed path in the header (the default names the first five and "
"counts the rest).",
```

### Details
- Help text only; no behavior, so no companion test (the row's `Related Tests` is `N/A`).
- `--help` output must still render: `%` characters would need escaping, and the text has none.

## Compatibility considerations
N/A: exit codes and gate selection are unchanged; only the text of two outputs changes, and each has an option that prints the previous text.

## Security considerations
N/A: both tools read repository text and print it; nothing is executed or written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py --help` exits 0 and shows the new text.
- `uv run ruff format --check tools/run_validation_gates.py`, `uv run ruff check`, `uv run mypy tools/run_validation_gates.py`: no new finding (the pre-existing vulture `SOURCE_TOOLCHAIN` and three bandit low findings are not touched).

## Completion criteria
- The help string carries the new clause; nothing else in the file changed.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Check that no test pins the help text and replace the string | Completed | 20261218-151311 | 20261218-151311 | Files: tools_run_validation_gates.py.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run `--help` and the static checks | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself |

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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261217-195123_wfimp012_tool-output-verbosity.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261218-131358_wfimp012_tool-output-verbosity.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261218-143837
- **Related target files**: `tools/run_validation_gates.py`
