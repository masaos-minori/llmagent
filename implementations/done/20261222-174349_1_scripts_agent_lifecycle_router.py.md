## Goal
Reduce `_SubprocessLifecycleManager` to its collaborator role: delete the duplicate `ensure_ready` and the constant-`UNKNOWN` `get_transport_state`, drop the `LifecycleManagerProtocol` base, read the started record through `iter_records`, and delegate cleanup to the public `cleanup_server_resources` (REQ-001; REQ-002; REQ-003; REQ-004 for the docstrings).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- Work order: procedure 2 (public rename) runs first, then 3 and 1, then the docstring rows 4 and 5, then the test rows 6-9; the test rows 7-9 may be applied together with their production row, but the targeted pytest run is only meaningful once all rows are done.
- Only the router's `ensure_ready` is called in production (`scripts/shared/tool_transport_invoker.py`), and the router never calls the subprocess manager's `ensure_ready` or `get_transport_state` (rg, Step 3a).
- `_SubprocessLifecycleManager.shutdown_all` keeps its signature (the factory test pins its `budget` parameter); the Protocol class itself stays in `lifecycle_protocol.py` and `_ServerLifecycleRouter` keeps it.

## Design decisions
- `start_http_subprocess` finds the record with `next((rec for key, rec in self._http_mgr.iter_records() if key == server_key), None)`; the returned `Popen` value is identical to the former `_records.get` lookup.
- If `LifecycleManagerProtocol` is still used elsewhere in the module (the router base), keep the import; remove it only if it becomes unused.

## Alternatives considered
- Keep `ensure_ready` and `get_transport_state` as protocol delegates on the subprocess manager: rejected, they are the drift surface the Issue names.

## Implementation
### Target file
`scripts/agent/lifecycle_router.py`

### Procedure
- Delete `async def ensure_ready` and `def get_transport_state` from `_SubprocessLifecycleManager`.
- Change `class _SubprocessLifecycleManager(LifecycleManagerProtocol):` to `class _SubprocessLifecycleManager:` and rewrite its docstring to describe only the collaborator role (start/restart/shutdown/verify operations for `HttpServerLifecycleManager`).
- In `start_http_subprocess` replace `self._http_mgr._records.get(server_key)` with the `iter_records` lookup.
- In `cleanup_server_resources` call `self._http_mgr.cleanup_server_resources(server_key)`.
- Update the module docstring: the line `Both implement LifecycleManagerProtocol.` becomes a router-only statement.

### Method
- Locate each block by its text, not by line number (`:93`, `:128-130`, `:140`, `:145` at pass time); run `rg "_records|_cleanup_server_resources|ensure_ready" scripts/agent/lifecycle_router.py` afterwards.

### Details
- After the edit `rg "_http_mgr\._" scripts/agent/lifecycle_router.py` returns nothing, and `LifecycleState` and the other imports stay used (ruff reports unused imports).

## Compatibility considerations
N/A: no behavior change; the router's public surface is unchanged; the subprocess manager is module-private.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- `_SubprocessLifecycleManager` has no `ensure_ready`, `get_transport_state`, or protocol base; no private `_http_mgr._` access remains in the file; router tests pass without edit (AC for REQ-001 to REQ-004).

## Out of Scope
- The router's cooldown, suppression, and transition-recording behavior; `_http_mgr` record structure; startup-path HTTP lifecycle modules.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Narrow `_SubprocessLifecycleManager` in `lifecycle_router.py` (delete the two methods, drop the base, update docstrings) | Completed | 20261222-1825 | 20261222-1825 | |
| 2 | Switch the record lookup to `iter_records` and the cleanup delegation to the public name | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-003`, `REQ-004`
- **Source issue**: issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174349
- **Related target files**: `scripts/agent/lifecycle_router.py`
