## Goal
- Modify `_format_health_interpretation()` to use `result.interpretation` first. Reason: It interprets a second time.

## Scope
**Release unit**: named result
- One file: `scripts/agent/commands/cmd_mcp.py`.

## Assumptions
- Repository evidence (from the Plan): `interp = interpret_health_body(result.body)` (checked in Step 2).
- An empty body yields `HealthInterpretation` with status `unknown`, the same object the formatter computes today, while `self_reported_status` on the row stays empty.

## Design decisions
- `_HttpHealthStatus` (new) (frozen dataclass, private): `availability`, `sandbox`, `restart_recommended`, `operator_action_required`, `parse_failure_reason`, `interpretation`, `probe_result`.
- The row's `self_reported_status`, `dependency_summary` and `details_summary` are copied from the interpretation only when the body is a non-empty dict, which keeps today's values.
- The formatter keeps the call inside its `try`: `interp = result.interpretation or interpret_health_body(result.body)`.
- `McpProbeResult.parse_failure_reason` (probe parse error) and `interpretation.parse_failure_reason` (contract violation) both stay.
- Consumer scan: rows built directly by tests rely on the default; no other caller of the private method outside the service test.
- Layering: `agent.services.models` imports `agent.shared.health_models`, which imports no service module.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/commands/cmd_mcp.py`
### Procedure
- In `_format_health_interpretation()`, use `result.interpretation` first.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Inside the existing `try`: `interp = result.interpretation or interpret_health_body(result.body)`.
- Output and redaction are unchanged.

### Companion test files
- `tests/agent/commands/test_cmd_mcp.py`
  - Procedure: Add a single-call count case (patch `interpret_health_body` in both modules) and compare formatter output with and without `interpretation` for an OK, contract-violating, empty and unreachable row; keep the error line when interpretation raises.
  - Validation: `uv run pytest tests/agent/commands/test_cmd_mcp.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
Redaction of displayed values (`_display_value`) is unchanged.

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/commands/test_cmd_mcp.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-2` (REQ-002): `interpret_health_body()` runs once per server per status call when it succeeds.
- `AC-3` (REQ-003): Output is identical for an OK body, a contract-violating body, an empty body and an unreachable server, and the error line still appears when interpretation raises.

## Out of Scope
- Probe concurrency and timeouts; the values of existing `McpProbeResult` fields; `interpret_health_body()`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — | Gate cleared by owner decision 20261223: blocking plan mcpcallref004 executed and archived on origin/master (23ac5565c) Implemented; module pytest+ruff+mypy+lint-imports+full gates pass (stale-ref fixed: _body_reason plain wording) |
| 2 | Add or update tests per Validation plan | Completed | — | — | Gate cleared by owner decision 20261223: blocking plan mcpcallref004 executed and archived on origin/master (23ac5565c) Implemented; module pytest+ruff+mypy+lint-imports+full gates pass (stale-ref fixed: _body_reason plain wording) |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — | Gate cleared by owner decision 20261223: blocking plan mcpcallref004 executed and archived on origin/master (23ac5565c) Implemented; module pytest+ruff+mypy+lint-imports+full gates pass (stale-ref fixed: _body_reason plain wording) |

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
- **Requirement ID**: `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-003818_mcpcallref010_mcp-status-result-tuple.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020814_mcpcallref010_mcp-status-result-tuple.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-095034
- **Related target files**: `scripts/agent/commands/cmd_mcp.py`, `tests/agent/commands/test_cmd_mcp.py`
