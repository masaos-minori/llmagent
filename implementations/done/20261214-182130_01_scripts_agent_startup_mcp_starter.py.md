## Goal
`REQ-001`, `REQ-002`, `REQ-003`: remove the duplicated required-service guards, the duplicated SUBPROCESS+HTTP condition and the inlined first health probe from `McpServerStarter`, with no observable behavior change.

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The startuprev001 Plan's procedures (the `StartupInterrupted` move) may or may not be implemented first; this document cites methods and statements, not line numbers, because that change shifts the lines of this file. Sequencing dependency: it should land first (Plan Scope); `tools/compute_plan_dependency_order.py` reports this Plan Ready because that Plan is archived.
- Overlap judgment (Plan Assumptions): sequencing dependency with startuprev001 and startuprev005 on this file; compatible overlap on the test file.
- Non-blocking caveat on REQ-004 (Plan T-002): the "first probe fails, retry fails -> fatal-prefixed error, two probes" outcome is already pinned by the existing `test_verify_health_liveness_only_503_retries_then_fails` (`route.call_count == 2`, `RuntimeError` matching `[fatal]`); the companion adds the distinct first-fail-then-retry-success case and the two log-message cases instead of a duplicate.
- Startup still aborts on persistent health failure (Plan Step 2 correction); the refactor must keep that.

## Design decisions
- Share a predicate `_is_subprocess_http` (new), not a pre-filtered list: `start_servers` checks the shutdown event for every configured server before testing the condition, so filtering first would drop that check for non-subprocess servers.
- Keep the two log texts byte-identical through a keyword flag `after_retry` (new) on `_verify_single_health`.

## Alternatives considered
N/A: the Plan's Design section records the rejected alternatives (pre-filtered list, merging the stage control flow).

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`

### Procedure
Edit `McpServerStarter.start_servers`, `McpServerStarter.verify_health` and `McpServerStarter._verify_single_health`, and add two small helpers, all in `scripts/agent/startup_mcp_starter.py`. Before editing, run the existing tests once to record the baseline outcome.

### Method
1. Add the module-level function `_is_subprocess_http(cfg: McpServerConfig) -> bool` (new) returning `cfg.startup_mode == StartupMode.SUBPROCESS and cfg.transport == TransportType.HTTP`.
2. Add the method `McpServerStarter._require_mcp_services` (new) that raises `RuntimeError("tools service not initialized")` when `self._ctx.services_required.tools is None`, then `RuntimeError("lifecycle service not initialized")` when `lifecycle is None`, in that order, with the same texts as today.
3. `start_servers`: replace the two guard `if` statements with `self._require_mcp_services()`; replace the inline condition `cfg.startup_mode == StartupMode.SUBPROCESS and cfg.transport == TransportType.HTTP` with `_is_subprocess_http(cfg)`. Keep the per-server shutdown check before it.
4. `verify_health`: replace the guards with `self._require_mcp_services()`; build `subprocess_servers` with `if _is_subprocess_http(cfg)` as the comprehension filter.
5. `_verify_single_health`: add keyword-only parameter `after_retry: bool = True`; log `"Post-startup health check passed for %r (after retry)"` when true and `"Post-startup health check passed for %r"` when false.
6. `verify_health`: replace the inline `httpx.AsyncClient` probe inside the `try` with `await self._verify_single_health(server_key, cfg, after_retry=False)`; keep `except Exception:  # noqa: BLE001` and the `retry_once_with_delay(...)` call (lambda still `self._verify_single_health(server_key, cfg)`, `skip_first_attempt=True`, `interrupt_msg`, `fatal_prefix`) unchanged. Keep the shutdown check before the probe.

### Details
- `get_effective_health_timeout`, `cfg.auth_headers()` and `_readiness_failure()` are used only inside `_verify_single_health` afterwards.
- Do not touch retry counts, `RETRY_DELAY_SEC`, stagger logic, or `_readiness_failure()`.
- Do not change the `StartupInterrupted` imports (startuprev001) or the `Logger` construction (startuprev005).

### Companion test files
- `tests/agent/test_startup_mcp_starter.py`
  - Procedure: Add `test_verify_health_first_attempt_pass_logs_plain_message` (new) (200 response for `/health`, patch `agent.startup_mcp_starter.logger`, assert an `info` call whose first argument is `"Post-startup health check passed for %r"` and none containing `(after retry)`); add `test_verify_health_first_fail_then_retry_pass_logs_after_retry` (new) (first `respx` response `httpx.ConnectError`, then 200; patch `RETRY_DELAY_SEC` to 0.01; assert no raise, `route.call_count == 2`, and the `(after retry)` message logged). Reuse `_verify_ctx()` and the `respx` pattern of the neighbouring tests. Run both against the unchanged file first: the first passes, the second passes (characterization), proving they pin current behavior.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`; two new nodes pass, existing nodes unchanged.

## Compatibility considerations
Private helpers only; the public `start_servers` and `verify_health` signatures, exception types, messages, retry timing and shutdown behavior are unchanged. `tests/agent/test_startup_mcp_lifecycle.py` sets the services to `None` and must pass unchanged.

## Security considerations
N/A: the bearer-token header still comes from `cfg.auth_headers()` in the single probe; no new input or secret handling.

## Rollback considerations
N/A: revert the commit.

## Validation plan
`uv run ruff check scripts/agent/startup_mcp_starter.py && uv run mypy --no-namespace-packages && uv run bandit -r scripts/agent/startup_mcp_starter.py -c pyproject.toml`; `uv run pytest tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`; `uv run radon cc scripts/agent/startup_mcp_starter.py -s` (not above baseline C 16 and C 11); scans: `rg -c "services_required.tools is None"` is 1, `rg -c "StartupMode.SUBPROCESS"` is 1, `httpx.AsyncClient` only inside `_verify_single_health`.

## Completion criteria
- The guard text exists in one method; the SUBPROCESS+HTTP condition appears once.
- `verify_health` contains no `httpx.AsyncClient`.
- Existing MCP startup and lifecycle tests pass unchanged; the two new tests pass.

## Out of Scope
The `StartupInterrupted` relocation (startuprev001), the log-path constant (startuprev005), retry or stagger changes, the `_readiness_failure` logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Record the baseline test outcome, then implement Method 1-6 in `scripts/agent/startup_mcp_starter.py` | Completed | 20261214-195104 | 20261214-195104 | Implemented; ruff, mypy, lint-imports, bandit clean; two new tests also pass on the old code; full suite 19678 passed; diff-cover 100%; radon start_servers C16->C13, verify_health C11->B7 |
| 2 | Add the two companion tests in `tests/agent/test_startup_mcp_starter.py` | Completed | 20261214-195104 | 20261214-195104 | REQ-004 |
| 3 | Run the validation sequence (`rules/toolchain.md`) and the scans | Completed | 20261214-195104 | 20261214-195104 |  |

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
- **Requirement ID**: `REQ-001` (guard helper), `REQ-002` (single condition), `REQ-003` (single probe), `REQ-004` (characterization tests)
- **Source issue**: issues/20261214-092809_startuprev003_dedup-mcpserverstarter-internals.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261214-174533_startuprev003_dedup-mcpserverstarter-internals.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261214-182130
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_starter.py`
