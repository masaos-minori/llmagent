## Goal

Pass the context tracker when constructing `MemoryIngestionService` so the memory gate can be reached (`REQ-007`, assembly wiring).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `MemoryIngestionService` construction reached from the lazy import at `scripts/agent/factory.py:248`.
- Out of scope: the service signature change (row 13); the other factory components.

## Assumptions
- The service keyword default (row 13) keeps every other construction site, including tests, unchanged.

## Design decisions

- Assembly is the single place the tracker is handed to the service (row 13's keyword default keeps every other construction site — including tests — unchanged).

## Alternatives considered
N/A: the approach is fixed by the Plan's Design section (Decisions D1 to D5), which records the rejected alternatives there.

## Implementation
### Target file
`scripts/agent/factory.py`

### Procedure
1. In the method that lazily imports `MemoryIngestionService` at `scripts/agent/factory.py:248`, pass `capacity=<context capacity attribute>.tracker` to its constructor.

### Method
Constructor keyword addition only, mirroring row 11's pass of the same tracker object.

### Details
N/A: one argument at one construction site; no ordering change in factory assembly.

## Compatibility considerations

`tests/agent/test_capacity_monitor.py` (row 18) proves factory-built services carry the wired tracker; other factory tests build services without capacity today and keep passing through the default.

## Security considerations
N/A: no new external input, secret, or network surface; a config value or in-process wiring only.

## Rollback considerations
N/A: revert the commit.

## Validation plan

- Phase gate: the factory-built memory service wiring test plus `uv run pytest tests/agent/memory/test_memory_layer.py -q`.

## Completion criteria

- The factory-built memory service persists through the tracker-backed `save_event` gate (`AC-2` for the memory path).

## Out of Scope

- Workflow-store assembly (row 16); monitor construction (row 10).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Pass the tracker at the service construction (`REQ-007`) | Completed | 2026-12-19 | 2026-12-19 | `capacity=ctx.capacity_monitor.tracker` added to the `MemoryIngestionService` construction in the lazy memory assembly |
| 2 | Add or update tests per Validation plan | N/A | — | — | wiring tests are row 18's document |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 2026-12-19 | 2026-12-19 | ruff/mypy clean; `tests/agent/memory/test_memory_layer.py` 45 passed; `tests/agent/test_agent_factory.py` 61 passed |
| 4 | Update documentation, if in scope per Compatibility/Out of scope | N/A | — | — | N/A |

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
- **Requirement ID**: `REQ-007` (factory hands the tracker to the memory service)
- **Source issue**: issues/20261219-110220_capthr001_apply-capacity-thresholds-activation.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261219-160356_capthr001_apply-capacity-thresholds-activation.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261219-180910
- **Related target files**: `scripts/agent/factory.py`
