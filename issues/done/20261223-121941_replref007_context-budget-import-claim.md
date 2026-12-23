# Correct the claim that no other agent module imports from context_budget

## Priority
Medium

## Summary
Two context-budget docstrings state a stale structural fact. The agent.context_budget module
claims no other agent module imports from it, which is false. The agent.turn_result module
names llm_turn_runner and orchestrator as the modules that share its context-budget exception,
which the replref005 move made incomplete. Rewrite both so they state the actual relationships.

## Background
`plans/done/20261223-015413_replref005_context-budget-gate-extraction.md` moved the
context-budget enforcement point into `scripts/agent/context_budget_gate.py`. Its procedure
`implementations/20261223-093839_03_scripts_agent_context_budget.py.md` rewrote only the
clause that names the enforcement point. While verifying that procedure against the source,
the clause in the same sentence that claims no other agent module imports from the module
was found to be already false. It is out of that procedure's frozen scope, so it is filed
here as a separate documentation defect.

## Problem
All points are `Explicit in code`.

- `scripts/agent/context_budget.py` states "which is why no other agent module imports from
  here" in its module docstring.
- `rg -n "from agent\.context_budget import" scripts/` at HEAD 0c9409667 returns four
  importers: `scripts/agent/conversation_state_manager.py:27`, `scripts/agent/turn_result.py:19`,
  `scripts/agent/diagnostic_store.py:22`, `scripts/agent/history.py:28`.
- `scripts/agent/context_budget_gate.py`, added by the replref005 plan, imports
  `BudgetCategory`, `BudgetCounts`, `BudgetResult`, `evaluate_budget`, and the `REASON_*`
  constants from the same module.
- `scripts/agent/turn_result.py:8-9` says the context-budget exception is "the contract
  shared by llm_turn_runner.py and orchestrator.py". After the replref005 move the gate
  module is the raiser, so the sentence names the wrong pair of modules. This inaccuracy is
  introduced by that Plan, whose frozen target table lists `turn_result.py` only as a
  Reference File, so the fix belongs in a follow-up work item rather than in that Plan.

## Reason for Change
A docstring that states a false structural fact is read as a constraint by the next
maintainer: it invites a change that "keeps the module import-free", and it hides that the
reason codes and category names are shared vocabulary used across the agent package.

## Implementation Intent
Keep the data-only statement, which is true: no field holds content text, and the module
reads no configuration and calls no tokenizer. Replace only the clause that draws the false
conclusion, so the sentence explains that the reason codes, category names, and the
evaluation function are the shared vocabulary other agent modules import.

## Target Files or Areas
- `scripts/agent/context_budget.py`
- `scripts/agent/turn_result.py`

## Required Changes
- Remove or rewrite the "no other agent module imports from here" clause so the docstring
  states the actual importers' relationship.
- Keep the sentence that names `agent.context_budget_gate` as the enforcement point and
  `agent.services.context_view` as the display view.
- Name `agent.context_budget_gate` as the module that raises `ContextBudgetExceededError` in
  the `turn_result.py` module docstring, keeping the existing note that the exception lives
  there to keep the import direction acyclic.

## Constraints
- Docstring text only: no change to the budget rules, reason constants, or dataclasses.
- `uv run python tools/check_docstrings.py` must report no new violation, and the generated
  reference table must stay in sync with the docstring's first line.

## Acceptance Criteria
- The module docstring contains no claim contradicted by `rg -n "from agent\.context_budget import" scripts/`.
- The data-only boundary statement and the enforcement-point sentence are unchanged in meaning.
- The `turn_result.py` docstring names the gate module as the raiser of `ContextBudgetExceededError` and keeps the import-direction explanation intact.
- The documentation and reference-table validation gates pass.

## Testing Expectations
- `uv run python tools/run_validation_gates.py` (documentation gates, `generate_reference_table.py --check`).
- No new tests: docstring text only.

## Documentation Impact
Docstring text of one module. No `docs/` page states this claim, so no page changes; the
generated API reference copies only the first docstring line and must stay consistent.

## Out of Scope
- The budget rule functions, reason constants, and dataclasses in `agent.context_budget`.
- `scripts/agent/context_budget_gate.py` and the other importing modules
  (`agent.conversation_state_manager`, `agent.history`, `agent.diagnostic_store`).
- `scripts/agent/llm_turn_executor.py`, which already maps the raised error to a turn outcome.

## Dependencies
- `plans/done/20261223-015413_replref005_context-budget-gate-extraction.md` lands the gate
  module this issue describes. Apply after that Plan's commit so the sentence names the gate.

## Unresolved Questions
- N/A: none. The importer list above is the confirmed fact the rewrite must match.

## AI Implementation Instruction
Edit only the module docstring sentence. Do not restate a completeness claim without the
command that supports it next to it.

## Traceability
- **Workflow phase**: python-code-review
- **Source issue**: N/A: this document is the issue
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/done/20261223-015413_replref005_context-budget-gate-extraction.md
- **Source implementation procedure**: implementations/20261223-093839_03_scripts_agent_context_budget.py.md
- **Generated at**: 20261223-121941
- **Related target files**: `scripts/agent/context_budget.py`, `scripts/agent/turn_result.py`
