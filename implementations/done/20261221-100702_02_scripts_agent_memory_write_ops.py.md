## Goal
- State the `updated_at` upsert semantics in the write path docstrings (REQ-002: the upsert refreshes `updated_at` and preserves `event_time` and `created_at`), and pin the saved-row read-back with a real-database round trip (REQ-003: a saved extracted event reads back a non-empty, parseable `event_time`). The retention SQL and schema defaults stay unchanged (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: the `_build_event_params` and `save_event` docstrings in `scripts/agent/memory/write_ops.py`, plus the companion round-trip test.
- Plan: `plans/20261221-093719_memrev001_episodic-timestamps-empty.md`, row 2 (companion: row 4).

## Assumptions
- `_EPISODIC_UPSERT_SQL` (lines 28-43) refreshes only `updated_at` among the three timestamps (`updated_at=excluded.updated_at`; `event_time` and `created_at` are not in the `DO UPDATE` set), so the docstring states current behavior and no SQL change is made.
- Non-blocking caveat (Needs confirmation): `tests/agent/memory/test_memory_vec_session.py` is skipped at module level when `/opt/llm/sqlite-vec/vec0.so` is absent (`pytestmark`), and the availability of that file on the implementing host is unknown. If it is absent, the round-trip test is skipped there and must be run on a host that has the extension before the Plan's REQ-003 is considered verified.
- Order: this document does not depend on row 1's code; the round-trip test builds its event through `extract_memories`, which only stamps timestamps after row 1 lands, so implement row 1 first.

## Design decisions
- Documentation only in the production module; behavior is pinned by the test, not by code.
- Build the test event through `extract_memories` (not by hand) so the test fails when `_make_event` stops stamping.

## Alternatives considered
N/A: a docstring change; the SQL was verified correct in the Plan.

## Implementation
### Target file
`scripts/agent/memory/write_ops.py`

### Procedure
1. In `_build_event_params`, extend the one-line docstring with: the tuple carries `event_time`, `created_at`, and `updated_at` as given by the event.
2. In `save_event`, add to the docstring one sentence: on a conflicting `event_id` the upsert refreshes `updated_at` (and content, summary, entities, recurrence, importance) and preserves `event_time` and `created_at`.

### Method
- Verify the sentence against `_EPISODIC_UPSERT_SQL` before writing: list the `DO UPDATE SET` columns and state exactly those.

### Details
- Do not change `_EPISODIC_UPSERT_SQL`, the param tuple order, or any signature.

### Companion test files
- `tests/agent/memory/test_memory_vec_session.py`
  - Procedure: Add `test_saved_extracted_event_has_event_time` (new): extract one event with `extract_memories` (a history whose assistant message classifies as a failure), save it with `write_ops.save_event(event, _vec(0.1), _DIMS, db_config=vec_session_db)`, then read `SELECT event_time, julianday(event_time) FROM episodic_events WHERE event_id = ?` and assert both values are non-empty and non-`NULL`.
  - Validation: `uv run pytest tests/agent/memory/test_memory_vec_session.py -q` (skipped when `vec0.so` is absent; see Assumptions).

## Compatibility considerations
N/A: docstring-only change in production code; the new test only reads.

## Security considerations
N/A: no behavior or input handling changes.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/agent/memory/test_memory_vec_session.py -q`
- `uv run ruff check scripts/agent/memory/write_ops.py tests/agent/memory/test_memory_vec_session.py`
- Documentation checkers are not triggered (no `docs/` change).

## Completion criteria
- The two docstrings state the `updated_at` upsert semantics and match `_EPISODIC_UPSERT_SQL`.
- The round-trip test passes on a host with `vec0.so`, or the skip is reported.
- `git diff` of `write_ops.py` contains docstring lines only.

## Out of Scope
- Any change to the upsert SQL, retention, scoring, or schema defaults.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Update the `_build_event_params` and `save_event` docstrings | Completed | 20261221-104409 | 20261221-104419 | Files: scripts/agent/memory/write_ops.py (docstrings), tests/agent/memory/test_memory_vec_session.py |
| 2 | Add the real-database round-trip test to `test_memory_vec_session.py` | Completed | 20261221-104419 | 20261221-104419 | Caveat: skipped when `vec0.so` is absent; host availability unknown targeted: test_memory_vec_session.py 9 passed (vec0.so present on this host) |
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
- **Requirement ID**: `REQ-002` (state the upsert semantics), `REQ-003` (saved row reads back a timestamp), `REQ-006` (retention SQL and defaults unchanged)
- **Source issue**: issues/20261221-022832_memrev001_episodic-timestamps-empty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-093719_memrev001_episodic-timestamps-empty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-100702
- **Related target files**: `scripts/agent/memory/write_ops.py`, `tests/agent/memory/test_memory_vec_session.py`
