## Goal
Promote `HttpServerLifecycleManager._cleanup_server_resources` to the public `cleanup_server_resources(server_key) -> str` with identical behavior (REQ-003).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- Behavior-identical rename: the public void `cleanup_server_key` keeps its role and is not merged (Plan Out-of-Scope).
- The tests patch the method by name on instances (13 sites in `tests/agent/test_http_lifecycle_health_check.py`, `test_lifecycle.py`, `test_agent_factory.py`), so the rename and those test edits belong in one pass.

## Design decisions
- Rename the `def` and update the one internal call in the restart path; give the docstring a short public-contract sentence (returns the stderr tail).

## Alternatives considered
- Keep the private name as an alias: rejected, it keeps the reach-through possible and doubles the patch targets.

## Implementation
### Target file
`scripts/agent/http_lifecycle.py`

### Procedure
- Rename `def _cleanup_server_resources(self, server_key: str) -> str` to `def cleanup_server_resources(...)`.
- Update `self._cleanup_server_resources(server_key)` in the restart path to the public name.

### Method
- Locate by text; `rg "_cleanup_server_resources" scripts tests` must be empty after procedures 1, 2, 3 and the test rows are applied.

### Details
- Do not change `cleanup_server_key` (public void) or the method body.

## Compatibility considerations
N/A: no behavior change; the method gains a public name; behavior identical.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- `rg "_cleanup_server_resources" scripts` returns nothing; `iter_records` unchanged.

## Out of Scope
- `cleanup_server_key`, record structure, and process termination logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename `_cleanup_server_resources` to `cleanup_server_resources` and update the internal call | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Related target files**: `scripts/agent/http_lifecycle.py`
