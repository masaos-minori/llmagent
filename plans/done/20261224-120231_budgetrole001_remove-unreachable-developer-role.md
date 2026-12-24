## Goal
- Strict mypy reports no comparison-overlap in the budget gate, with the Developer category unchanged.

## Priority
Low

## Scope
- **In-Scope**: the files of `Implementation Target Files`.
- **Out-of-Scope**: every other file.
- **Dependencies**: N/A: none.

## Background
- `scripts/agent/context_budget_gate.py` compares `role == "developer"`.
- `scripts/agent/message_schema.py` accepts no such role; `context_budget.py` keeps a `DEVELOPER` category that stays empty.
- Strict mypy reports `comparison-overlap` there.
- Verified against the working tree on 2026-12-24.

Adversarial verification (2026-12-24):
- Refuted: the category is not a leftover. The approved plan `plans/done/20261204-090845_amem007_context-budget-diagnostics.md` REQ-001 and REQ-002 require a Developer category in the protected set, and `test_a_developer_message_is_its_own_category` asserts it.
- `validate_message` accepts no `developer` role, so no current producer emits one; only the type error is a defect.

## Problem
The check is a type error under strict mypy, although the category it serves is required.

## Reason for Change
The type error hides among other strict errors; the category itself stays.

## Implementation Intent
Keep the category that the budget contract defines and type the compared role as a plain string.

## Requirements
- `REQ-001`: `uv run mypy --no-namespace-packages --strict scripts/` reports no `comparison-overlap`.
- `REQ-002`: The Developer category and its protection are unchanged.

## Implementation Target Files
**Freeze status**: Frozen

| File Path | Change Responsibility | Reason for Modification | Related Requirement / Acceptance Criterion | Repository Evidence | Related Tests | Validation Status |
|---|---|---|---|---|---|---|
| `scripts/agent/context_budget_gate.py` | Modify: annotate the role variable as `str`. | The message type's role literal excludes `developer`. | REQ-001, REQ-002; AC-1, AC-2 | `role == "developer"` (checked in Step 2) | `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_context_budget.py` | Verified |

## Reference Files
| File Path | Why It Must Be Read | Related Target File or Requirement |
|---|---|---|
| `tools/check_tool_descriptions_sync.py` | N/A | REQ-001 |

## Acceptance Criteria
- `AC-1` (`REQ-001`): The strict run shows no such error.
- `AC-2` (`REQ-002`): The existing developer-message tests pass unchanged.

## Tests
- Existing tests; strict mypy on the file.

## Documentation Impact
None: no behavior change.

## Assumptions
- The cited code is unchanged when implementation starts.
- The owner's `memo1.md` instruction of 2026-12-24 is to proceed with the recommended option on owner-confirmation items.

## Unknowns
| ID | Unknown Description | Evidence Missing | Resolution Path | Blocking? (True/False) |
|---|---|---|---|---|
| UNK-01 | N/A: none open. | N/A | N/A | False |

## Affected areas
| File | Change | Blast Radius | Churn (30d) | Bus Factor | deploy.sh Impact |
|---|---|---|---|---|---|
| `scripts/agent/context_budget_gate.py` | Modify | Low | N/A | N/A | rsynced |

## Design
In `_message_category`, annotate `role: str`. No branch, enum member, or protected entry is removed.

## Implementation steps
1. **Phase 1: Apply the changes and verify**
   - [ ] Apply the code, test, and document changes together (REQ-001, REQ-002; `scripts/agent/context_budget_gate.py`)

### Release units
N/A: no release unit

## Validation plan
| Target File/Module | Testing Strategy (Unit/Integration) | Tool / Command to Run | Expected Outcome | Baseline (run at plan time) |
|---|---|---|---|---|
| changed modules | Unit | `uv run pytest --timeout=120 tests/agent/test_llm_turn_runner.py tests/agent/test_context_budget.py` | pass | not run |
| repository | Gates | `uv run python tools/run_validation_gates.py` | Pass | Pass at HEAD |

Coverage baseline: measured on changed lines at implementation (diff-cover, 90%).

## Risks
- **Risk**: The category is read as dead code again → **Mitigation**: The Issue records why it stays.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Apply the changes and verify | Completed | — | 20261224-130213 |  |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| implementations/20261224-121526_01_scripts_agent_context_budget_gate.py.md | 1 | Procedure | Completed | — | — |

## Traceability
- **Workflow phase**: issue-to-plan
- **Source issue**: issues/20261224-115031_budgetrole001_remove-unreachable-developer-role.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: N/A: this document is the generated plan
- **Source implementation procedure**: N/A: not applicable in this phase
- **Generated at**: 20261224-120231
- **Evidence revision**: e406d112519eaa305550344d5c048bd549967ead
- **Related target files**: `scripts/agent/context_budget_gate.py`

### Requirement Traceability

| Requirement ID | Source Issue section or evidence | Target file | Implementation step | Acceptance criterion | Test or validation item | Status |
|---|---|---|---|---|---|---|
| REQ-001 | Required Changes | `scripts/agent/context_budget_gate.py` | 1 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_context_budget.py` | Confirmed by repository evidence |
| REQ-002 | Required Changes | `scripts/agent/context_budget_gate.py` | 1 | AC-1, AC-2 | `tests/agent/test_llm_turn_runner.py`, `tests/agent/test_context_budget.py` | Confirmed by repository evidence |

<!-- tools/generate_workitem.py implementation-procedure-pass timestamp: 20261224-121526 -->
