# Run the per-procedure checks in one process

## Priority
Low

## Summary
Let `finalize_procedures.py`, `check_procedure_pass.py`, `mark_procedure_new_symbols.py`, and `generate_repeated_procedures.py` call the structure and staleness checks as functions in their own process instead of starting a new interpreter for every procedure.

## Background
Filed from the tool re-investigation requested in `memo-issue-order.md` (2026-11-30). Verified against current master:
- Confirmed (`Explicit in code`): `finalize_procedures.py` starts `check_workitem_structure.py` and `detect_stale_references.py` as subprocesses for every procedure of a Plan; `check_procedure_pass.py` starts the marker tool, the staleness check, and the structure check per procedure; `mark_procedure_new_symbols.py` starts the staleness check and parses its text output; `generate_repeated_procedures.py` starts the structure check.
- Confirmed (`Explicit in data`, measured 2026-11-30 over the open procedures): the structure check takes about 83 ms per procedure as its own process and about 2 ms in one process; the staleness check takes about 600 ms as its own process and about 219 ms in one process. Per procedure that is about 683 ms against 221 ms, so process start-up is roughly two thirds of the time.
- Confirmed (`Explicit in code`): in-process entry points exist: `collect_single_file_findings` in `check_workitem_structure.py`, and `StaleResult.from_procedure` in `detect_stale_references.py`, whose result carries a structured `mismatches` list.
- `Needs confirmation`: whether `mark_procedure_new_symbols.py` can take what it parses from the text output out of `mismatches` directly, and whether the staleness check's remaining 219 ms can be reduced by reading each source file once per run (not measured).
- `detect_stale_references.py` is baseline-gated at its size limit and `check_workitem_structure.py` has about 100 B of headroom, so neither can grow.

## Problem
A pass over a Plan with many procedures spends most of its time starting interpreters, and the staleness text is parsed back from output that the same code base already holds in structured form.

## Reason for Change
The checks run in every plan-to-procedure pass and at each finalization, so the wait repeats. No defect is observed, so this is a performance improvement and is Low priority.

## Implementation Intent
Add a small helper module that runs the two checks in process and returns their findings, and use it in the four tools. Keep every command-line interface, exit code, and printed line of the four tools unchanged. Keep the checkers' own CLIs and rules unchanged, and do not grow the two size-limited modules.

## Target Files or Areas
- A new helper module under `tools/` (name: Unknown) and its tests
- tools/finalize_procedures.py, tools/check_procedure_pass.py, tools/mark_procedure_new_symbols.py, tools/generate_repeated_procedures.py
- tests/tools/test_finalize_procedures.py, test_mark_procedure_new_symbols.py, test_generate_repeated_procedures.py
- tools/TOOL_DESCRIPTIONS.md

## Required Changes
- Add the helper that returns the structure findings and the staleness result of one procedure in process.
- Switch the four tools to it, keeping their output and exit codes.
- Compare each tool's output before and after over the open procedures and a Plan with several procedures.
- Record the measured time before and after.

## Constraints
- Output text and exit codes of the four tools stay identical.
- The two checkers are not changed beyond exposing what already exists.
- `detect_stale_references.py` and `check_workitem_structure.py` do not grow.

## Acceptance Criteria
- [x] The four tools no longer start the two checks as subprocesses.
- [x] Each tool's output and exit code over the open procedures are identical before and after.
- [x] The measured time per procedure is recorded and lower.
- [x] Existing tests pass; mocks of the old subprocess calls are replaced with tests of the helper.

## Testing Expectations
- Tests of the helper for a passing, a stale, and a structurally incomplete procedure.
- A before and after comparison of the four tools' output over the open procedures.
- Run mypy over `tools`, ruff, the module-size gate, and the gate runner.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows of the four tools and the new helper.

## Out of Scope
- Caching source reads across procedures (investigate and record only).
- The validation gate runner, which must keep running checkers as separate commands.
- Changing the checkers' rules.

## Dependencies
- Independent; if issues/done/20261130-135035_wftidy001_tool-tidy-up.md splits `check_workitem_structure.py`, take the entry point from its new location.
- No open issue or Plan targets these tools (checked on 2026-11-30).

## Unresolved Questions
- Resolved: `mark_procedure_new_symbols.py` keeps reading the checker's printed lines (parsed from the captured stdout of the in-process run), so the output is byte-identical; moving it onto `mismatches` is left out.
- Not measured, left open: whether reading each source file once per run lowers the staleness check's time (out of scope here).

## Result (2026-11-30)
- `tools/_inprocess_checks.py` (`run_checker`) runs the checker's own `main(argv)` in process and returns (exit code, stdout, stderr); the four tools use it. Another tool or another root still runs as a subprocess. The marker tool that `check_procedure_pass.py --mark-new` starts is still a subprocess.
- Parity: in-process and subprocess agree on exit code, stdout, and stderr for both checkers over 87 procedures (open and the last 40 archived); `check_procedure_pass.py` prints identical output for the 44-document and the 3-document pass; `reported_missing_symbols` agrees over every open procedure.
- Time: the two checks over 87 procedures took 45.5 s as subprocesses and 29.3 s in process; `check_procedure_pass.py` over the 44-document pass took 16.6 s and 8.5 s.
- Mocks of the old subprocess calls did not exist (tests stub `run_check`, `reported_missing_symbols`, `_structure_check`); `tests/tools/test_inprocess_checks.py` tests the helper.
- `tests/tools` 2863 passed; ruff, mypy, bandit, the size gate, description sync, and the gate runner pass.

## AI Implementation Instruction
Keep the printed output and exit codes of the four tools identical, compare before and after, and do not grow the size-limited modules. Report every acceptance criterion not proven.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261130-135033
- **Related target files**: `tools/finalize_procedures.py`, `tools/check_procedure_pass.py`, `tools/mark_procedure_new_symbols.py`, `tools/generate_repeated_procedures.py`, `tools/check_workitem_structure.py`, `tools/detect_stale_references.py`
