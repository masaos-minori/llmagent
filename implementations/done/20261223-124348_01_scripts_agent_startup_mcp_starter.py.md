## Goal
- Modify the starter: delete the guard, the list, and the return value.

## Scope
**Release unit**: starter return value
- One file: `scripts/agent/startup_mcp_starter.py`.

## Assumptions
- `StartupOrchestrator` is the only production caller of `start_servers`.

## Design decisions
- Path B: changes the return type of a public method.
- The `proc is not None` check stays, because it decides the stagger timestamp.
- Consumer scan (`rg`): the return value and list are read only by tests.

## Alternatives considered
N/A: decided in the Plan

## Implementation
### Target file
`scripts/agent/startup_mcp_starter.py`
### Procedure
- Remove them and the unused import (`REQ-001`, `REQ-002`, `REQ-004`; `scripts/agent/startup_mcp_starter.py`).
- Hand off deployment to `skills/deploy/SKILL.md` after commit and push; deploying is the user's decision (`REQ-004`; `scripts/agent/startup_mcp_starter.py`).
### Method
- Both are dead.
### Details
- Both are dead.
- `REQ-001`: `_require_mcp_services` and its two calls are removed, with the two tests that exercise it.
- `REQ-002`: `start_servers` returns `None` and `_spawned_subprocesses` is removed.
- `REQ-004`: Start order, stagger, retry, and interruption behavior are unchanged.

### Companion test files
- `tests/agent/test_startup_mcp_lifecycle.py`
  - Procedure: Modify: delete the two guard tests and rewrite the assertions on the return value and list.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_lifecycle.py` passes.
- `tests/agent/test_startup_mcp_starter.py`
  - Procedure: Modify the real-router case to drop the return value assertion.
  - Validation: `uv run pytest tests/agent/test_startup_mcp_starter.py` passes.

## Compatibility considerations
N/A: no public interface change

## Security considerations
N/A: no new input or privilege

## Rollback considerations
N/A: revert the commit

## Validation plan
- `uv run pytest tests/agent/test_startup_mcp_lifecycle.py tests/agent/test_startup_mcp_starter.py tests/agent/test_startup_rollback.py`
- `uv run ruff check scripts/ tests/`; `uv run mypy --no-namespace-packages scripts/ tests/eventbus tools`
- `PYTHONPATH=scripts uv run lint-imports`
- `rules/toolchain.md` section 7
- `uv run python tools/run_validation_gates.py`

## Completion criteria
- `AC-1` (`REQ-001`): `rg` finds no `_require_mcp_services`.
- `AC-2` (`REQ-002`, `REQ-003`, `REQ-004`): Starter, lifecycle-startup, and rollback tests pass, with retry cases asserting the number of lifecycle start calls.

## Out of Scope
- Start order, stagger, retry, interruption, and health verification.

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
- **Requirement ID**: `REQ-001`, `REQ-002`, `REQ-004`
- **Source issue**: issues/20261223-002429_startref009_mcp-starter-dead-guards.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-013759_startref009_mcp-starter-dead-guards.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-124348
- **Related target files**: `scripts/agent/startup_mcp_starter.py`, `tests/agent/test_startup_mcp_lifecycle.py`, `tests/agent/test_startup_mcp_starter.py`
