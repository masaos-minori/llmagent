## Goal
Adapt the router test doubles to the public accessors: expose `iter_records` on the mocked HTTP manager and inject `cleanup_server_resources` (REQ-002; REQ-003).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- `_make_router` builds `_http_mgr = AsyncMock()` with a `_records = {}` dict; after REQ-002 `start_http_subprocess` calls `iter_records()`, which an `AsyncMock` returns as a coroutine, so the double must provide a synchronous `iter_records`.

## Design decisions
- Set `mock_mgr.iter_records = MagicMock(side_effect=lambda: iter(mock_mgr._records.items()))` next to `_records = {}`, so tests that fill `_records` still work.
- Rename the injected cleanup attribute in `TestRouterCleanupDelegation`.

## Alternatives considered
- Patch `iter_records` per test: rejected, more edits.

## Implementation
### Target file
`tests/agent/test_agent_factory.py`

### Procedure
- In both `_make_router`-style helpers (the two `_http_mgr = ` assignments) add the `iter_records` MagicMock over `_records`.
- `subprocess_mgr._http_mgr._cleanup_server_resources = cleanup` becomes `subprocess_mgr._http_mgr.cleanup_server_resources = cleanup`.

### Method
- Locate by `_records = {}` and the injection line; the parametrized `test_shutdown_all_declares_an_optional_budget` over `_SubprocessLifecycleManager` stays valid because `shutdown_all` remains.

### Details
- `MagicMock` is already imported in the module.

## Compatibility considerations
N/A: no behavior change; tests only.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- The `start_http_subprocess` and cleanup delegation tests pass unchanged in assertions.

## Out of Scope
- Test assertions.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `iter_records` double to the mocked HTTP manager helpers | Completed | 20261222-1825 | 20261222-1825 | |
| 2 | Rename the injected cleanup attribute | Completed | 20261222-1825 | 20261222-1825 | |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261222-1825 | 20261222-1825 | |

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
- **Source issue**: issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174349
- **Related target files**: `tests/agent/test_agent_factory.py`
