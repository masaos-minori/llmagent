## Goal
Remove the manager-direct `ensure_ready` and `get_transport_state` tests of `_SubprocessLifecycleManager` and switch the cleanup pins to the public name (REQ-005).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- Router coverage of the same flow already exists (`TestEnsureReady`, `TestEnsureReadySubprocess`, `TestCooldownCharacterization`, `TestRouterShutdownSuppression`); the router-level `ensure_ready` and `get_transport_state` tests stay untouched.
- Only tests that construct `_SubprocessLifecycleManager` and call `ensure_ready` or `get_transport_state` on it are deleted.

## Design decisions
- Delete the five `test_ensure_ready_*` methods of `TestSubprocessManagerGuardAndDelegation` and `test_get_transport_state_returns_unknown`; keep the rest of that class.
- Replace `mgr._cleanup_server_resources(` with `mgr.cleanup_server_resources(` in the cleanup tests, and the injected attribute in `test_cleanup_server_resources_delegates`.

## Alternatives considered
- Keep the manager-direct tests by calling the router instead: rejected, duplicate of existing router coverage.

## Implementation
### Target file
`tests/agent/test_lifecycle.py`

### Procedure
- In `TestSubprocessManagerGuardAndDelegation` delete `test_ensure_ready_ignores_non_subprocess_server`, `test_ensure_ready_ignores_unknown_server_key`, `test_ensure_ready_starts_when_os_not_alive`, `test_ensure_ready_restarts_when_os_alive_but_app_unhealthy`, `test_ensure_ready_does_nothing_when_os_alive_and_app_healthy`, and `test_get_transport_state_returns_unknown`.
- Rename the cleanup pins (`mgr._cleanup_server_resources("srv")` at four sites and the `_http_mgr._cleanup_server_resources = cleanup` injection).

### Method
- Identify each test by name; confirm each deleted test constructs `_SubprocessLifecycleManager` before deleting (`mgr = _SubprocessLifecycleManager(`).

### Details
- After deletion ruff must report no unused helper or import; remove any that became unused.

## Compatibility considerations
N/A: no behavior change; tests only.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- No test calls `ensure_ready` or `get_transport_state` on `_SubprocessLifecycleManager`; `rg "_cleanup_server_resources" tests/agent/test_lifecycle.py` is empty; router tests unchanged.

## Out of Scope
- Router-level tests.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Delete the manager-direct `ensure_ready` and `get_transport_state` tests | Completed | 20261222-1825 | 20261222-1825 | |
| 2 | Switch the cleanup pins to the public name | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Requirement ID**: `REQ-005`
- **Source issue**: issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174349
- **Related target files**: `tests/agent/test_lifecycle.py`
