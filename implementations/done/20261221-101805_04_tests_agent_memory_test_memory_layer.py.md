## Goal
- Pin the batch-scoped dedup behavior and the deadline stop in `tests/agent/memory/test_memory_layer.py`: one `iter_events` walk per batch (REQ-001), unchanged dedup results including intra-batch matches and first-match order (REQ-002), the deadline stop and return values (REQ-003), and the facade forwarding (REQ-005).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: new and adjusted test cases in `tests/agent/memory/test_memory_layer.py` only.
- Plan: `plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md`, row 4. This file is named in the `Related Tests` of two code rows (ingestion and services), so it is not a companion and has its own document.

## Assumptions
- Order: implement after the ingestion and facade documents of this Plan (`implementations/20261221-101805_01_scripts_agent_memory_ingestion.py.md` and `implementations/20261221-101805_02_scripts_agent_memory_services.py.md`); the cases exercise their new behavior.
- Compatible overlap: the memrev002 procedure for this module (`implementations/20261221-101300_02_scripts_agent_memory_ingestion.py.md`) adds type-aware dedup cases in `TestCanonicalPipeline`; apply it first and keep its cases green. This document adds separate cases.
- The existing single-event dedup tests assert `iter_events.assert_called_once_with("repo", "main")` per event; because `_find_exact_hash_duplicate(event)` keeps its one-argument form, they stay valid unchanged.

## Design decisions
- Use the file's `_make_ingestion_svc` helper and an `iter_events` double with a `MagicMock` side effect so walks can be counted.
- Drive the batch through `on_session_stop` with `patch("agent.memory.ingestion.extract_memories", ...)` returning prepared events, so the number of events is controlled.

## Alternatives considered
N/A: test additions.

## Implementation
### Target file
`tests/agent/memory/test_memory_layer.py`

### Procedure
1. In `TestOnSessionStop`, add a case with three extracted events of different content: assert `mock_store.iter_events` was called once, and with no extracted events that it was not called.
2. Add an intra-batch case: two extracted events with the same type and normalized content: assert `save_event` is called once and `increment_recurrence` once for the second event.
3. Add a first-match case: the stored candidates contain two matches; assert the earlier one in `iter_events` order is incremented, before and after the batch index is used.
4. Add a deadline case: a `deadline_spent` callable that returns `False` for the first event and `True` afterwards: assert only the first event is processed and `on_session_stop` returns `False`; with a never-true callable and with `None`, assert it returns `True`.
5. In `TestMemoryServicesFacade`, add a case asserting `MemoryServices.on_session_stop` forwards the callable to the ingestion double and returns its result.

### Method
- Name each case after the behavior (for example `test_one_scan_for_a_batch` (new)); keep helpers local to the module.

### Details
- Keep the existing tests unchanged except where an assertion must follow the new signature.

## Compatibility considerations
N/A: test-only.

## Security considerations
N/A: test-only.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_layer.py -q`
- `uv run ruff check tests/agent/memory/test_memory_layer.py`

## Completion criteria
- The new cases pass, and they fail when the walk count, the intra-batch match, the deadline stop, or the forwarding regresses.

## Out of Scope
- Production code and the persister tests (the row-3 document's companion).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the scan-count, intra-batch, first-match, deadline, and facade cases | Completed | 20261221-154333 | 20261221-154406 | Files: tests/agent/memory/test_memory_layer.py (facade assertion follows the new 4-arg signature) |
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
- **Requirement ID**: `REQ-001` (one walk), `REQ-002` (results unchanged), `REQ-003` (deadline stop), `REQ-005` (facade forwarding)
- **Source issue**: issues/20261221-022835_memrev004_dedup-full-scan-shutdown.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094458_memrev004_dedup-full-scan-shutdown.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101805
- **Related target files**: `tests/agent/memory/test_memory_layer.py`
