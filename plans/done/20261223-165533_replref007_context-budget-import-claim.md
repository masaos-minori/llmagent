## Goal
- The module docstrings of `agent.context_budget` and `agent.turn_result` state only relationships that the source supports, and each completeness-style claim has its command next to it.

## Priority
Medium

## Scope
- **In-Scope**: The module docstring sentence of `agent.context_budget` that claims no other agent module imports from it, and the sentence of the `agent.turn_result` module docstring that names the modules sharing the context-budget exception.
- **Out-of-Scope**: Budget rules, reason constants and dataclasses, `agent.context_budget_gate` and the other importers, `agent.llm_turn_executor`, and any other text of the two docstrings.
- **Dependencies**: The replref005 Plan, which added the gate module, is completed and committed, so the sentence can name it.

## Background
The replref005 Plan moved the context-budget enforcement point into `agent.context_budget_gate` and rewrote only the clause naming it. The clause after it, which claims that no other agent module imports from `agent.context_budget`, was already false and was out of that procedure's frozen scope.

## Problem
- `scripts/agent/context_budget.py` says the enforcement point and the display view pass the values in, "which is why no other agent module imports from here". `rg -n "from agent\.context_budget import" scripts/` at HEAD `ba01197eb` returns five importing modules: `context_budget_gate.py`, `diagnostic_store.py`, `history.py`, `repository_reference.py` and `turn_result.py` (the Issue listed four at an older HEAD, including `conversation_state_manager.py`, which no longer imports it) (checked in Step 2).
- `agent.services.context_view` imports nothing from `agent.context_budget` and builds its own `ContextBudget` from `agent.services.models`, so naming it as a module that passes values into this one is also unsupported (checked in Step 2).
- `scripts/agent/turn_result.py` says the context-budget exception is "the contract shared by llm_turn_runner.py and orchestrator.py". Neither module references `ContextBudgetExceededError`: `agent.context_budget_gate` raises it, `agent.llm_turn_executor` catches it, and `TurnResult.exception` carries it (checked in Step 2).
- Correction to the Issue: the `turn_result.py` docstring contains no existing note that the exception lives there to keep an import direction acyclic; the only import-direction sentence is about `TurnResult` and `orchestrator.py` (checked in Step 2).

## Reason for Change
A docstring that states a false structural fact is read as a constraint by the next maintainer: it invites a change that keeps the module import-free and hides that the reason codes and category names are shared vocabulary.

## Implementation Intent
Keep the true data-only statement. Replace the clause that draws the false conclusion with a statement of the real relationship that carries the `rg` command which lists the importers, instead of enumerating them. In `turn_result.py` name the gate as the raiser, the executor as the module that maps it, and `TurnResult` as the carrier.

## Requirements
- `REQ-001`: The module docstring of `scripts/agent/context_budget.py` no longer claims that no other agent module imports from it, names `agent.context_budget_gate` as the enforcement point that passes the values in, keeps the data-only statement unchanged, and states that the reason codes, category names and evaluation function are shared vocabulary of the agent package, with the `rg` command that lists the importers.
- `REQ-002`: The module docstring of `scripts/agent/turn_result.py` names `agent.context_budget_gate` as the module that raises `ContextBudgetExceededError`, keeps the existing sentence about `TurnResult` and the circular dependency, and does not name `llm_turn_runner.py` and `orchestrator.py` as sharers of the exception.
- `REQ-003`: Only docstring text changes: the first docstring line of both modules, the budget rules, constants and dataclasses stay as they are.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context_budget.py` | Modify: rewrite the last sentence of the module docstring. | It claims that no other agent module imports from the module. | REQ-001, REQ-003 / AC-1, AC-2 | The sentence `which is why no other agent module imports from here`; five importers returned by `rg -n "from agent\.context_budget import" scripts/` (checked in Step 2) | N/A: docstring text; the documentation gates are the test | Verified |
| `scripts/agent/turn_result.py` | Modify: rewrite the second paragraph of the module docstring that names the sharers of the exception. | It names `llm_turn_runner.py` and `orchestrator.py`, which do not reference the exception. | REQ-002, REQ-003 / AC-3 | The paragraph `the contract shared by llm_turn_runner.py and orchestrator.py`; `raise ContextBudgetExceededError(` only in `context_budget_gate.py` and `except ContextBudgetExceededError` in `llm_turn_executor.py` (checked in Step 2) | N/A: docstring text; the documentation gates are the test | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `scripts/agent/context_budget_gate.py` | It raises the exception and imports from `context_budget`. | REQ-001, REQ-002 |
| `scripts/agent/llm_turn_executor.py` | It catches the exception and maps it to a turn outcome. | REQ-002 |
| `scripts/agent/services/context_view.py` | It does not import `agent.context_budget`. | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The `context_budget.py` docstring contains no claim contradicted by `rg -n "from agent\.context_budget import" scripts/`, and it carries that command next to the shared-vocabulary statement.
- `AC-2` (`REQ-001`, `REQ-003`): The data-only boundary statement and the enforcement-point naming keep their meaning, and the first docstring line is unchanged.
- `AC-3` (`REQ-002`, `REQ-003`): The `turn_result.py` docstring names the gate as the raiser of `ContextBudgetExceededError`, keeps the `TurnResult` circular-dependency sentence and the aggregate-only sentence, and its first line is unchanged.
- `AC-4` (`REQ-001`, `REQ-002`): `uv run python tools/check_docstrings.py` reports no new violation and `uv run python tools/run_validation_gates.py` passes, including `generate_reference_table.py --check`.

## Tests
No new tests: docstring text only (`REQ-001`, `REQ-002`, `REQ-003`). The documentation and reference-table gates verify the result.

## Documentation Impact
N/A: no `docs/` page states either claim (`rg -n "no other agent module|shared by llm_turn_runner" .` finds only the two docstrings, checked in Step 3); the generated API reference copies only the first docstring line, which does not change.

## Assumptions
- Judgment call (owner decision, adopted under the owner's standing instruction to examine such items and proceed with the recommended option): the Issue asks to keep naming `agent.services.context_view` as the display view. It is dropped, because that module does not import `agent.context_budget` and the sentence would state another unsupported relationship. Options were (a) keep it as the Issue says, (b) drop it; (b) is chosen because the Issue's own instruction forbids a relationship claim without support.
- Judgment call: the importers are not enumerated; the docstring carries the `rg` command, so the text cannot drift when an importer is added.
- The Issue's phrase "keeping the existing note that the exception lives there to keep the import direction acyclic" refers to no existing sentence; the Plan keeps the existing `TurnResult` sentence and invents no rationale.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context_budget.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |
| `scripts/agent/turn_result.py` | Modify | Low | N/A | N/A | not applicable (rsynced) |

## Design
- Path A: two files, docstring text only, no interface or schema change.
- New last sentence of `context_budget.py` (wording may be tightened at implementation, meaning fixed): "The module reads no configuration and calls no tokenizer; the enforcement point (`agent.context_budget_gate`) passes the values in. The reason codes, category names and the evaluation function are the vocabulary the agent package shares; `rg -n "from agent\.context_budget import" scripts/` lists the importing modules."
- New second paragraph of `turn_result.py`: the context-budget domain exception, raised by `agent.context_budget_gate`, mapped to a turn outcome by `agent.llm_turn_executor` and carried by `TurnResult.exception`; the aggregate-only sentence stays.
- Fallout check (checked in Step 3): not affected: no module size or skill size gate applies to a docstring-sized change (`wc -c`: both far below 32768 B), no pinned count, tool inventory or generated block changes (the reference table copies only first lines).

## Implementation steps
1. **Phase 1: Rewrite the docstrings**
   - [ ] Rewrite the last sentence of the module docstring of `scripts/agent/context_budget.py` (`REQ-001`, `REQ-003`).
   - [ ] Rewrite the second paragraph of the module docstring of `scripts/agent/turn_result.py` (`REQ-002`, `REQ-003`).
2. **Phase 2: Verification**
   - [ ] Run `rg -n "from agent\.context_budget import" scripts/` and compare it with the new text of `scripts/agent/context_budget.py` (`REQ-001`).
   - [ ] Run `uv run python tools/check_docstrings.py` and `uv run python tools/run_validation_gates.py` for `scripts/agent/context_budget.py` and `scripts/agent/turn_result.py` (`REQ-001`, `REQ-002`).
   - [ ] Hand off deployment to `skills/deploy/SKILL.md` for `scripts/agent/context_budget.py` and `scripts/agent/turn_result.py` after commit and push; deploying is the user's decision.

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| `scripts/agent/context_budget.py` | Search | `rg -n "from agent\.context_budget import" scripts/` | The listed modules match the docstring statement | Five importing modules |
| `scripts/agent/context_budget.py`, `scripts/agent/turn_result.py` | Checkers | `uv run python tools/check_docstrings.py` | No new violation | OK |
| `scripts/agent/context_budget.py`, `scripts/agent/turn_result.py` | Checkers | `uv run python tools/run_validation_gates.py` | All applicable gates pass | Pass |

`diff-cover`: N/A: docstring-only change; no executable line changes.

## Risks
- **Risk**: The rewritten sentence is again read as a completeness claim. → **Mitigation**: it carries the command that lists the importers instead of a list.
- **Risk**: A docstring change shifts a generated reference row. → **Mitigation**: only the first docstring line is copied and it does not change; `generate_reference_table.py --check` runs in the gates.

## Execution Status
### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rewrite the docstrings | Completed | — | 20261223-171150 |  |
| 2 | Verification | Completed | — | 20261223-171150 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261223-170509_1_scripts_agent_context_budget.py.md | 1,2 | Procedure | Completed | — | — |
| implementations/20261223-170509_2_scripts_agent_turn_result.py.md | 1,2 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261223-121941_replref007_context-budget-import-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261223-165533
- **Evidence revision**: ba01197eb7af3a94dec77265d4a88ef8fc1bbc52
- **Related target files**: `scripts/agent/context_budget.py`, `scripts/agent/turn_result.py`

### Requirement Traceability
See `templates/requirement-traceability.md` for the canonical column format.

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes (rewrite the false clause); Problem | `scripts/agent/context_budget.py` | 1, 2 | AC-1, AC-2 | Documentation gates; rg check of AC-1 | Confirmed by repository evidence |
| REQ-003 | Constraints (docstring text only) | `scripts/agent/context_budget.py` | 1, 2 | AC-1, AC-2 | check_docstrings; generate_reference_table --check | Explicit in issue |
| REQ-002 | Required Changes (name the gate in `turn_result.py`); Problem | `scripts/agent/turn_result.py` | 1, 2 | AC-3 | Documentation gates | Confirmed by repository evidence |
| REQ-003 | Constraints (docstring text only) | `scripts/agent/turn_result.py` | 1, 2 | AC-3 | check_docstrings; generate_reference_table --check | Explicit in issue |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261223-170508 -->
