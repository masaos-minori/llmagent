## Goal
Replace the three private reach-throughs `manager._cleanup_server_resources(server_key)` in the health checker with the public `cleanup_server_resources` (REQ-003).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- Depends on procedure 2 having renamed the method.

## Design decisions
- Three mechanical call-site renames; no logic change.

## Alternatives considered
- Introduce a callable parameter instead: rejected, out of scope.

## Implementation
### Target file
`scripts/agent/http_lifecycle_health_checker.py`

### Procedure
- Change the three call sites (`:195`, `:238`, `:262` at pass time) to `manager.cleanup_server_resources(server_key)`.

### Method
- `rg "_cleanup_server_resources" scripts/agent/http_lifecycle_health_checker.py` must be empty afterwards.

### Details
- The mocked `manager` in `tests/agent/test_http_lifecycle_health_check.py` is patched by name; row 7 updates those patches.

## Compatibility considerations
N/A: no behavior change; call sites only.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- The checker calls only the public name.

## Out of Scope
- Health-check logic, masked stderr cap at `:202` (mcpcallrev002 out of scope).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Switch the three `_cleanup_server_resources` calls to the public name | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174349
- **Related target files**: `scripts/agent/http_lifecycle_health_checker.py`
