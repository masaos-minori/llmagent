# Refuse to archive a Plan whose generated procedures are not recorded, and check release units at generation time

## Priority
Medium

## Summary
`manage_workitem_stage.py close-plan` moves a Plan to `plans/done/` without checking that its `### Work Items Created` table lists the generated procedures, and `finalize_procedures.py` does not compare the release unit a procedure names with the Plan's declaration. A procedure that named the wrong release unit was found only at the last step, and the Plan was archived with the placeholder row still in place. Add the two checks.

## Background
- In the binswap001 batch (2026-12-11) `append_plan_work_items.py` printed `FINDING: ... names unit binary-swap-report (Phases [1, 2]), the plan cites the row in [3, 5]` and returned 1 (`tools/append_plan_work_items.py` lines 279-280); the batch command chain ignored that exit code, ran `close-plan`, and the Plan moved with the template's placeholder row in `Work Items Created`. The rows were appended to the archived Plan afterwards (Operationally observed).
- `tools/manage_workitem_stage.py` documents extra refusals for `close-issue` (a non-Frozen Plan) and `close-implementation` (a `Pending` row) but none for `close-plan` beyond the shared move checks (docstring lines 8-30) (Explicit in code).
- `finalize_procedures.py` reported `OK: 4 procedure(s) checked` for the same procedures, so the release-unit mismatch is not part of its checks; it surfaced only in `append_plan_work_items.py` at Step 4 (Operationally observed).
- `skills/plan-to-implementation-procedure/workflow.md` Step 4 requires the Work Items Created rows before the move and names `append_plan_work_items.py` as the preferred writer (Explicit in docs).

## Problem
The workflow rule that every generated procedure is recorded before the Plan moves is enforced only by the order the executor runs commands in, and the release-unit mismatch is detected late.

## Reason for Change
A Plan archived without its procedure rows loses the link from the Plan to its procedures, which `close_procedures_batch.py` and `check_workitem_traceability.py --plan-coverage` later depend on. The fix is small and removes a manual recovery.

## Implementation Intent
Make `close-plan` refuse the move while `Work Items Created` still holds the placeholder row and the Plan's `Implementation steps` cite at least one target file that has a generated procedure for it (override only with `--force` and `--reason`, as the other subcommands do). Move the release-unit consistency check into `finalize_procedures.py` so it runs right after generation.

## Target Files or Areas
- `tools/manage_workitem_stage.py`
- `tools/finalize_procedures.py`
- `tests/tools/test_manage_workitem_stage.py`
- `tests/tools/test_finalize_procedures.py`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Add the placeholder-row refusal to `close-plan` with the `--force --reason` override and a message naming `append_plan_work_items.py`.
- Add the release-unit versus `### Release units` check to `finalize_procedures.py`, with the same finding text `append_plan_work_items.py` uses.
- Update the tool rows of `tools/TOOL_DESCRIPTIONS.md`.

## Constraints
- `close-issue` and `close-implementation` behavior and exit codes stay unchanged.
- A Plan whose steps cite no target file with a procedure (nothing to record) still moves.
- `tools/manage_workitem_stage.py` is 21198 bytes and `tools/finalize_procedures.py` 10682 bytes, both below the 32768-byte gate with no baseline row.

## Acceptance Criteria
- `close-plan` on a Plan with the placeholder row and generated procedures exits non-zero and moves nothing; with the rows recorded it moves.
- `finalize_procedures.py` reports a procedure whose release unit disagrees with the Plan.
- The new tests fail before the change and pass after it.

## Testing Expectations
Unit tests in the named test modules that fail before the change and pass after it, a mutation check (revert one change and confirm its test fails), Documentation consistency of `tools/TOOL_DESCRIPTIONS.md` (`uv run python tools/check_tool_descriptions_sync.py`) and the tool validation sequence of `routing.md` "Adding a new tool" (ruff format and check, mypy on the file, bandit, a smoke run on live data).

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` rows for the two tools change.

## Out of Scope
- Changing `append_plan_work_items.py` (it already exits 1 on a finding).
- Auto-writing the rows from `close-plan`.

## Dependencies
- N/A: none. No open Issue or Plan targets these tools (`rg` over `plans/` and `issues/`).

## Unresolved Questions
- Whether `close-plan` should write the rows itself instead of refusing (`不明`; refusing keeps the tool read-mostly and matches the other subcommands).

## AI Implementation Instruction
Keep the diff to the five files. Do not change existing exit codes or flags. Reproduce the missing-row case with a fixture first. Report commands and exit codes.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261211-104218
- **Related target files**: `tools/manage_workitem_stage.py`, `tools/finalize_procedures.py`, `tests/tools/test_manage_workitem_stage.py`, `tests/tools/test_finalize_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`
