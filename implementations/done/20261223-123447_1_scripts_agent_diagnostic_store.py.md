## Goal
`DiagnosticStore` has no `session_id` parameter or attribute (REQ-004).

## Scope
**Release unit**: store-signature
- In scope: `scripts/agent/diagnostic_store.py`.
- Out of scope: Encryption, retention, `fetch`, and the schema.

## Assumptions
- The gate extraction (replref005) and the runner refactor (replref004) are implemented, so `scripts/agent/context_budget_gate.py` exists and holds the only enforcement point `check_final_payload_budget`.
- The Owner decision (wire the writer) is recorded in the Plan Design; tokenizer-failure and unresolved-window raises have no evaluation result and write no row.

## Design decisions
- Wire the existing writer at the enforcement point; delete the unread constructor parameter.

## Alternatives considered
N/A: the Plan Design recorded the owner decision and the rejected alternative.

## Implementation
### Target file
`scripts/agent/diagnostic_store.py`

### Procedure
Delete the `session_id` constructor parameter, the attribute assignment, and the docstring sentences that mention it.

### Method
Edit the file.

### Details
- Signature becomes `__init__(self, diagnostics_cfg: DiagnosticsConfig, *, db_config: DbConfig)`.
- Remove `self.session_id = session_id` and the two docstring sentences about the optional session ID.
- `rg -n 'self.session_id' scripts/agent/diagnostic_store.py` returns nothing; production constructors pass no `session_id` (Plan consumer scan).

### Companion test files
- `tests/agent/test_regression_diagnostic_persist.py`
  - Procedure: Delete the `session_id=...` argument line from every `DiagnosticStore(` construction (five sites); keep the `save` and `fetch` calls unchanged.
  - Validation: `uv run pytest tests/agent/test_regression_diagnostic_persist.py -q -p no:randomly`: pass.

## Compatibility considerations
A caller passing `session_id` would fail with `TypeError`; none exists in `scripts/`.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run mypy scripts/agent/diagnostic_store.py`: no issue.
- `uv run pytest tests/agent/test_regression_diagnostic_persist.py tests/agent/test_diagnostic_store.py tests/agent/test_diagnostic_store_security.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-4`: `mypy` passes and the diagnostic store test modules pass.

## Out of Scope
- Encryption, retention, `fetch`, and the schema.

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
- **Requirement ID**: REQ-004
- **Source issue**: issues/20261223-003107_sessref008_diagnostic-store-unwired-budget.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015439_sessref008_diagnostic-store-unwired-budget.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-123447
- **Related target files**: `scripts/agent/diagnostic_store.py`, `tests/agent/test_regression_diagnostic_persist.py`
