## Goal
- Modify: add `_HttpHealthStatus`, return it from the three paths, interpret every body, pass the result into `McpProbeResult` and remove the local import and reason value. Reason: It returns the tuple.

## Scope
**Release unit**: named result
- One file: `scripts/agent/services/mcp_status.py`.

## Assumptions
- Repository evidence (from the Plan): Ten-element return type, the _body_reason unpacking, `from agent.shared.health_models import McpHealthProbeResult` inside the method (checked in Step 2). Verified 20261223 against the current source: the ten-element tuple return, the _body_reason value and the method-local import all exist; this procedure removes all three.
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
`scripts/agent/services/mcp_status.py`
### Procedure
- Add the private frozen dataclass `_HttpHealthStatus` and return it from all paths of `_get_http_status_with_interpretation()`.
- Interpret every probed body and pass the object into `McpProbeResult`.
- Remove the local `McpHealthProbeResult` import and the unused reason value.
### Method
- Edit in place; locate code by symbol name, not by line number (earlier Plans may move lines).
- English comments and docstrings only; no unrelated refactoring.
### Details
- Fields: `availability, sandbox, restart_recommended, operator_action_required, parse_failure_reason, interpretation, probe_result`.
- Call `interpret_health_body()` for every probed body, including an empty one, inside the existing `try`; on exception `interpretation` stays `None`. The no-URL path keeps today's row values.
- Copy `self_reported_status`, `dependency_summary`, `details_summary` to the row only when the body is a non-empty dict.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/services/test_agent_mcp_status.py` passes (module level; run after all documents of this Plan are applied).
- `uv run ruff check scripts/ tests/` and `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools` report nothing.
- `PYTHONPATH=scripts uv run lint-imports` reports 0 broken contracts.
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`
- **Source issue**: issues/20261223-003818_mcpcallref010_mcp-status-result-tuple.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-020814_mcpcallref010_mcp-status-result-tuple.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-095034
- **Related target files**: `scripts/agent/services/mcp_status.py`
