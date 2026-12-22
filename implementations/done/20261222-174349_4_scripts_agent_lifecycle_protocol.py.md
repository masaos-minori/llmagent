## Goal
Make the `LifecycleManagerProtocol` docstrings name only `_ServerLifecycleRouter` as the implementation (REQ-004).

## Scope
**Release unit**: N/A: not part of a release unit

## Assumptions
- The Protocol stays the single contract definition; only the false implementation claim goes.

## Design decisions
- Edit the module docstring (`Implementations:` line) and the class docstring lines that name `_SubprocessLifecycleManager` as an implementation; mention that it is the router's subprocess collaborator.

## Alternatives considered
- Delete the Protocol: rejected, the router and `context.py` type against it.

## Implementation
### Target file
`scripts/agent/lifecycle_protocol.py`

### Procedure
- Module docstring: `Implementations: _ServerLifecycleRouter` only.
- Class docstring: drop `_SubprocessLifecycleManager ... is the subprocess operations implementation`; keep the `HttpServerLifecycleManager` delegation sentence, reworded as the router's collaborators.

### Method
- Locate by the quoted text, not by line.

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
- No docstring in the file claims `_SubprocessLifecycleManager` implements the protocol.

## Out of Scope
- The protocol methods themselves.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the module and class docstrings to the router-only implementation list | Completed | 20261222-1825 | 20261222-1825 | |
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
- **Related target files**: `scripts/agent/lifecycle_protocol.py`
