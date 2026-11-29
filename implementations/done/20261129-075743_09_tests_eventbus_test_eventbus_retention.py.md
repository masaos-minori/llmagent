## Goal

Cover the retention engine: eligibility and blocker set, one-unit purge transaction, registry state, disabled-by-default flag, and the dedicated task (REQ-001, REQ-002; AC-1, AC-2, AC-7).

## Scope
**Release unit**: N/A: test file for the retention-core unit (documents 01-05)

- Creates `tests/eventbus/test_eventbus_retention.py` (Plan row 9).

## Assumptions

- The engine API under test is the one described by document 04; fixtures come from `tests/eventbus/eventbus_helpers.py` (`eventbus_test_tokens`, and the lifespan tests wire `eventbus.config.EventBusConfig` with `retention_enabled` and a short `retention_interval_seconds` directly).
- Verified against the implementation: `run_retention_cycle(conn, clock)` takes an ISO-8601 string clock, while `eventbus_helpers.injectable_clock` yields epoch floats, so the file uses a local fixed ISO clock helper rather than `injectable_clock`. The task tests drive `eventbus.app.lifespan(app)` directly (the pattern of `tests/eventbus/test_eventbus_shutdown.py`) because `make_eventbus_client` builds its own config with retention left disabled.
- Ages are built from EventBus-generated timestamps (Plan AC-2), never from test-only columns.

## Design decisions

- Parametrized blocker tests: one case per AC-2 blocker — unacknowledged active participant, `dlq_outbox` `pending`, `dlq_outbox` `failed`, legal hold, retained requeue lineage — each asserting the Event survives a cycle and a second case asserting it is purged once the blocker is cleared.
- No-age-criterion test (Plan AC-2, UNK-04): an Event whose only distinguishing feature is its `seq` position is purged once its blockers clear, and an Event of any age with a blocker survives; the test asserts eligibility never reads publisher-supplied `published_at`, and every timestamp it compares (`registered_at` (new), `updated_at`, `dlq_at`, `requested_at`) is EventBus-generated.
- Purge-atomicity test: force a failure inside the purge transaction (a stubbed delete) and assert all three tables still contain the Event's rows.

## Alternatives considered

- Testing eligibility through HTTP routes only: rejected — blockers are engine state, and route-level tests would couple this file to the 410 contract (document 10 owns that).

## Implementation
### Target file
`tests/eventbus/test_eventbus_retention.py` (new)

### Procedure

- Build a fresh database from `scripts/eventbus/schema.sql` through the shared fixtures; insert Events, delivery rows, offsets, and outbox rows with helper SQL following the pattern of `tests/eventbus/test_eventbus_offsets.py` and `test_eventbus_dlq.py`.
- Add: eligibility/blocker class (parametrized), purge-unit class (rows removed in one commit, floor advanced, `last_retention_result`/`last_retention_at` written), registry class (active set drives blocking, decommissioned participants do not), disabled-flag class (no purge while `retention_enabled` is false), and task class (task starts and stops with the lifespan as a separate object; shutdown waits for an in-flight cycle).

### Method

- Use an injected ISO-8601 clock for every persisted timestamp (`run_retention_cycle(clock=...)`); assert against persisted table state rather than log text.

### Details

- The task test uses `eventbus_two_lifecycle_clients` (or an equivalent lifespan context) so the retention task stop is observed on shutdown, matching AC-7's "separate task object" wording.
- Registration coverage for document 26 (first successful ACK) lives in this file's registry class per the Plan's Related Tests column.
- The DLQ blocker cases settle the `dlq_at` question the approved rule leaves open in code: `dlq_at` on its own does not block a purge (a `done` outbox row is the durable generation record and leaves with its Event's purge unit, `docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`), so the requeue-lineage case blocks on a `pending` outbox row and clears by making that row `done` while `dlq_at` stays set. A `test_rollback_keeps_every_row_of_the_unit` failure is forced with a `BEFORE DELETE` trigger on `events` that `RAISE(ABORT)`, so the purge transaction fails without stubbing the engine.

## Compatibility considerations

- N/A: new file; no existing test is edited.

## Security considerations

- N/A: tests only.

## Rollback considerations

- N/A: revert the commit.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_retention.py -q`
- `uv run pytest tests/eventbus -q` and diff-cover per `rules/toolchain.md` section 7.

## Completion criteria

- AC-2: every blocker has a failing-without-the-fix test; age alone never purges; rollback keeps all rows.
- AC-1: registry/maintenance-state behavior matches the approved `AAL-042` shape.

## Out of Scope

- The 410 HTTP contract (document 10) and health levels (document 11).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Implement the change described in Implementation > Procedure/Method/Details | Completed | 20261129-104817 | 20261129-104817 | Implemented and validated 2026-11-29: tests/eventbus/test_eventbus_retention.py (29 tests) plus the full tests/eventbus suite (585 passed) and ruff/mypy/bandit/module-size/lint-imports gates. |
| 2 | Run the validation sequence (`rules/toolchain.md`) | Completed | 20261129-104817 | 20261129-104817 | Implemented and validated 2026-11-29: tests/eventbus/test_eventbus_retention.py (29 tests) plus the full tests/eventbus suite (585 passed) and ruff/mypy/bandit/module-size/lint-imports gates. |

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
- **Requirement ID**: `REQ-001`, `REQ-002`
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `tests/eventbus/test_eventbus_retention.py`
