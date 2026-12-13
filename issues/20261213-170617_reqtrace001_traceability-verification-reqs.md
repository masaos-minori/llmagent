# Make the requirement traceability generator cover verification-only requirements and the itself test cell

## Priority
Medium

## Summary
`tools/generate_requirement_traceability.py` builds the Requirement Traceability table from the Plan's `Implementation Target Files` rows only, so a Requirement that no target row cites (a verification-only requirement) is silently dropped, and a row whose `Related Tests` cell is `itself` gets `N/A` as its test. Fix both, and make the issue-to-plan skill name the `--insert --columns` path, so the table is generated instead of written by hand.

## Background
- Evidence (confirmed, repository): `build_rows` iterates the parsed target rows (`tools/generate_requirement_traceability.py:141`, `tools/generate_requirement_traceability.py:101`), and the test cell is the backticked paths found in `Related Tests` or `N/A` (`tools/generate_requirement_traceability.py:151`). A Requirement appears in the output only when a target row's requirement cell cites it.
- Evidence (confirmed, probe in the 2026-12-13 session): on a copy of the `shellci002` Plan with its table removed, `--insert --columns` produced rows for `REQ-001` and `REQ-002` and none for `REQ-003`, the verification-only requirement (the Plan's step 2 modifies no file); the test cell of both rows was `N/A` because the target row's `Related Tests` was `itself`.
- Evidence (confirmed, session record): the table was written by hand for three Plans (`cimcp001`, `shellci001`, `shellci002`), each with a hand-written row for its verification-only requirement, and corrected by hand after the mechanical columns disagreed with the acceptance column.
- `skills/issue-to-plan/workflow.md:482` says the mechanical columns come from the tool but does not mention `--insert` or `--columns`, which is how a hand-written table became the habit.

## Problem
The generator produces an incomplete table without saying so, and its sentence in the skill does not lead the author to the options that fill the rest. An author therefore writes the table by hand, which is what the generator exists to prevent, and a dropped requirement is not noticed until a later check.

## Reason for Change
Every Plan has this table and every Plan with a verification step (almost all of them) hits the gap, so the hand-written path is the normal path today. A silently dropped Requirement also weakens the traceability the table is for.

## Implementation Intent
Build the rows from the Plan's `## Requirements` list as well as the target rows: a Requirement that no target row cites gets one row with a target of `N/A: verification only, no file row` and the step and acceptance values derived from the steps and acceptance criteria that cite it. Resolve `itself` in `Related Tests` to the row's own file for the test cell. Keep a filled cell untouched and keep `--dry-run` as it is. Update the skill sentence so it names `--insert` and `--columns`.

## Target Files or Areas
- `tools/generate_requirement_traceability.py`
- `tests/tools/test_generate_requirement_traceability.py`
- `skills/issue-to-plan/workflow.md` (the sentence at Step 7)
- `tools/TOOL_DESCRIPTIONS.md` (the tool's row)

## Required Changes
- Emit a row for every Requirement of the Plan, including one cited by no target row, with the step and acceptance columns derived from the Plan's steps and acceptance criteria.
- Treat `itself` in `Related Tests` as the row's own file path for the test cell.
- Report, on a dry run, any Requirement that has no row and cannot be derived.
- State `--insert --columns` in the skill sentence.

## Constraints
- A filled cell is never overwritten, `--insert` still replaces only the placeholder, and `--dry-run` still writes nothing.
- The output of a Plan whose every Requirement is cited by a target row stays the same except for the `itself` test cell.
- The table format is the canonical one of `templates/requirement-traceability.md`.

## Acceptance Criteria
- For a Plan whose last Requirement is cited by no target row, the generated table has a row for it with a target of `N/A: verification only, no file row` and its step and acceptance values.
- A target row whose `Related Tests` is `itself` yields its own file in the test cell.
- The output for a Plan with no verification-only Requirement is otherwise unchanged.
- The skill sentence names `--insert --columns`.

## Testing Expectations
- Unit tests in `tests/tools/test_generate_requirement_traceability.py` for the verification-only row, the `itself` cell, a filled cell kept as it is, and an unchanged result for a fully cited Plan.
- `uv run ruff format --check`, `uv run ruff check`, `uv run mypy --no-namespace-packages` on the changed files, `uv run python tools/check_workitem_structure.py --file` on a Plan the tool wrote, and `uv run python tools/run_validation_gates.py`.

## Documentation Impact
Update the Step 7 sentence of `skills/issue-to-plan/workflow.md` and the tool's row in `tools/TOOL_DESCRIPTIONS.md`: intent (generate the whole table), the options, and the verification-only row.

## Out of Scope
- Generating the Source and Status columns, which need author judgment and stay in `--columns`.
- Changing the canonical column format or the requirement-traceability template.
- The other tools of this batch.

## Dependencies
N/A: none. The sibling check found no open issue or in-flight plan that names `tools/generate_requirement_traceability.py`. The issue `rowself001` of this batch also concerns the `itself` convention and touches a different tool.

## Unresolved Questions
- 不明: how a Requirement's step should be derived when several steps cite it (a proposed rule: list all, in step order).
- 不明: whether a Plan always lists its Requirements in a `## Requirements` list in the form the tool can parse; a Plan that does not should be reported, not guessed.

## AI Implementation Instruction
- Keep the existing behavior for fully cited Plans and never overwrite a filled cell.
- Derive the new values only from the Plan's own steps and acceptance criteria; report what cannot be derived.
- Do not change the canonical table format.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-170617
- **Related target files**: `tools/generate_requirement_traceability.py`, `tests/tools/test_generate_requirement_traceability.py`, `skills/issue-to-plan/workflow.md`, `tools/TOOL_DESCRIPTIONS.md`
