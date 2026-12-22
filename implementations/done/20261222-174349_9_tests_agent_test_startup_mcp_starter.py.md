## Goal
Give the fake HTTP manager in the starter tests a synchronous `iter_records` over its `_records` dict (REQ-002).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- `fake_http_mgr = AsyncMock()` carries `_records` only; `start_http_subprocess` now reads `iter_records()`.

## Design decisions
- `fake_http_mgr.iter_records = MagicMock(side_effect=lambda: iter(fake_http_mgr._records.items()))` after `_records = {}`, so the `_start` side effect that fills `_records` keeps working.

## Alternatives considered
- Replace the fake with a real manager: rejected, heavier.

## Implementation
### Target file
`tests/agent/test_startup_mcp_starter.py`

### Procedure
- Add the `iter_records` double at the fake's construction (near `fake_http_mgr._records = {}`).

### Method
- Locate by `fake_http_mgr._records = {}`; confirm `MagicMock` is imported.

### Details
- No assertion changes.

## Compatibility considerations
N/A: no behavior change; tests only.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- The starter retry tests pass unchanged in assertions.

## Out of Scope
- Test assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `iter_records` double to the fake HTTP manager | Completed | 20261222-1825 | 20261222-1825 | |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-1825 | 20261222-1825 | |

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
- **Requirement ID**: `REQ-002`
- **Source issue**: issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174349
- **Related target files**: `tests/agent/test_startup_mcp_starter.py`
