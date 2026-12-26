# Accept a new target file in a directory that the same Plan creates

## Priority
High

## Summary
`tools/detect_stale_references.py` reports `new_target_dir_missing` for every procedure whose target or companion is marked `(new)` inside a directory that does not exist yet, even when the source Plan itself creates that directory. A Plan that adds a new package therefore cannot pass the acceptance check of `plan-to-implementation-procedure`, and its procedures fail the same check again at the start of `code-implementation`. Accept the missing directory when the Plan creates it, and keep rejecting it otherwise.

## Background
- `_new_target_acceptable` in `tools/detect_stale_references.py` requires `source_path.parent.is_dir()` for a target declared `(new)`; the companion check calls the same function (`Explicit in code`, its two call sites in `StaleResult.from_procedure` and the companion check). The check was added by `93c90158b` on 2026-10-12 (`git log -S"Directory for new target file does not exist"`).
- Two tests pin the current rejection: `test_declared_new_target_with_missing_directory_is_reported` and `test_new_companion_in_missing_directory_reports_dir_missing` in `tests/tools/test_detect_stale_references.py` (`Explicit in code`).
- The tool already reads the procedure's Traceability `Source plan` line (`_source_plan_basename`) to resolve names that sibling procedures of the same Plan declare `(new)` (`Explicit in code`).
- `tools/finalize_procedures.py` runs the detector on every procedure of a Plan, and `tools/finish_plan_procedures.py` stops at that stage before it archives the Plan (`Explicit in code`, the `tools/TOOL_DESCRIPTIONS.md` rows of both tools).
- Observed 2026-12-26 (`Operationally observed`): for `plans/20261226-141259_binmod001_build-extension-modules.md`, which creates the new package `scripts/entrypoints/` and the test directory `tests/entrypoints/`, the five procedures targeting those directories each failed with `new_target_dir_missing`, and `uv run python tools/finish_plan_procedures.py plans/20261226-141259_binmod001_build-extension-modules.md --prefix implementations/20261226-150619 --proposal --dry-run` stopped at `stage 1 finalize_procedures: exit 1`. The two other procedures of that Plan passed.
- `tools/detect_stale_references.py` is 43,021 bytes against its 43,072-byte row in `tools/check_module_size_tools_baseline.txt` (`wc -c`), so any growth needs that row re-recorded or code moved out.

## Problem
A procedure cannot mark a file as new in a directory that the same Plan creates without being reported stale, and nothing in a procedure document can satisfy the check other than creating the directory before the implementation phase, which the document-only phase must not do.

## Reason for Change
The binmod001 Plan (new `entrypoints` package) is blocked at Step 4 of `plan-to-implementation-procedure` by this check, and binmod002 to binmod004 wait on binmod001. Every later Plan that adds a package or a test directory hits the same stop.

## Implementation Intent
- Treat a missing parent directory as acceptable only when the Plan named by the procedure's `Source plan` lists the target path (or the companion path) as a row of its `Implementation Target Files` table whose `Change Responsibility` marks it as created; the Plan row is the evidence that the directory is intended, so a typo in a procedure path is still rejected.
- Keep `new_target_exists`, `source_missing`, and the current verdict for a procedure without a readable `Source plan` unchanged.
- Reuse the Plan-reading helpers the repository already has for target rows instead of adding a new table parser.
- Keep the module within its size ceiling: re-record the ceiling row or move the new logic into a helper module, whichever the size gate requires.

## Target Files or Areas
- `tools/detect_stale_references.py`
- `tests/tools/test_detect_stale_references.py`
- `tools/check_module_size_tools_baseline.txt`
- `templates/implementation-procedure.md`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Change the new-target check so a missing directory passes when the procedure's source Plan has a created-file row for that exact path, for both the primary target and a companion.
- Report `new_target_dir_missing` as today when the Plan cannot be read, the path is not a row of it, or the row is not a created file.
- Add tests for: an accepted primary target, an accepted companion, a path not in the Plan, a Plan row that is `Modify`, and a procedure with no `Source plan`.
- Update the sentence of `templates/implementation-procedure.md` (section "Names a procedure creates or cites") that says the detector requires the containing directory of a created file, and the `tools/TOOL_DESCRIPTIONS.md` row of the detector, to state the exception.
- Re-record the size row of `tools/check_module_size_tools_baseline.txt` if the module grows past it.

## Constraints
- Exit codes, finding kinds, and output format of the detector stay as they are.
- The tool must not create directories or touch files; it stays read-only.
- The rejection of a typo'd path (no Plan row) must remain.

## Acceptance Criteria
- For `plans/20261226-141259_binmod001_build-extension-modules.md` and its seven procedures (file-name prefix `implementations/20261226-150619`), `uv run python tools/finalize_procedures.py plans/20261226-141259_binmod001_build-extension-modules.md` reports no `new_target_dir_missing`. If that Plan has already moved, a test fixture with the same shape shows the same verdict.
- The two existing tests that pin the rejection still pass (they declare a path that is not a Plan row).
- The new tests listed under Required Changes pass.
- `uv run python tools/run_validation_gates.py` reports no `Fail`, including the module size gate.

## Testing Expectations
- Unit tests in `tests/tools/test_detect_stale_references.py` with a temporary Plan and procedure, for each branch listed under Required Changes.
- Regression: the whole `tests/tools/test_detect_stale_references.py` module.
- Manual: the binmod001 Plan's procedures checked with `tools/finalize_procedures.py` as in Acceptance Criteria.

## Documentation Impact
Update the rule text in `templates/implementation-procedure.md` (section "Names a procedure creates or cites") and the detector's row in `tools/TOOL_DESCRIPTIONS.md` to state when a missing directory is accepted. No `docs/*.md` change.

## Out of Scope
- Creating directories from any workflow tool, or changing what `plan-to-implementation-procedure` may write.
- The other checks of the detector (symbols, imports, line citations, `# Before:` blocks).
- The binmod001 Plan and its procedures; they are resumed after this issue.

## Dependencies
- Blocks `plans/20261226-141259_binmod001_build-extension-modules.md`: its Step 4 of `plan-to-implementation-procedure` resumes after this issue is fixed (order: this issue first).
- No open issue or plan targets `tools/detect_stale_references.py` (`uv run python tools/view_workitem.py list --dir all --since 20261126 --target tools/detect_stale_references.py` lists only archived items).

## Unresolved Questions
- `Needs confirmation`: which form of the "created file" mark the check should read from the Plan row: a `Change Responsibility` that starts with `Create` (the column `tools/fill_affected_areas.py` reads), or the create or new hint that `tools/audit_plan_target_paths.py` accepts. Choose the one the existing Plan readers already share.
- `Needs confirmation`: whether a procedure whose Plan is already in `plans/done/` should still be resolved (the detector runs again at `code-implementation` time, after the Plan has moved).

## AI Implementation Instruction
- Change only the files listed in Target Files or Areas.
- Do not weaken the check for a path that is not a created-file row of the source Plan.
- Do not create directories or write to the repository from the detector.
- If the Plan row parser needed is not available as a shared helper, stop and report before writing a second parser.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261226-151338
- **Related target files**: `tools/detect_stale_references.py`, `tests/tools/test_detect_stale_references.py`, `tools/check_module_size_tools_baseline.txt`, `templates/implementation-procedure.md`, `tools/TOOL_DESCRIPTIONS.md`
