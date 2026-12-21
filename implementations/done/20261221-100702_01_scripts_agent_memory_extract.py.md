## Goal
- Make every extracted episodic event carry one real canonical timestamp in `event_time`, `created_at`, and `updated_at` (REQ-001: stamp at the extract-time boundary), so retention, recency scoring, and `iter_events` ordering work on production rows. The recency boost applies to an extracted event (REQ-005, tested in the companion test file). The retention SQL, `recency_boost`, `EpisodicEvent` defaults, schema defaults, and ordering stay unchanged (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: `_make_event` in `scripts/agent/memory/extract.py` and its companion test file.
- Plan: `plans/20261221-093719_memrev001_episodic-timestamps-empty.md`, row 1 (companion: row 3).

## Assumptions
- `shared.json_utils.now_iso` returns `YYYY-MM-DDTHH:MM:SSZ` through `format_iso_utc`, the single owner of the format; `scripts/agent/memory/write_ops.py` already imports it, so the import is permitted for the memory package.
- Compatible overlap (Plan overlap check): the memrev002 Plan also edits `_make_event` (the `resolution_state` default) and the same test module. It depends on this Plan's phase 1 and edits a different keyword argument, so the two edits compose; implement this document first.
- `EpisodicEvent` already declares `event_time`, `created_at`, and `updated_at` with default `""` (`scripts/agent/memory/models.py` lines 64-66), so no model change is needed.

## Design decisions
- Compute one `now_iso()` value once per event and pass it to all three fields, so the three are equal by construction and cannot straddle a second boundary.
- Stamp in `_make_event`, the single place extraction builds an event, rather than in `save_event` (which also saves hand-built events with intentionally empty values in tests).

## Alternatives considered
N/A: stamping in the write path was rejected in the Plan (it would change the saved value of every direct `save_event` caller).

## Implementation
### Target file
`scripts/agent/memory/extract.py`

### Procedure
1. Add the import `from shared.json_utils import now_iso` (new) next to the existing `shared.memory_defaults` import, keeping the import order the linter expects.
2. In `_make_event`, assign `now = now_iso()` before the `return` and pass `event_time=now`, `created_at=now`, `updated_at=now` to `EpisodicEvent(...)`.

### Method
- Keep the signature and all other keyword arguments of `_make_event` as they are; the change is one local variable and three keyword arguments.

### Details
- Do not touch `_make_summary`, the extraction policy, or the `resolution_state` default (memrev002 owns it).

### Companion test files
- `tests/agent/memory/test_memory_extract.py`
  - Procedure: In `TestExtractMemories`, add a case that extracts one failure event and asserts `event_time`, `created_at`, and `updated_at` are non-empty, equal, and match `^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$`; add a case that scores the event with `scoring.score` against `dataclasses.replace(event, event_time="")` and asserts the extracted event scores higher (the recency boost applies).
  - Validation: `uv run pytest tests/agent/memory/test_memory_extract.py -q`

## Compatibility considerations
N/A: `_make_event` is private to the module; the only behavior change is that the three fields are no longer `""`, which the retention SQL, `recency_boost`, and `iter_events` already expect.

## Security considerations
N/A: no input handling, no new external data, one timestamp from the system clock.

## Rollback considerations
N/A: revert the commit; rows saved with timestamps remain valid (the schema accepts any text).

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_extract.py -q`
- `uv run ruff check scripts/agent/memory/extract.py tests/agent/memory/test_memory_extract.py` and `uv run mypy scripts/agent/memory/extract.py`
- `uv run lint-imports` (the new import stays within the contracts)

## Completion criteria
- `_make_event` returns an event whose three timestamp fields are non-empty, equal, and in the `now_iso` format.
- The new tests pass, and the recency boost applies to an extracted event.
- No other file under `scripts/` changed by this document.

## Out of Scope
- `resolution_state` population (memrev002), retention tuning, `recency_days`, the retention SQL, `recency_boost`, `EpisodicEvent` defaults, schema defaults, `iter_events` ordering.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `now_iso` import and stamp the three fields in `_make_event` | Completed | 20261221-104336 | 20261221-104356 | Files: scripts/agent/memory/extract.py, tests/agent/memory/test_memory_extract.py; stale check clean |
| 2 | Add the timestamp-shape and recency-boost tests to `test_memory_extract.py` | Completed | 20261221-104356 | 20261221-104356 | targeted: test_memory_extract.py 37 passed |
| 3 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-105019 | 20261221-105019 |  |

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
- **Requirement ID**: `REQ-001` (stamp one canonical timestamp), `REQ-005` (recency boost applies), `REQ-006` (retention SQL and defaults unchanged)
- **Source issue**: issues/20261221-022832_memrev001_episodic-timestamps-empty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-093719_memrev001_episodic-timestamps-empty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-100702
- **Related target files**: `scripts/agent/memory/extract.py`, `tests/agent/memory/test_memory_extract.py`
