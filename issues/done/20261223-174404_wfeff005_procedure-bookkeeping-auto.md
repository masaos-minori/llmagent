# Generate Release unit and new-symbol marks when procedures are created

## Priority
Medium

## Summary
Three bookkeeping rules are applied by hand in the plan-to-implementation-procedure step: the Release unit line, the `(new)` marking of symbols a procedure creates, and `mark_procedure_new_symbols.py` for symbols created by a sibling procedure. Have the generation or finishing tool do them from the Plan.

## Background
Found while running the issue -> plan -> implementation workflow (memo2 batch of 2026-12-23). Measurements were taken on the same host on 2026-12-23 (`Operationally observed`). While authoring procedures for many plans in this session, the Release unit line had to be replaced only when the Plan's `### Release units` names the unit, new symbols needed `(new)`, and a symbol that a later sibling creates needed `uv run python tools/mark_procedure_new_symbols.py mark <doc> --symbols a,b` before `detect_stale_references.py` passed (`Operationally observed`). `append_plan_work_items.py` already checks `Release unit` against the Plan (`rg -n 'Release unit' tools/append_plan_work_items.py`).

## Problem
The rules are only discoverable by failing a checker, and each failure costs a revision of every procedure of the plan.

## Reason for Change
A mechanical step that the plan already determines is left to the AI, which is a source of operation errors and extra tokens.

## Implementation Intent
Let `generate_workitem.py` (procedure kind) fill the Release unit from the Plan when the Plan declares units, and let `finish_plan_procedures.py` run the new-symbol marking for symbols that the plan's own new-symbol list names. Keep the checkers as the final guard.

## Target Files or Areas
- `tools/generate_workitem.py`
- `tools/finish_plan_procedures.py`
- `tools/mark_procedure_new_symbols.py`
- `skills/plan-to-implementation-procedure/`

## Required Changes
- Fill `Release unit` automatically from the Plan.
- Run the new-symbol marking from the Plan's new-symbol information.
- State in the skill which bookkeeping is automatic and which stays manual.

## Constraints
The Plan must remain the single source. A procedure that names a unit the Plan does not declare must still be rejected.

## Acceptance Criteria
- For a Plan with named Release units, generated procedures need no manual Release unit edit to pass `check_workitem_structure.py` and `append_plan_work_items.py`.
- For a Plan that creates a symbol used by a later sibling, `detect_stale_references.py` passes without a manual `mark` call.
- The behavior for a Plan without Release units is unchanged.

## Testing Expectations
- Tests with a fixture Plan that has two units and a fixture Plan that has none.
- A sibling-symbol fixture.
- `uv run python tools/run_validation_gates.py` passes.

## Documentation Impact
Update `skills/plan-to-implementation-procedure/` and the tool rows in `tools/TOOL_DESCRIPTIONS.md`.

## Out of Scope
- Changing the Plan template.
- Changing the stale-reference rules.

## Dependencies
N/A: none

## Unresolved Questions
Where the Plan records new symbols in a machine-readable form is `Needs confirmation` (check `templates/plan.md`); if it does not, the design must add it.

## AI Implementation Instruction
Automate only what the Plan already determines. Keep every existing checker as a guard.

## Verification Results
Checked against the source on 2026-12-23. Where a line here differs from the text above, this section applies.

- Confirmed: `generate_workitem.py` and `generate_repeated_procedures.py` never fill `Release unit`; `generate_procedures_from_spec.py` already does.
- Corrected: the Plan template has no machine-readable list of new symbols, and `finalize_procedures.py --apply` already adds `(new)` to names the document creates. An earlier-`seq` sibling declaration resolves automatically; a later-sibling declaration is refused by design.
- Decided: automate `Release unit` only and document the symbol rules. The new-symbol automation and its Acceptance criterion are dropped, because they would need a Plan template change (Out of Scope) or a weaker stale-reference rule.

## Traceability
- **Workflow phase**: issue-creator
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: not filed from a Plan
- **Source implementation procedure**: N/A: not filed from an implementation procedure
- **Generated at**: 20261223-174404
- **Related target files**: tools/generate_workitem.py, tools/finish_plan_procedures.py, tools/mark_procedure_new_symbols.py, skills/plan-to-implementation-procedure/
