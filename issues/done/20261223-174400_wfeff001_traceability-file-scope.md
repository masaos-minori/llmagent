# Limit check_workitem_traceability.py --file to the named document

## Priority
Medium

## Summary
`tools/check_workitem_traceability.py --file X` parses every work-item document before it filters the findings to X. Restrict the scan so a single-file check does not read the whole archive.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). `uv run python tools/check_workitem_traceability.py --file implementations/done/<one file>.md` took about 9.5 s. A cProfile run showed `discover_documents()` at about 7.7 s of about 16 s, with `find_stale_targets`, `find_target_file_mismatches` and `find_missing_source_files` adding the rest (`Operationally observed`). `main()` calls `discover_documents()` first and applies `args.file` only to the findings afterwards (`Explicit in code`, `tools/check_workitem_traceability.py`, `main`). Archive size: `ls implementations/done | wc -l` = 14649, `ls plans/done | wc -l` = 3799 on 2026-12-23.

## Problem
The procedure-authoring step runs this check once per procedure document, so the cost is paid for every document, and the cost grows with the archive.

## Reason for Change
Most of the time of each procedure validation is spent reading unrelated archived documents. Reducing it shortens every plan-to-implementation-procedure run.

## Implementation Intent
With `--file`, load the named document(s) and only the documents the checks need to resolve them (their plan and sibling procedures), and keep the whole-archive scan as the default for the no-argument and gate runs. Keep the findings identical to the current ones for the named file.

## Target Files or Areas
- `tools/check_workitem_traceability.py`
- `tests/tools/` (the existing tests of this tool)
- `tools/TOOL_DESCRIPTIONS.md` (the row of this tool)

## Required Changes
- Add a scoped discovery path used when `--file` is given.
- Make the findings for the named file equal to the findings the full scan reports for it.
- Keep the no-argument behavior unchanged.

## Constraints
The exit code and the finding codes for the named file must not change. `target-file-mismatch` and `missing-source-file` stay the gating categories.

## Acceptance Criteria
- `--file <procedure>` reports the same findings as before for at least five procedures, including one that has a finding (comparison command recorded in the PR).
- The same command on a procedure from `implementations/done` takes under 3 s on the same host (`time` output recorded).
- The no-argument run reports the same findings as before the change.

## Testing Expectations
- A test that compares scoped and full-scan findings for a fixture that has a missing-source-file finding and a clean one.
- Existing tests of the tool pass.
- `uv run python tools/run_validation_gates.py` passes.

## Documentation Impact
Update the tool's `tools/TOOL_DESCRIPTIONS.md` row only if the option semantics text changes.

## Out of Scope
- Changing the finding categories or the gating rule.
- Changing `check_workitem_structure.py`.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none (the scope needed to resolve a plan or sibling procedure for stale-target checks is part of the implementation design).

## AI Implementation Instruction
Change only the discovery scope. Do not rewrite the finding logic. Compare scoped and full-scan output before claiming equality.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `--file` on an archived procedure took 7.3 s; `main` calls `discover_documents()` before filtering.
- Corrected: no check needs the named document's Plan or sibling procedures. A procedure needs only itself. An active Issue also needs `plans/` and `plans/done/` (`no-plan-yet`); an active Plan also needs `implementations/` and `implementations/done/` (`no-procedure-yet`).
- Decided: `tools/TOOL_DESCRIPTIONS.md` is not changed, because the option semantics stay the same.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174400
- **Related target files**: tools/check_workitem_traceability.py, tests/tools/, tools/TOOL_DESCRIPTIONS.md
