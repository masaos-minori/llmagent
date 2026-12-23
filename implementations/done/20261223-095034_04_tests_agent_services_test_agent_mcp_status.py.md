## Goal
- Modify the two tuple unpackings to attributes and add the interpretation cases. Reason: They unpack the tuple.

## Scope
**Release unit**: named result
- One file: `tests/agent/services/test_agent_mcp_status.py`.

## Assumptions
- Repository evidence (from the Plan): Unpackings at lines 122 and 160 (checked in Step 3).
- An empty body yields `HealthInterpretation` with status `unknown`, the same object the formatter computes today, while `self_reported_status` on the row stays empty.

## Design decisions
- `_HttpHealthStatus` (frozen dataclass, private): `availability`, `sandbox`, `restart_recommended`, `operator_action_required`, `parse_failure_reason`, `interpretation`, `probe_result`.
- The row's `self_reported_status`, `dependency_summary` and `details_summary` are copied from the interpretation only when the body is a non-empty dict, which keeps today's values.
- The formatter keeps the call inside its `try`: `interp = result.interpretation or interpret_health_body(result.body)`.
- `McpProbeResult.parse_failure_reason` (probe parse error) and `interpretation.parse_failure_reason` (contract violation) both stay.
- Consumer scan: rows built directly by tests rely on the default; no other caller of the private method outside the service test.
- Layering: `agent.services.models` imports `agent.shared.health_models`, which imports no service module.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`tests/agent/services/test_agent_mcp_status.py`
### Procedure
- Replace the two tuple unpackings with attribute reads and add the interpretation cases.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- `interpretation` is filled for empty and non-empty bodies and is `None` when interpretation raises; the row fields stay empty for an empty body.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/services/test_agent_mcp_status.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check tests/` reports nothing.
- `uv run python tools/run_validation_gates.py` passes.

## Completion criteria
- `AC-1` (REQ-001): No tuple return above three elements remains in `mcp_status.py`.
- `AC-2` (REQ-002): `interpret_health_body()` runs once per server per status call when it succeeds.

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261223-003818_mcpcallref010_mcp-status-result-tuple.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020814_mcpcallref010_mcp-status-result-tuple.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-095034
- **Related target files**: `tests/agent/services/test_agent_mcp_status.py`
