# Keep procedure pass timestamps of different Plans from colliding

## Priority
Medium

## Summary
Two Plans whose procedures are generated within the same second share one pass timestamp, and the Plan acceptance check then judges the other Plan's documents as its own. Make each pass identifiable per Plan.

## Background
The procedure generators record one timestamp per Plan and use it as the filename prefix of every document of that pass. Observed on 2026-12-23: seven Plans processed by one script received the prefixes 20261223-185607 and 20261223-185608. `finish_plan_procedures.py` failed for all seven with `target is not a Plan row` findings until the documents were renamed by hand. The history is in the commit that added the deploy002 and wfeff001-006 procedures.

## Problem
The prefix is unique only by wall-clock second. `find_or_record_pass_timestamp` in `tools/generate_workitem.py` does not check whether another Plan already uses the value. `parse_generated_docs` in `tools/append_plan_work_items.py` selects documents with a glob on the prefix alone. Check with `rg -n "def find_or_record_pass_timestamp|def parse_generated_docs" tools`.

## Reason for Change
A scripted run over several Plans hits this every time, and the only remedy is a manual rename of files and of the timestamps recorded inside them. Output filenames differ only by row number and target slug, so two Plans that share a target at the same row position would also collide on the path itself.

## Implementation Intent
Make ownership explicit instead of relying on the clock: the readers of a pass should count only documents whose `Source plan` is the Plan being judged, and a newly recorded pass timestamp should not repeat one that another Plan already holds.

## Target Files or Areas
- `tools/generate_workitem.py` (pass timestamp)
- `tools/append_plan_work_items.py` (document selection by prefix)
- `tools/finalize_procedures.py` (prefix collection)
- Their tests under `tests/tools/`
- `tools/TOOL_DESCRIPTIONS.md`

## Required Changes
- Restrict the documents a pass is judged on to those whose `Source plan` names the given Plan; `plans/` and `plans/done/` paths of one Plan count as the same.
- When a pass timestamp is first recorded, pick a value that no other Plan's marker or procedure document uses.
- Describe the rule in the tool inventory.

## Constraints
- Existing documents and recorded markers stay valid without renaming.
- The filename format `{timestamp}_{seq}_{slug}.md` does not change.

## Acceptance Criteria
- A test generates procedures for two Plans with a fixed, identical clock value and the acceptance check passes for both.
- A test with two Plans' documents under one shared prefix reports no finding about the other Plan's documents.
- A rerun for one Plan keeps the timestamp it already recorded.

## Testing Expectations
Unit tests in `tests/tools/`, plus `uv run python tools/run_validation_gates.py`.

## Documentation Impact
`tools/TOOL_DESCRIPTIONS.md` only. No `docs/` change.

## Out of Scope
- Issue and Plan filename timestamps.
- Changing the procedure template.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Keep the change to the timestamp allocation and the document selection. Do not change which findings the checks report for a single Plan. Do not rename existing work items.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `find_or_record_pass_timestamp` returns a new clock value without looking at other Plans; `parse_generated_docs` globs on the prefix only; `finalize_procedures.py` `_release_unit_results` collects prefixes and passes them on. `generate_repeated_procedures.py` and `generate_procedures_from_spec.py` use the same allocator, so fixing it covers them.
- Constraint not stated: `tools/generate_workitem.py` is 31767 B against the 32768 B module limit, so the uniqueness lookup belongs in a separate module.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-193209
- **Related target files**: `tools/generate_workitem.py`, `tools/append_plan_work_items.py`, `tools/finalize_procedures.py`, `tools/TOOL_DESCRIPTIONS.md`
