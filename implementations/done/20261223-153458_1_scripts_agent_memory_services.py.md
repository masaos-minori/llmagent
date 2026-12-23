## Goal
`MemoryServices` takes no unused option and requires the embedding client (REQ-001, REQ-002).

## Scope
**Release unit**: facade-signature
- In scope: `scripts/agent/memory/services.py`.
- Out of scope: `/stats` output and the `hybrid` / `fts-only` / `degraded` labels.

## Assumptions
- memref002 is implemented: the facade test construction that passed `db_config=MagicMock()` in `tests/agent/memory/test_injection.py` was deleted with the facade forwarding test, so only the two constructions of `tests/agent/memory/test_memory_layer.py` remain.
- The `Memory layer disabled` row of the mode table in `agent_11_01` stays: it describes a system mode, and only the `/stats` label claim is wrong (the `/stats` memory line is absent without a layer, `memrev005` `REQ-003`).

## Design decisions
- Make the embedding client required and delete the unused switch and stored configuration.

## Alternatives considered
N/A: the Plan Design has no alternative.

## Implementation
### Target file
`scripts/agent/memory/services.py`

### Procedure
Delete the `use_memory_layer` and `db_config` arguments, their attributes, the `getattr` fallback, the `disabled` branch, and the `DbConfig` import; make `embedding_client` required and remove the `None` checks that follow from the optional type.

### Method
Edit the file.

### Details
- Signature: `__init__(self, injection, ingestion, store, retriever, embedding_client: EmbeddingClient)`.
- `get_activation_mode` docstring: `'fts-only' / 'degraded' / 'hybrid'`; the body starts at `embed_status = self.embedding_client.get_status()`.
- Remove `embed_client is None` branches in `get_activation_mode` and, if present, in `get_counters`.
- `rg -n "use_memory_layer|_db_config|getattr" scripts/agent/memory/services.py` returns nothing.

### Companion test files
- `tests/agent/memory/test_memory_layer.py`
  - Procedure: In `_make_services` pass `embedding_client=MagicMock(spec=EmbeddingClient)` and no `db_config`; in the counters helper that already passes `embedding_client=embed`, drop `db_config`. Remove or adapt cases that construct the facade without a client.
  - Validation: `uv run pytest tests/agent/memory/test_memory_layer.py -q -p no:randomly`: pass.
- `tests/agent/memory/test_injection.py`
  - Procedure: No edit is expected: the only `MemoryServices(...)` construction of this module was deleted with the facade forwarding test by the trimming-stage change. Confirm with `rg -n "MemoryServices" tests/agent/memory/test_injection.py` and edit only if a construction remains.
  - Validation: `uv run pytest tests/agent/memory/test_injection.py -q -p no:randomly`: pass.

## Compatibility considerations
Every production construction passes an embedding client, so the returned modes are unchanged.

## Security considerations
N/A: no secrets, no new input channel.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory tests/agent/test_agent_factory.py tests/agent/commands/test_agent_cmd_config.py -q -p no:randomly`: pass.
- `uv run mypy scripts/agent/memory/services.py scripts/agent/factory.py`: no issue.
- `uv run python tools/run_validation_gates.py`: no Fail.

## Completion criteria
- `AC-1`, `AC-2`: the removed names are gone and the modes `fts-only`, `degraded`, `hybrid` are unchanged.

## Out of Scope
- `/stats` output and the `hybrid` / `fts-only` / `degraded` labels.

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
- **Requirement ID**: REQ-001, REQ-002
- **Source issue**: issues/20261223-003118_memref004_memory-facade-unused-surface.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261223-015131_memref004_memory-facade-unused-surface.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261223-153458
- **Related target files**: `scripts/agent/memory/services.py`, `tests/agent/memory/test_memory_layer.py`, `tests/agent/memory/test_injection.py`
