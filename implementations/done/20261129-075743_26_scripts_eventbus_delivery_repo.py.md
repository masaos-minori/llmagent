## Goal

Register the consuming participant in the retention-participant registry inside the existing
single ACK transaction, so an Event can never become purge-eligible while its acknowledging
consumer is absent from the registry (REQ-001; AC-1, and REQ-002 for the blocker read).

## Scope
**Release unit**: retention-core

- Updates `scripts/eventbus/delivery_repo.py` (Plan row 26).

## Assumptions

- The `retention_participants` table exists in `scripts/eventbus/schema.sql` before this change
  (document 01, earlier seq in the same release unit).
- The approved `AAL-042` model fixes registration timing at the first successful ACK and the
  status vocabulary to `active` and `decommissioned` (Plan Assumptions).
- The `now` argument the ACK path already receives is the EventBus-generated timestamp used for
  `registered_at`; no new clock source is introduced.

## Design decisions

- Write the registry row inside the same transaction as the `consumer_delivery` UPSERT and the
  offset advance, before `conn.commit()` (`:231`): a consumer can never hold an offset without a
  registry row, which is what the purge blocker query relies on.
- Use an idempotent `INSERT ... ON CONFLICT(consumer_id) DO NOTHING`: `registered_at` records the
  first registration only, and a re-ACK never rewrites it or bumps `updated_at`.
- Registration is written only on the newly-acked path: the two early returns (event not found,
  DLQ event rejected) write nothing, matching "first successful ACK".

## Alternatives considered

- Register from the Subscribe route or a dedicated Admin route — rejected: registration must be
  atomic with the offset write, otherwise a crash between the two leaves a consumer that blocks
  purge forever or an offset with no blocker.
- A separate transaction after commit — rejected for the same atomicity reason and because it adds
  a second lock acquisition on the single EventBus connection.

## Implementation
### Target file
`scripts/eventbus/delivery_repo.py`

### Procedure

- In `ack_event_for_consumer` (`:144`), after the `consumer_delivery` UPSERT (`:206-:210`) and
  alongside the offset UPSERT (`:223-:225`), add the `retention_participants` insert:
  `consumer_id`, `status` set to `active`, `registered_at` bound to the `now` argument.
- Keep the return contract `(found, newly_acked, seq)` unchanged and keep the single
  `conn.commit()` (`:231`) and `conn.rollback()` (`:233`) structure; the registry insert joins the
  existing try block so a failure rolls back all three writes.
- Leave `nack_event` (`:37`), `get_consumer_offset` (`:247`), and `get_resume_position` (`:256`)
  unchanged: the registry is written on ACK only, and the 410 offset-invariance assertions read
  the existing offset and delivery-row accessors.

### Method

- One insert statement added to the existing transaction, using the module's column-name constant
  style for the `events`-derived columns and fully parameterized values for all data.

### Details

- `consumer_id` is already asserted non-empty at `:172`; no additional validation is needed for the
  registry write.
- If a decommissioned participant (`status` set by document 27) ACKs again, the row is not
  reactivated: `DO NOTHING` leaves `decommissioned` in place, and the purge query treats
  decommissioned participants as no longer blocking (document 04).
- The new statement must not use f-string column interpolation; if the module's existing
  `# nosec B608` pattern is unavoidable, it needs the em-dash justification form required by
  `rules/coding.md`.

## Compatibility considerations

- No public signature, route, or response change, so `tests/eventbus/test_eventbus_route_registry.py`
  and the generated manifests are unaffected by this row (documents 28-31 cover the route row).
- The table addition is a schema-shape change handled by document 01; this module only writes to it.
- Module size: 12320 B before the change, well under the 24576 B gate.

## Security considerations

- All values are bound parameters; no dynamic SQL string is introduced, so no new suppression is needed.
- A malformed `consumer_id` cannot reach this function: the route layer validates it and the
  module-level assert documents the contract.

## Rollback considerations

- Revert this commit together with the schema row (document 01): reverting only this file leaves
  an empty registry that blocks every purge, which is a fail-safe direction but not the intended state.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_retention.py -q` (registry registration on first ACK,
  idempotent re-ACK, no registration on the not-found and DLQ-rejected paths)
- `uv run pytest tests/eventbus/test_eventbus_ack_endpoint.py tests/eventbus/test_eventbus_ack_nack.py tests/eventbus/test_eventbus_offsets.py tests/eventbus/test_eventbus_crash_ack.py -q`
- `uv run ruff format scripts/eventbus && uv run ruff check scripts/eventbus && uv run mypy --no-namespace-packages scripts/ tests/eventbus tools && uv run bandit -c pyproject.toml scripts/eventbus`
- `uv run lint-imports` (the `eventbus-is-isolated` contract stays KEPT)
- `uv run python tools/check_suppression_justification.py` if any suppression line is added

## Completion criteria

- AC-1: every successful ACK path leaves exactly one `retention_participants` row with status
  `active` and an EventBus-generated `registered_at`, and a rejected ACK leaves none.
- AC-2: the purge unit test proves the registry row is written in the same transaction as the
  delivery and offset writes, so a rollback removes all three.

## Out of Scope

- The decommission route (document 27), the eligibility and blocker queries (document 04), and the
  registry transition tests' assertions (document 09).

## Execution Status

### Execution Status
| Step | Description | Status | Started | Completed | Notes |
|------|-------------|--------|---------|-----------|-------|
| 1 | Add the `retention_participants` insert to `ack_event_for_consumer`'s existing transaction | Completed | 20261129-104817 | 20261129-104817 | Implemented and validated 2026-11-29: tests/eventbus/test_eventbus_retention.py (29 tests) plus the full tests/eventbus suite (585 passed) and ruff/mypy/bandit/module-size/lint-imports gates. |
| 2 | Run the validation commands in Validation plan (`rules/toolchain.md`) | Completed | 20261129-104817 | 20261129-104817 | Implemented and validated 2026-11-29: tests/eventbus/test_eventbus_retention.py (29 tests) plus the full tests/eventbus suite (585 passed) and ruff/mypy/bandit/module-size/lint-imports gates. |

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
- **Requirement ID**: `REQ-001` (persist the approved participant registry), `REQ-002` (state-aware purge blockers)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/delivery_repo.py`
