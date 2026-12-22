## Goal
Patch the public `cleanup_server_resources` instead of the removed private name at the 13 `patch.object` sites (REQ-003).

## Scope
**Release unit**: cleanup-accessor rename

## Assumptions
- `patch.object` on a missing attribute raises `AttributeError`, so these sites fail until updated (adversarial finding, Plan amendment).

## Design decisions
- Mechanical rename of the patched attribute name, keeping `return_value` as is.

## Alternatives considered
- None.

## Implementation
### Target file
`tests/agent/test_http_lifecycle_health_check.py`

### Procedure
- Replace `patch.object(mgr, "_cleanup_server_resources", ...)` with `patch.object(mgr, "cleanup_server_resources", ...)` at every site.

### Method
- `rg -c "_cleanup_server_resources" tests/agent/test_http_lifecycle_health_check.py` must be empty afterwards (13 sites at pass time).

### Details
- One replace-all is acceptable because the string is distinct in this file.

## Compatibility considerations
N/A: no behavior change; tests only.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- The module passes without behavior assertion changes.

## Out of Scope
- Test logic.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Rename the patched attribute at the 13 sites | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Related target files**: `tests/agent/test_http_lifecycle_health_check.py`
