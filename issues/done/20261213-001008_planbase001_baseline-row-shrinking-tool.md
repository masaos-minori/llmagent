# Baseline row for a shrinking tool

## Priority
Low

## Summary
Add one sentence to `templates/plan.md`'s `Implementation Target Files` rules so that a checker baseline file gets its own row when a change moves a baselined file's size in either direction, and state that a shrink MUST tighten the recorded row in the same change. Filed from the `sizebase001` cycle, which found 72 B of slack left behind because a Plan listed the baseline as a read-only reference.

## Background
- `sizebase001` measured `tools/detect_stale_references.py` at 40812 B against a `40884` B row in `tools/check_module_size_tools_baseline.txt`; the archived `stale001` Plan listed the baseline as a read-only reference and forbade editing it, so the shrink was reported by the gate but never recorded (`plans/done/20261211-090423_stale001_stale-refs-mutants-noise.md` REQ-003).
- `templates/plan.md` already says a test, configuration, schema, migration, deployment, or documentation file gets its own row when it requires modification, but it does not name a baseline file, and its `Reference Files` rule forbids modifying a listed file. A baseline `.txt` therefore has no explicit home, which is what let the `stale001` Plan put it in `Reference Files` while requiring the tool to offset its own bytes.
- `tools/check_module_size.py` reports a shrunk baselined file as an advisory entry to tighten (exit 0), so an unactioned report leaves permanent slack.
- Placement evidence: `templates/plan.md` is the canonical source of the row rules that `skills/issue-to-plan/workflow.md` defers to, and it has 7273 B of headroom (13207 B of a 20480 B ceiling). `rules/tool-gates.md` row 22 already states the shrink-only gate but has only 10 B of headroom (20470 B), so the sentence cannot be added there (`uv run python tools/check_skill_size.py --headroom`, measured 2026-12-13).

## Problem
Planner guidance does not say what happens to a baseline row when a change shrinks the file it records, so a Plan can leave the recorded ceiling stale and the gate's advisory report unactioned.

## Reason for Change
The baseline is documented as shrink-only, but nothing in the Plan-writing guidance makes a shrink reach the baseline row. `sizebase001` is the one-row repair; this issue is the rule that prevents the same slack from recurring.

## Implementation Intent
One bullet in `templates/plan.md`'s `Implementation Target Files` rules list, written as a placement rule rather than a tool change. Recommended placement: `templates/plan.md`, not the issue-to-plan workflow, because the workflow already defers to the template for row rules and the rule must not be stated twice.

Recommended wording (owner sign-off needed):

> - Record a checker baseline file (for example `tools/check_module_size_tools_baseline.txt` or `tools/check_skill_size_baseline.txt`) as its own row when a change moves a baselined file's size, in either direction: the recorded value is the ceiling, so a shrink MUST tighten the row in the same change rather than leave the gate's advisory report unactioned.

## Target Files or Areas
- `templates/plan.md` (recommended)
- `skills/issue-to-plan/workflow.md` only if the owner prefers the workflow to hold the rule; then `templates/plan.md` must keep a pointer instead of the sentence

## Required Changes
- Add the sentence above to `templates/plan.md`'s `Implementation Target Files` rules list, as one bullet among the existing per-row rules.
- Do not restate the rule in the workflow, and do not change any `## ` heading in the template.
- Do not edit any baseline file in this issue.

## Constraints
- No tool behavior, no gate, and no exit-code change; the advisory report stays report-only.
- `templates/plan.md` must stay under its 20480 B ceiling after the addition (7273 B headroom before).
- `rules/tool-gates.md` must not receive the sentence: 10 B headroom.
- `tools/TOOL_DESCRIPTIONS.md` needs no change, because no tool's documented behavior changes.

## Acceptance Criteria
- `templates/plan.md` contains the sentence, and `uv run python tools/check_skill_size.py` exits 0 with positive headroom for `templates/plan.md`.
- `git diff` shows one added bullet in `templates/plan.md` and no other file change.
- `uv run python tools/check_workitem_structure.py --file <the template>` still reports no findings, and `uv run python tools/generate_workitem.py --kind plan` output is unchanged (the rule is a prose bullet, not a section).

## Testing Expectations
- Run `uv run python tools/check_skill_size.py --headroom templates/plan.md` before and after and report both numbers.
- Confirm no test asserts the template's prose: `rg -n "templates/plan\.md" tests/`; then run `uv run pytest tests/tools/ -q -p no:randomly`.
- Run `uv run python tools/run_validation_gates.py` after the change.

## Documentation Impact
No `docs/` change. `tools/TOOL_DESCRIPTIONS.md` is unchanged: the tools it describes are not modified. The rule itself lives in `templates/plan.md`, which is the canonical document for it.

## Out of Scope
- The baseline row values (`sizebase001` handles the single row it named).
- The size checker's advisory-report behavior and exit codes.
- Any second statement of the rule in `routing.md`, `rules/`, or `skills/`.

## Dependencies
- N/A: none. The related repair work is `sizebase001`, and this issue does not have to wait for it.

## Unresolved Questions
- Whether the owner wants the sentence at all, or prefers the workflow to carry it, is `不明`; the recommended option above is `templates/plan.md` because that file already owns the row rules and has the headroom.
- Whether the sentence should name only the module-size baseline or every checker baseline file is `不明`; the recommended wording names both current size baselines by example.

## AI Implementation Instruction
Add one bullet to `templates/plan.md` only. Report the headroom numbers before and after, the `git diff`, and the commands with their exit codes. Ask for owner sign-off on the wording before editing.

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: `plans/20261213-005713_sizebase001_tighten-size-baseline.md`
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261213-001008
- **Related target files**: `templates/plan.md`
