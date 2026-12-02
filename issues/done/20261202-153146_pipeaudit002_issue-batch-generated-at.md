# fix(tools): make generate_issue_batch.py fill the Traceability Generated at field and document its placeholder

## Priority
Medium

## Summary
`tools/generate_issue_batch.py` sets the timestamp in a way that the issue-creator instructions and the tool description do not explain, and when the author does not know the hidden placeholder it silently adds a stray first line to the issue file and leaves the Traceability field as the author wrote it, while the structure check still reports no findings. Make the tool fill the documented field, document the one placeholder, and make the checker catch a field that is not a timestamp.

## Background
Evidence (Explicit in code, verified against master on 2026-12-02):
- `set_generated_at` in `tools/generate_issue_batch.py` rewrites a line that starts with `Generated at:`; otherwise replaces every literal `{{Generated at}}` in the body (all occurrences, so text that quotes the token is rewritten too, as happened to this very paragraph when this issue was generated); otherwise prepends `Generated at: <timestamp>` and a blank line to the file.
- No file under `skills/`, `templates/`, `rules/`, `prompts/`, or `tools/TOOL_DESCRIPTIONS.md` mentions `{{Generated at}}` (`rg` found none, before this issue was filed). `templates/issue.md` gives the Traceability field the placeholder `{timestamp from date +%Y%m%d-%H%M%S}`, and `skills/issue-creator/workflow.md` Step 10.3 says to fill `Generated at` from the filename timestamp. The tool's module docstring and its description row say only that the `Generated at` field "is set to the block's allocated timestamp".
- Operationally observed (this repository, 2026-12-02): a six-issue batch whose Traceability field held an author placeholder text was created with `Generated at: <timestamp>` as the first line of every file, the Traceability field unchanged, and `check_workitem_structure.py` (run by the tool at the end) printed `No findings`. The stray line and the field were fixed by hand.
- Every existing issue file begins with its `# <title>` line.

Needs confirmation: whether `tools/view_workitem.py` or `skills/issue-to-plan` read the first line of an issue for its title or other fields, which would make the stray line a functional defect rather than a cosmetic one.

## Problem
The documented contract ("the `Generated at` field is set") and the behavior (a field is set only when the author used an undocumented token, otherwise a non-template line is added) differ. The failure is silent: the checker accepts a Traceability value that is not a timestamp. A batch of issues can therefore be committed with a malformed first line and a wrong field.

## Reason for Change
The batch path is the default way to file several issues, and its output feeds `issue-to-plan`. Each affected batch costs manual repair, and an unrepaired one is silently inconsistent. Priority Medium: tool behavior that misleads an AI author and passes validation.

## Implementation Intent
- One documented way: the tool sets the Traceability `Generated at` value (the field `templates/issue.md` defines) from the allocated timestamp, whatever text the author left there, and never adds a non-template line.
- The checker treats a `Generated at` value that is not a `YYYYMMDD-HHmmss` timestamp, or a first line that is not a `# ` heading, as a finding.
- The documentation names the behavior in the three places an author looks: the tool row, the batch-path paragraph of `skills/issue-creator/workflow.md`, and the spec grammar.

## Target Files or Areas
- `tools/generate_issue_batch.py`, `tests/tools/` tests for it
- `tools/check_workitem_structure.py` (and its leftover-rule module) and its tests
- `skills/issue-creator/workflow.md` (Phase 10, batch path), `templates/issue.md` if the placeholder is standardized there
- `tools/TOOL_DESCRIPTIONS.md` rows for both tools

## Required Changes
- Change `set_generated_at` so it replaces the value of the Traceability `Generated at` field; decide and document what happens when the field is absent (fail with a clear error rather than prepend).
- Add the checker findings for a non-timestamp `Generated at` value and for a first line that is not a heading, with a baseline for archived issues if existing ones would fail.
- Document the contract in the tool rows and in Phase 10 of `skills/issue-creator/workflow.md`; keep the single-issue scaffold path (`generate_workitem.py`) consistent.

## Constraints
- Do not change the filename and timestamp allocation (strictly increasing one-second steps, collision check in `issues/` and `issues/done/`).
- A tool that rewrites a file keeps atomic writes and `--dry-run`.
- Follow `routing.md` "Adding a new tool" for each changed tool, and the `tools/` module-size baseline.
- The checker change must not fail on archived issues; use a baseline as other checks do.

## Acceptance Criteria
- A batch created with any text in the Traceability `Generated at` field ends with the allocated timestamp in that field and a `# <title>` first line.
- A batch whose block lacks the field fails before any write, naming the block.
- `check_workitem_structure.py` reports a non-timestamp value and a non-heading first line, and passes on the current tree.
- The documented behavior matches the tested behavior in all three documentation places.

## Testing Expectations
- Unit tests for the three cases (token present, plain field text, field absent) and for the new checker findings; a dry-run test.
- `tools/check_tool_descriptions_sync.py`, `uv run python tools/run_validation_gates.py`; a smoke run on a two-block spec in a scratch directory.

## Documentation Impact
The tool description rows and `skills/issue-creator/workflow.md` Phase 10 (operational behavior, failure behavior).

## Out of Scope
- Changing the template's other fields, the filename convention, or `generate_workitem.py`'s scaffold content beyond keeping it consistent.
- Repairing already committed issue files.

## Dependencies
- Related, done: `issues/done/20261117-123334_wftool005_workitem-batch-generate.md` (the original batch tool); re-read its grammar before editing.
- Independent of the other issues in this batch.

## Unresolved Questions
- 不明: whether any consumer reads the first line of an issue (decides whether the stray line is also a functional defect).
- 不明: whether the `{{Generated at}}` token should survive as an accepted alternative or be removed in favor of filling the field directly.

## AI Implementation Instruction
- Change the tool, its checker, its tests, and the three documentation places; no other file.
- Keep the spec grammar backward compatible for specs that already contain issue cross-reference tokens.
- Stop and report if archived issues would fail the new checker without a baseline.

## Traceability
- **Workflow phase**: `issue-creator`
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261202-153146
- **Related target files**: `tools/generate_issue_batch.py`, `tools/check_workitem_structure.py`, `skills/issue-creator/workflow.md`, `templates/issue.md`, `tools/TOOL_DESCRIPTIONS.md`
