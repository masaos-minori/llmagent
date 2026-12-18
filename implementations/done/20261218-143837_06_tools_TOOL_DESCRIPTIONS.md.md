## Goal
- `REQ-005`: update the index and detail rows of `run_validation_gates.py`, `check_plan_target_rows.py`, and the `_validation_gate_report.py` row to describe the new output.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the five rows named in Method (index rows of `_validation_gate_report.py`, `check_plan_target_rows.py`, `run_validation_gates.py`; detail rows of `check_plan_target_rows.py` and `run_validation_gates.py`), each located by its first cell.
- Not in scope: other rows (the Plans for wfimp011 and wfimp014 edit them).

## Assumptions
- Find each row by content (`rg -n "^\| `check_plan_target_rows.py`" tools/TOOL_DESCRIPTIONS.md` returns the index row and the detail row), not by line number.
- The `run_validation_gates.py` detail row keeps its statements about exit codes and gate selection verbatim (`REQ-002`).

- Step 3a (2026-12-18, plan-to-implementation-procedure): `check_evidence_freshness.py check` listed three changed files (`skills/plan-to-implementation-procedure/workflow.md` by the wfimp009 change, `tests/agent/workflow/test_workflow_engine.py`, and `tools/TOOL_DESCRIPTIONS.md`); none carries a claim of this Plan except the Plan's own text about row 13 of the flowrev018 Plan, which was reproduced. The shifted test line numbers (1203 to 1204, 1340 to 1341) were corrected in the Plan.
- Overlap judgment (`check_plan_target_overlaps.py`): the Plan for wfimp014 also targets `tools/TOOL_DESCRIPTIONS.md` and edits other rows. Compatible; document 06 edits the five rows by content, not by line number.
- UNK-02 resolved (2026-12-18): a scan of `plans/` and `plans/done/` with `parse_table(mismatch="keep")` finds 63 Plans with at least one target-table row whose cell count differs from the header, all in `plans/done/` (older Plans written with 5 or 6 columns, and Plans with an unescaped pipe: flowrev018 row 13 has 8 cells); none in `plans/`. The new warning therefore fires on archived Plans only, and the message says it can be a legacy column set.
- The shifted evidence also holds for the gate renderer: `_print_header` is called only from `render_summary`; the failures-only branch uses `_print_count_header` and prints no list.
- The only text that relies on the full list in the default output is the last sentence of the `run_validation_gates.py` detail row ("use the default output to compare the list with the staged set"); document 06 changes it to name `--verbose`.

## Design decisions
- Append a clause to each row; change only the final sentence of the `run_validation_gates.py` detail row (it told the reader to use the default output to compare the changed-file list).

## Alternatives considered
N/A: the Plan's Design records the alternatives (a `--brief` option, cutting only the Related Tests cell, a `parse_table` change) and why they were not chosen.

## Implementation
### Target file
`tools/TOOL_DESCRIPTIONS.md`

### Procedure
1. Append the clauses of Method to the five rows.
2. Run `uv run python tools/check_tool_descriptions_sync.py`.
3. Run the scan of UNK-02 and the search of UNK-01 (Validation plan) and record the counts in the Notes.

### Method
- `_validation_gate_report.py` index row: after `the header names the base ref the run used`, add `, and the changed-file line names the first five paths and the count of the rest unless verbose`.
- `check_plan_target_rows.py` index row: append `; a Related Tests or path cell over 100 characters is cut to 97 plus ... unless --full, and a row whose cell count differs from the header is reported as a warning (exit stays 0)`.
- `check_plan_target_rows.py` detail row: append `Cells over 100 characters print cut to 97 characters plus ... and in full with --full; a target-table row with a different cell count than the header prints one warning line (a cause is an unescaped | inside a cell) after the row lines; companions and counts use the full text.` and the usage form `[--full]`.
- `run_validation_gates.py` index row: after `--verbose prints every row`, add ` and every changed path (the default header names the first five and counts the rest)`.
- `run_validation_gates.py` detail row: the same clause at the same place, and replace the sentence `Because it omits the changed-file list, use the default output to compare the list with the staged set.` with `Because it omits the changed-file list, use --verbose (the default names only the first five) to compare the list with the staged set.`

### Details
- Keep each row on one line (the sync checker reads it by line).
- If the exact words of a row changed since this document was written, re-read the row and keep the intent.

## Compatibility considerations
N/A: exit codes and gate selection are unchanged; only the text of two outputs changes, and each has an option that prints the previous text.

## Security considerations
N/A: both tools read repository text and print it; nothing is executed or written.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_tool_descriptions_sync.py` exits 0; `git diff tools/TOOL_DESCRIPTIONS.md` shows exactly five changed lines.
- UNK-02 scan: a Python snippet that calls `cell_count_mismatches` over `plans/*.md` and `plans/done/*.md` prints the number of Plans with a warning (63 on 2026-12-18, all in `plans/done/`); record the number.
- UNK-01 search: `rg -n '"\\n".join\(|for .* in .*changed|print\(.*join' tools` for other long-list prints; report each candidate as a separate Issue proposal, do not change it.
- `uv run python tools/run_validation_gates.py` (after `git add -N` of new files) shows no failing gate.

## Completion criteria
- The five rows describe the new behavior; the sync check passes; the UNK-02 count and the UNK-01 candidates are recorded in the Notes.

## Out of Scope
- Every file other than the target; the other Plans that edit the same files (see Assumptions).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Edit the five rows | Completed | 20261218-151311 | 20261218-151311 | Files: tools_TOOL_DESCRIPTIONS.md.md; stale check clean, evidence freshness unchanged (2026-12-18) |
| 2 | Run the sync check | Completed | 20261218-151311 | 20261218-151311 | Done with the change; checks recorded in the last row |
| 3 | Run the UNK-02 scan and the UNK-01 search and record the results; run the Plan's validation sequence | Completed | 20261218-151311 | 20261218-151311 | Validation: run_validation_gates.py no failing gate; check_skill_size, check_skills_references, check_skills_heading_cycles, check_tool_descriptions_sync ok; Step 4: full suite 20083 passed 1 skipped 1 failed (tests/mcp_servers/git/test_mcp_git.py::test_check_repo_path_equivalence, passes alone and with its module, unrelated parallel-run flake); Step 5: N/A no docs/00_index.md mapping other than the changed file itself; UNK-02: 63 archived Plans, 0 active, have a mismatched row; UNK-01: no other long-list print found |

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
- **Related target files**: `tools/TOOL_DESCRIPTIONS.md`
