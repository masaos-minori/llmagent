## Goal
- Pin that retention age eligibility depends on a populated `event_time` (REQ-004): a resolved low-importance row past its period is selected by `select_deletable_events` only when `event_time` is populated. The retention SQL itself is unchanged (REQ-006).

## Scope
**Release unit**: N/A: not part of a release unit

- In scope: one added test case in `tests/db/test_episodic_retention.py`.
- Plan: `plans/20261221-093719_memrev001_episodic-timestamps-empty.md`, row 5.

## Assumptions
- `_PROTECTION_SQL` uses `julianday(event_time)` (`scripts/db/episodic_retention.py` line 37), so an empty string yields `NULL` and the age comparison is false; the test records this rather than changing it.
- `_insert_event` always writes a populated `event_time` (it computes it from `age_days`), so the empty-`event_time` row is inserted with a direct `db.execute` like `test_age_clock_is_event_time_not_created_at` does.
- Independent of rows 1-4: it exercises the retention SQL only.

## Design decisions
- Add the case to `TestEligibilityByEventTypePeriod`, next to the existing age-clock test, reusing `POLICY` and `_make_session_db`.
- Insert both rows in one database so a single `select_deletable_events` call proves the difference.

## Alternatives considered
N/A: a single test addition.

## Implementation
### Target file
`tests/db/test_episodic_retention.py`

### Procedure
1. In `TestEligibilityByEventTypePeriod`, add `test_empty_event_time_is_never_deletable` (new).
2. Insert one row through `_insert_event(db, "populated", event_type="work_result", age_days=120)`.
3. Insert a second row with `db.execute("INSERT INTO episodic_events (event_id, event_type, resolution_state, content, event_time) VALUES ('empty', 'work_result', 'resolved', 'canonical content', '')")` and `db.commit()`.
4. Assert `select_deletable_events(db, POLICY) == ["populated"]`.

### Method
- Use the same type and resolution state for both rows so only `event_time` differs.

### Details
- Do not change `_insert_event` or the retention module.

## Compatibility considerations
N/A: test-only addition.

## Security considerations
N/A: test-only addition.

## Rollback considerations
N/A: revert the commit.

## Validation plan
- `uv run pytest tests/db/test_episodic_retention.py -q`
- `uv run ruff check tests/db/test_episodic_retention.py`

## Completion criteria
- The new test passes and fails if the age clause stops depending on `event_time`.

## Out of Scope
- Changing the retention SQL, period, threshold, or protection tuning.

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the empty-versus-populated `event_time` case | Completed | 20261221-104419 | 20261221-104429 | Files: tests/db/test_episodic_retention.py |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261221-104429 | 20261221-104429 | targeted: test_episodic_retention.py 27 passed |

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
- **Requirement ID**: `REQ-004` (age eligibility depends on a populated `event_time`)
- **Source issue**: issues/20261221-022832_memrev001_episodic-timestamps-empty.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261221-093719_memrev001_episodic-timestamps-empty.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261221-100702
- **Related target files**: `tests/db/test_episodic_retention.py`
