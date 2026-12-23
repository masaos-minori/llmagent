## Goal
The module docstring names the real raiser of the exception (REQ-002, REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `scripts/agent/turn_result.py`.
- Out of scope: Class bodies and the budget constants.

## Assumptions
- The dropped `agent.services.context_view` relationship and the missing import-direction note are decided in the Plan Assumptions (owner-level choices adopted under the owner's standing instruction).
- The generated API reference copies only the first docstring line, which does not change.

## Design decisions
- Keep the true statements, replace only the false clause, and carry the supporting command next to the relationship claim.

## Alternatives considered
Rejected: enumerating the importers in the docstring, because the list drifts when an importer is added.

## Implementation
### Target file
`scripts/agent/turn_result.py`

### Procedure
Rewrite the second paragraph of the module docstring.

### Method
Edit the file.

### Details
Replace `Also owns the context-budget domain exception, the contract shared by llm_turn_runner.py and orchestrator.py.` by: `Also owns the context-budget domain exception: agent.context_budget_gate raises it, agent.llm_turn_executor maps it to a turn outcome, and TurnResult.exception carries it.` The aggregate-only sentence after it and the first paragraph (the `TurnResult` and circular-dependency sentence) are unchanged; no import-direction rationale is added.

## Compatibility considerations
Docstring only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docstrings.py`: no new violation.
- `uv run python tools/generate_reference_table.py --check --type agent`: no drift.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: the gate is named as the raiser and the first line is unchanged.

## Out of Scope
- Class bodies and the budget constants.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-171150 | 20261223-171150 | Implemented; verified |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-171150 | 20261223-171150 | Implemented; verified |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-171150 | 20261223-171150 | Implemented; verified |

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
- **Requirement ID**: REQ-002, REQ-003
- **Source issue**: issues/20261223-121941_replref007_context-budget-import-claim.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-165533_replref007_context-budget-import-claim.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-170509
- **Related target files**: `scripts/agent/turn_result.py`
