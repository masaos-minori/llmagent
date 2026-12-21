## Goal
- Store the resolution state of an extracted event from its type at the single construction point (REQ-004: `resolution_state = resolved` for `EventType.RESOLUTION`, `unresolved` for every other extracted type), so the stored state matches what the event says. `_normalized_hash`, the candidate window, existing rows, and the near-duplicate path stay unchanged (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_make_event` in `scripts/agent/memory/extract.py` and its companion test file.
- Plan: `plans/20261221-094011_memrev002_dedup-ignores-event-type.md`, row 1 (companion: row 3).

## Assumptions
- Order: implement after the memrev001 procedure for the same function (`implementations/20261221-100702_01_scripts_agent_memory_extract.py.md`, which adds the three timestamp keyword arguments). Both edit the `EpisodicEvent(...)` call in `_make_event` on different lines (timestamps versus state), so they compose; this is the sequencing dependency the Plan's `Depends on` bullet records.
- The companion test file is also a companion of that memrev001 document; the edits add separate test cases in `TestExtractMemories` and do not overlap.
- The owner chose that only `resolution` is stored `resolved`; `investigation_result` is not asserted resolved because the extractor never infers a conclusion.
- `ResolutionState` is in `agent.memory.enums` (`UNRESOLVED`, `RESOLVED`, `VERIFIED`), the module `extract.py` already imports `EventType` from, so the import adds no new dependency edge.

## Design decisions
- Derive the state inside `_make_event`, the only construction point (one caller, `_try_extract_from_message`), instead of passing it through every caller.
- Use an explicit comparison `event_type is EventType.RESOLUTION`; any new event type then defaults to `unresolved`.

## Alternatives considered
N/A: the owner decision and the rejected key variants are recorded in the Plan's Design section.

## Implementation
### Target file
`scripts/agent/memory/extract.py`

### Procedure
1. Change the import to `from agent.memory.enums import EventType, ResolutionState` (new import of `ResolutionState`).
2. In `_make_event`, compute `state = ResolutionState.RESOLVED if event_type is EventType.RESOLUTION else ResolutionState.UNRESOLVED` and pass `resolution_state=state` to `EpisodicEvent(...)`.

### Method
- Keep the signature of `_make_event` unchanged; no new parameter.

### Details
- Do not touch the timestamp keyword arguments (memrev001) or `_make_summary`.

### Companion test files
- `tests/agent/memory/test_memory_extract.py`
  - Procedure: Extend `test_extracts_resolution_event` or add a case asserting the extracted resolution event has `resolution_state == ResolutionState.RESOLVED`; add a case asserting a failure event stays `ResolutionState.UNRESOLVED`; add a case for a multi-evidence message that yields both a failure and a resolution event and asserts each state.
  - Validation: `uv run pytest tests/agent/memory/test_memory_extract.py -q`

## Compatibility considerations
N/A: `_make_event` is private; new rows only (existing rows are not rewritten). The retention protection predicate now selects `resolution` rows past their period; that is the intended owner decision.

## Security considerations
N/A: no input handling changes.

## Rollback considerations
N/A: revert the commit; rows stored `resolved` stay valid.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_extract.py -q`
- `uv run ruff check scripts/agent/memory/extract.py tests/agent/memory/test_memory_extract.py` and `uv run mypy scripts/agent/memory/extract.py`
- `uv run lint-imports`

## Completion criteria
- An extracted `resolution` event stores `resolved`; every other extracted type stores `unresolved`.
- The new test cases pass.

## Out of Scope
- Route B, the dedup key (row 2), event timestamps (memrev001), migration of existing rows, thresholds and scoring weights.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Import `ResolutionState` and derive the state in `_make_event` | Completed | 20261221-105106 | 20261221-105842 | Implement after the memrev001 procedure for the same function Files: scripts/agent/memory/extract.py, tests/agent/memory/test_memory_extract.py docs/code edit applied |
| 2 | Add the resolution-state cases to `test_memory_extract.py` | Completed | 20261221-105117 | 20261221-105117 | targeted: test_memory_extract.py 40 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-105849 | 20261221-105849 |  |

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
- **Requirement ID**: `REQ-004` (resolution state from the event type), `REQ-006` (hash, window, existing rows unchanged)
- **Source issue**: issues/20261221-022833_memrev002_dedup-ignores-event-type.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-094011_memrev002_dedup-ignores-event-type.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-101300
- **Related target files**: `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_extract.py`
