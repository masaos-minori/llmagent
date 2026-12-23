## Goal
The monitoring page lists the `budget_reason` kind (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`.
- Out of scope: Other kinds.

## Assumptions
- The gate extraction (replref005) and the runner refactor (replref004) are implemented, so `scripts/agent/context_budget_gate.py` exists and holds the only enforcement point `check_final_payload_budget`.
- The Owner decision (wire the writer) is recorded in the Plan Design; tokenizer-failure and unresolved-window raises have no evaluation result and write no row.

## Design decisions
- Wire the existing writer at the enforcement point; delete the unread constructor parameter.

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected alternative.

## Implementation
### Target file
`docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`

### Procedure
Add a `budget_reason` row to the Diagnostic Kinds table.

### Method
Edit the document.

### Details
Row: kind `budget_reason`, source `scripts/agent/context_budget_gate.py::check_final_payload_budget`, content: the refusal reason code, per-category token counts, and the tokens reduced by each stage, for turns the context budget refused. Keep the table column format.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-5`: the table has a `budget_reason` row naming the gate module and the doc gates pass.

## Out of Scope
- Other kinds.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-123716 | 20261223-123716 | Implemented; gates and tests/agent pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-123716 | 20261223-123716 | Implemented; gates and tests/agent pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-123716 | 20261223-123716 | Implemented; gates and tests/agent pass |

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
- **Source issue**: issues/20261223-003107_sessref008_diagnostic-store-unwired-budget.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015439_sessref008_diagnostic-store-unwired-budget.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123447
- **Related target files**: `docs/23_agent/agent_10_05_operations-and-observability-monitoring.md`
