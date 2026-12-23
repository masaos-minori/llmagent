## Goal
The reference lists three printed labels and states the no-layer case (REQ-003).

## Scope
**Release unit**: N/A: not part of a release unit
- In scope: `docs/23_agent/agent_11_03_memory-module-reference.md`.
- Out of scope: Other bullets.

## Assumptions
- memref002 is implemented: the facade test construction that passed `db_config=MagicMock()` in `tests/agent/memory/test_injection.py` was deleted with the facade forwarding test, so only the two constructions of `tests/agent/memory/test_memory_layer.py` remain.
- The `Memory layer disabled` row of the mode table in `agent_11_01` stays: it describes a system mode, and only the `/stats` label claim is wrong (the `/stats` memory line is absent without a layer, `memrev005` `REQ-003`).

## Design decisions
- Make the embedding client required and delete the unused switch and stored configuration.

## Alternatives considered
N/A: the Plan Design has no alternative.

## Implementation
### Target file
`docs/23_agent/agent_11_03_memory-module-reference.md`

### Procedure
Rewrite the `/stats` bullet.

### Method
Edit the document.

### Details
Replace `(`hybrid`, `fts-only`, `degraded`, `disabled`)` by `(`hybrid`, `fts-only`, `degraded`)` and add `; without a memory layer `/stats` prints no memory line` after the counters sentence part; keep the rest of the bullet.

## Compatibility considerations
Documentation only.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run python tools/check_docs_quality.py`: no error.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-3`: no document says `/stats` prints `disabled`.

## Out of Scope
- Other bullets.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261223-153816 | 20261223-153816 | Implemented; tests pass |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261223-153816 | 20261223-153816 | Implemented; tests pass |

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
- **Requirement ID**: REQ-003
- **Source issue**: issues/20261223-003118_memref004_memory-facade-unused-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015131_memref004_memory-facade-unused-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-153458
- **Related target files**: `docs/23_agent/agent_11_03_memory-module-reference.md`
