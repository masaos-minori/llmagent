## Goal

Prove the replay-floor HTTP contract on both endpoints: 410 `replay_position_expired` below the floor, floor advancement after a purge, and `consumer_offsets` invariance on rejection (REQ-003; AC-3).

## Scope
**Release unit**: N/A: test file for the retention-core unit (documents 06-07)

- Creates `tests/eventbus/test_eventbus_replay_floor.py` (Plan row 10).

## Assumptions

- Documents 06-07 provide the routes' behavior; fixtures come from `tests/eventbus/eventbus_helpers.py` (`make_eventbus_client`, `eventbus_auth_headers`).
- The floor is seeded by writing `retention_state` directly (table shape from document 01) so the tests do not depend on the purge engine.

## Design decisions

- One test class per endpoint: `/replay` with `since_seq` below, at, and one above the floor; `/subscribe` with each of the three start-position paths (query `since_seq`, stored resume position, `Last-Event-ID` header) below the floor.
- Offset-invariance assertion pattern: read the `consumer_offsets` row before and after each rejection and compare the stored sequence.
- Floor-advancement test runs one real purge cycle (document 04) and then asserts the previously rejected position is still rejected while the new floor position succeeds.

## Alternatives considered

- Extending `test_eventbus_replay_pagination.py` instead of a new file: rejected — the Plan names a dedicated file, and floor behavior spans both endpoints rather than replay pagination.

## Implementation
### Target file
`tests/eventbus/test_eventbus_replay_floor.py` (new)

### Procedure

- Add the two endpoint classes, the offset-invariance assertions, and the floor-advancement class described above; assert the response body carries `error="replay_position_expired"` and both sequence fields.

### Method

- `TestClient` against the shared EventBus app fixture; no monkeypatching of the floor value beyond seeding the table.

### Details

- A default-floor test (floor 0) asserts today's replay/subscribe behavior is unchanged, mirroring Plan AC-3's "default floor is 0" clause.
- Verified against the routes during implementation: `/replay` compares the cursor itself (`since_seq < floor`, document 06), while `/subscribe` compares the resolved start position, and `get_resume_position` already returns the first seq to deliver, so the stored-resume path reports `requested_seq` equal to the resume position itself (not `+ 1`). A start position exactly at the floor succeeds, which keeps the oldest retained Event reachable through `/subscribe`.

## Compatibility considerations

- N/A: new file.

## Security considerations

- N/A: tests only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_replay_floor.py tests/eventbus/test_eventbus_replay_pagination.py tests/eventbus/test_eventbus_replay_subscribe.py tests/eventbus/test_eventbus_subscribe.py tests/eventbus/test_eventbus_offsets.py -q`

## Completion criteria

- AC-3: every below-floor path returns 410 with the fixed error string, offsets unchanged, and the floor moves only after a purge.

## Out of Scope

- The engine's blocker semantics (document 09) and health signals (document 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-110446 | 20261129-110446 | Implemented and validated 2026-11-29: test_eventbus_replay_floor.py (12 tests) and test_eventbus_health.py signal class (18 new tests); targeted suites plus full tests/eventbus (614 passed) and ruff/mypy gates. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-110446 | 20261129-110446 | Implemented and validated 2026-11-29: test_eventbus_replay_floor.py (12 tests) and test_eventbus_health.py signal class (18 new tests); targeted suites plus full tests/eventbus (614 passed) and ruff/mypy gates. |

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
- **Requirement ID**: `REQ-003`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `tests/eventbus/test_eventbus_replay_floor.py`
