## Goal
- The `context_budget` module docstring names the gate module as the enforcement point (REQ-005 docstrings and the generated reference name the new enforcement point).

## Scope
**Release unit**: gate-move
- In-Scope: the module docstring sentence that names `agent.llm_turn_runner` as the enforcement point.
- Out-of-Scope: every other line of the module; the gate module itself (document `20261223-093839_01_scripts_agent_context_budget_gate.py.md`).

## Assumptions
- The data-only rules in this module stay unchanged (Plan Out-of-Scope); only the pointer sentence moves.

## Design decisions
- Keep the sentence structure; replace only the named module (REQ-005).

## Alternatives considered
- N/A: fixed by the frozen Plan scope.

## Implementation
### Target file
`scripts/agent/context_budget.py`

### Procedure
1. In the module docstring, replace the parenthetical naming agent.llm_turn_runner as the enforcement point with the new gate module name agent.context_budget_gate.

### Method
- Docstring text edit; no code change.

### Details
- Land with documents 01 and 02 in the same commit so the docstring never points at a module that no longer enforces.

## Compatibility considerations
- N/A: docstring text only.

## Security considerations
- N/A: docstring text only.

## Rollback considerations
- N/A: revert the commit.

## Validation plan
- `uv run python tools/run_validation_gates.py` (docstring checker baselines are covered by document 05 of the replref003 procedure set only for its own rows)

## Completion criteria
- The docstring names the gate module, not the runner, as the enforcement point (Plan AC-5).

## Out of Scope
- The budget rule functions in this module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Reword the enforcement-point sentence | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-123403 | 20261223-123403 | Implemented; gates and tests/agent pass |

### Blocker Log
| Step | Blocker Description | Resolved | Resolution Date |
|------|---------------------|----------|-----------------|
| — | — | — | — |

### Work Items Created
| Item ID | Related Step | Type | Status | Owner | Due Date |
|---------|--------------|------|--------|-------|----------|
| — | — | — | — | — | — |

## Traceability
- **Workflow phase**: plan-to-implementation-procedure
- **Requirement ID**: REQ-005
- **Source issue**: issues/20261223-002439_replref005_context-budget-gate-extraction.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015413_replref005_context-budget-gate-extraction.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-093839
- **Related target files**: `scripts/agent/context_budget.py`
