## Goal
Replace the false module-docstring claim `Both implement LifecycleManagerProtocol.` in `factory.py` with a router-only statement (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The wiring `lifecycle: LifecycleManagerProtocol = _ServerLifecycleRouter(` stays as is.

## Design decisions
- Docstring-only edit.

## Alternatives considered
- None.

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
- Rewrite the docstring lines describing the two lifecycle classes: the router implements `LifecycleManagerProtocol`; the subprocess manager is its collaborator.

### Method
- Locate by the quoted text (`Both implement LifecycleManagerProtocol.`).

### Details
- Docstring-only change; no code.

## Compatibility considerations
N/A: no behavior change; docstring only.

## Security considerations
N/A: no input, path, or trust boundary changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_http_lifecycle_health_check.py tests/agent/test_agent_factory.py tests/agent/test_startup_mcp_starter.py -q`; `uv run ruff check`, `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`, `PYTHONPATH=scripts uv run lint-imports`, `uv run python tools/run_validation_gates.py`; diff-cover per `rules/toolchain.md`.

## Completion criteria
- The docstring no longer says both classes implement the protocol.

## Out of Scope
- The wiring code.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the module docstring to the router-only claim | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Requirement ID**: `REQ-004`
- **Source issue**: issues/20261221-020059_flowrev003_divergent-subprocess-lifecycle.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-222726_flowrev003_divergent-subprocess-lifecycle.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261222-174349
- **Related target files**: `scripts/agent/factory.py`
