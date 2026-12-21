## Goal
- Forward the optional deadline callable through the `MemoryServices.on_session_stop` facade and return the completion result (REQ-005), so the persister can tell a complete finalization from a partial one.

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `on_session_stop` method of `MemoryServices` in `scripts/agent/memory/services.py`; its test (the facade forwarding case) is in the row-4 document of this Plan.
- Plan: `plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md`, row 2.

## Assumptions
- Order: implement after the ingestion document of this Plan (`implementations/20261221-101805_01_scripts_agent_memory_ingestion.py.md`), whose `on_session_stop` gains the keyword and the result.
- The facade has one production caller, `persist_session_memories`; the new keyword is optional and the return value is new, so other callers and doubles are unaffected.
- No other Plan targets this file.

## Design decisions
- Keep the facade a thin forwarder: same positional parameters plus a keyword-only-compatible `deadline_spent`, and `return await self.ingestion.on_session_stop(...)`.

## Alternatives considered
N/A: thin forwarding change.

## Implementation
### Target file
`scripts/agent/memory/services.py`

### Procedure
1. Change the facade signature to `on_session_stop(self, session_id, history, turn_id=None, deadline_spent=None) -> bool`, importing `Callable` from `collections.abc` if it is not imported yet.
2. Change the body to `return await self.ingestion.on_session_stop(session_id, history, turn_id, deadline_spent)`.
3. Update the docstring to say it returns whether every extracted event was processed.

### Method
- Match the parameter name and type of `MemoryIngestionService.on_session_stop` exactly.

### Details
- No other method of the facade changes.

## Compatibility considerations
N/A: the new parameter is optional and existing three-argument calls behave as before.

## Security considerations
N/A: forwarding only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py -q` (facade forwarding case added by the row-4 document)
- `uv run ruff check scripts/agent/memory/services.py` and `uv run mypy scripts/agent/memory/services.py`

## Completion criteria
- The facade forwards the callable to the ingestion service and returns its result unchanged.

## Out of Scope
- The ingestion logic and the persister.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Forward the callable and return the result in the facade | Completed | 20261221-154301 | 20261221-154301 | Files: scripts/agent/memory/services.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-155338 | 20261221-155338 |  |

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
- **Requirement ID**: `REQ-005` (the facade forwards the callable and returns the result)
- **Source issue**: issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101805
- **Related target files**: `scripts/agent/memory/services.py`
