# Make propose_step_mapping.py classify steps by their leading verb only

## Priority
Medium

## Summary
`tools/propose_step_mapping.py` marks a step whose first verb is a check verb as `mixed` (reported as uncertain) when any later word is a modify verb. A hand-off step that says "after the change is committed" is classified uncertain. Classify by the leading verb and keep the mixed result for explicit conjunctions only.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). A Plan step reading "Run ... after the change is committed and pushed" was reported as `uncertain` and had to be reworded to "after the commit and push" before the mapping accepted it (`Operationally observed`). `_item_kind` returns `mixed` when the first word is in `CHECK_VERBS` and any of the remaining words is in `MODIFY_VERBS` (`Explicit in code`, `tools/propose_step_mapping.py`, `_item_kind`). `MODIFY_VERBS` contains `change` (`rg -n 'MODIFY_VERBS' -A12 tools/propose_step_mapping.py`).

## Problem
A noun or past participle ("change", "updated") in a check or hand-off step is treated as an instruction to modify, which blocks the plan until a human rewords it.

## Reason for Change
The wording workaround costs a revision cycle per plan, and it is not stated in `skills/issue-to-plan` or the plan template, so an AI cannot know it in advance.

## Implementation Intent
Decide `mixed` from a modify verb that begins a clause (after `and`, `then`, a comma, or a semicolon) instead of any later word. Keep the current result for every step that the tests already classify.

## Target Files or Areas
- `tools/propose_step_mapping.py`
- `tests/tools/` (tests of this tool)

## Required Changes
- Change the mixed detection as described.
- Add test cases for a step with a noun or participle ("after the change is committed") and a step with a real second clause ("Run X and update Y").

## Constraints
Existing classifications in the tool's tests must not change. The tool stays a proposal generator and writes nothing.

## Acceptance Criteria
- "Run ... after the change is committed and pushed" is classified `check`.
- "Run X and update Y" is classified `mixed`.
- All existing tests of the tool pass.

## Testing Expectations
- Unit tests for both examples and for a hand-off step.
- `uv run python tools/run_validation_gates.py` passes.

## Documentation Impact
Update the tool's row in `tools/TOOL_DESCRIPTIONS.md` if the rule text is stated there.

## Out of Scope
- Adding verbs to either list.
- Changing how plan steps are written in the template.

## Dependencies
N/A: none

## Unresolved Questions
N/A: none

## AI Implementation Instruction
Change the classifier only. Run the existing tests before and after to prove that earlier classifications are unchanged.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `Run X after the change is committed and pushed` is classified `mixed`.
- Corrected: boundaries limited to `and`, `then`, comma, and semicolon change an existing classification (`Run the generator to drop ...` becomes `check`, and one existing test fails). With `to` also treated as a clause boundary, a prototype passed all 31 existing tests.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174403
- **Related target files**: tools/propose_step_mapping.py, tests/tools/
