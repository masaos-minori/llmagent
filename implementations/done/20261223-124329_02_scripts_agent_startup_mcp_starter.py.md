## Goal
- Modify the starter to import the router predicate and delete its copy and unused imports.

## Scope
**Release unit**: N/A: not part of a release unit
- One file: `scripts/agent/startup_mcp_starter.py`.

## Assumptions
- Using the predicate in `restart` cannot change behavior for a real config, because `TransportType` has one member.
- The overlaps with the other lifecycle-router Plan (startref003) are compatible.

## Design decisions
- Path B: adds a public function.
- Option chosen: public function in the router. A property on `McpServerConfig` would touch the shared config model for two agent callers; importing a private name across modules is avoided.
- Consumer scan (`rg`): no test or document references either helper.
- Import direction: the starter already depends on the router, so no new layer edge.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`
### Procedure
- Replace the copy (`REQ-002`, `REQ-003`; `scripts/agent/startup_mcp_starter.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-003`; `scripts/agent/startup_mcp_starter.py`).
### Method
- It duplicates the rule.
### Details
- It duplicates the rule.
- `REQ-002`: The starter imports and uses it and defines no predicate of its own.
- `REQ-003`: Behavior is unchanged, including the `restart` warning for a server that is not a subprocess server.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_mcp_lifecycle.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`, `REQ-002`): Exactly one definition of the predicate exists, and `rg` finds no `_is_subprocess_http`.
- `AC-2` (`REQ-003`): Starter and router tests pass unchanged.

## Out of Scope
- Startup modes, transports, and `shared/mcp_config.py`.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | — | — |  |
| 2 | Add or update tests per Validation plan | Completed | — | — |  |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | — | — |  |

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
- **Source issue**: issues/20261223-002428_startref008_subprocess-predicate-duplication.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013754_startref008_subprocess-predicate-duplication.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124329
- **Related target files**: `scripts/agent/startup_mcp_starter.py`
