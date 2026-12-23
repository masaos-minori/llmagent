## Goal
The factory no longer passes the removed argument (REQ-001).

## Scope
**Release unit**: facade-signature
- In scope: `scripts/agent/factory.py`.
- Out of scope: Other functions of the module.

## Assumptions
- memref002 is implemented: the facade test construction that passed `db_config=MagicMock()` in `tests/agent/memory/test_injection.py` was deleted with the facade forwarding test, so only the two constructions of `tests/agent/memory/test_memory_layer.py` remain.
- The `Memory layer disabled` row of the mode table in `agent_11_01` stays: it describes a system mode, and only the `/stats` label claim is wrong (the `/stats` memory line is absent without a layer, `memrev005` `REQ-003`).

## Design decisions
- Make the embedding client required and delete the unused switch and stored configuration.

## Alternatives considered
N/A: the Plan Design has no alternative.

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
Delete the `db_config=ctx.cfg.db,` argument of the `MemoryServices(...)` call only.

### Method
Edit the file.

### Details
The `ctx.cfg.memory.use_memory_layer` check that returns `None` stays; other `db_config` arguments in the function stay.

## Compatibility considerations
Behavior is unchanged for every production call.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py tests/agent/commands/test_agent_cmd_config.py -q -p no:randomly`: pass.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`: the facade construction passes no `db_config`.

## Out of Scope
- Other functions of the module.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153816 | 20261223-153816 | Implemented; tests pass |
| 2 | Run the targeted tests and the checkers per Validation plan | Completed | 20261223-153816 | 20261223-153816 | Implemented; tests pass |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153816 | 20261223-153816 | Implemented; tests pass |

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
- **Requirement ID**: REQ-001
- **Source issue**: issues/20261223-003118_memref004_memory-facade-unused-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015131_memref004_memory-facade-unused-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-153458
- **Related target files**: `scripts/agent/factory.py`
