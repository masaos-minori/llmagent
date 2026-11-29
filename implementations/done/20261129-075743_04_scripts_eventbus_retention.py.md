## Goal

Create the EventBus retention engine: participant-registry access, state-aware purge-eligibility queries, the one-transaction purge unit, replay-floor advancement, result recording, and the dedicated maintenance task (REQ-001 registry access, REQ-002 state-aware purge, REQ-004 task/last-result state; AC-2, AC-7).

## Scope
**Release unit**: retention-core

- Creates `scripts/eventbus/retention.py` (Plan row 4).

## Assumptions

- The `AAL-042` approval recorded 2026-11-29 fixes the model: participants are the `active` rows of `retention_participants` (document 01), legal hold is `retention_state.legal_hold`, requeue lineage is judged from `events.dlq_at` and `dlq_outbox` status.
- The task is inert while `retention_enabled` is false (document 02).

## Design decisions

- One public flow per cycle: select the oldest eligible Event, purge it in one transaction, advance `earliest_available_seq` (new), record the result — never batch-purge across transactions (Plan AC-2 "one Event in a single transaction").
- Eligibility is the blocker set only: no age threshold gates a purge (Plan UNK-04, resolved 2026-11-29). Candidate selection is oldest-first by `seq`; `events` carries no EventBus-generated event timestamp and no such column is added by this Plan, so the "oldest retained Event age" measurement stays a documented gap.
- Eligibility is computed here only; `/replay`, `/subscribe`, `/health` read persisted state and never recompute it (Plan Design flow).
- Import only `eventbus`-internal and `shared`-safe modules so the `eventbus-is-isolated` import-linter contract stays KEPT.

## Alternatives considered

- Purging all eligible Events in one multi-row transaction: rejected for blast-radius — a bug in the eligibility query could delete many unacknowledged Events at once; the per-Event unit bounds each commit (Plan Risks).
- Running purge inside the existing DLQ loop: rejected — ADR-006 Decision Detail 20 names a dedicated task, and AC-7 requires a separate task object.

## Implementation
### Target file
`scripts/eventbus/retention.py` (new)

### Procedure

- Module-level queries over the tables of document 01: active-participant set from `retention_participants`; blocker checks for one Event — any `consumer_delivery`/`consumer_offsets` state showing an active participant has not acknowledged it, any `dlq_outbox` row of the Event with status `pending` or `failed`, `retention_state.legal_hold` set, and requeue lineage (`events.dlq_at` set while any related `dlq_outbox` row is `pending` or `failed`).
- `purge_event` (new): one `BEGIN`-scoped transaction deleting `consumer_delivery` rows, then
  `dlq_outbox` rows, then the `events` row of one eligible Event (order respects the
  `dlq_outbox.event_id REFERENCES events` foreign key at `schema.sql:52`); on success update
  `retention_state.earliest_available_seq` to the deleted seq + 1 when that seq is the new minimum,
  and write `last_retention_result` (new) and `last_retention_at` (new).
- No age criterion exists (Plan UNK-04, resolved 2026-11-29): `events` has no EventBus-generated event timestamp, so eligibility is the blocker set only and candidates are selected oldest-first by `seq`. Age appears in this module only as reported retention state, never as a purge condition.
- `events.dlq_at` on its own is not a blocker: the DLQ blocker is a `dlq_outbox` row in `pending` or `failed` status, which is what "incomplete DLQ processing" and "requeue lineage" mean once the lineage is judged from `dlq_at` plus the outbox status (`AAL-042`). A DLQ-resident Event whose outbox row is terminal is eligible and its `done` row leaves with the purge unit (`docs/24_eventbus/eventbus_05_dlq_offsets_and_delivery_semantics.md`: "a `done` outbox row is the generation record and leaves with its event's purge unit; `pending` and `failed` rows are never deleted automatically"). `promote_single()` writes `dlq_at` and the outbox row in one transaction, so a `dlq_at` stamp with no outbox row is not a reachable state on a fingerprint-accepted database.
- Maintenance coroutine (new): loop `await asyncio.sleep(config.retention_interval_seconds)`; skip entirely when `retention_enabled` is false; run each cycle through `db_conn`'s lock pattern used by `dlq.py`/`authz_ttl.py` (`run_with_db_lock` / `get_db_lock`), stop when `db_conn.is_shutting_down()` / `set_shutdown_flag()` is set, and never hold the lock across sleeps.

### Method

- Read `scripts/eventbus/db_conn.py` for `get_db_lock` and shutdown-flag semantics and `scripts/eventbus/dlq_repo.py` for the `pending`/`failed` status values before writing; reuse `scripts/eventbus/eventbus_helpers`-style parameterized SQL conventions (values always parameterized, never interpolated).

### Details

- The module exposes the persisted-state readers (`earliest_available_seq` (new), last result and last run time, legal hold, blocked and retained counts) that document 08's health signals read; it does not import any route module. There is no oldest-retained-Event-age reader: `events` carries no EventBus-generated event timestamp (Plan UNK-04), so document 08 documents that signal as a gap instead of reading it here.
- Registration and decommission writes live in documents 26 and 27, not here; this module only reads the registry.

## Compatibility considerations

- The task is only started by document 05; nothing else changes behavior until `retention_enabled` is true.

## Security considerations

- Purge is destructive: eligibility must fail closed (an Event with any unresolved blocker is never deleted); SQL uses parameterized values per the package's existing `# nosec B608` comment convention.

## Rollback considerations

- N/A: revert the commit; already-purged rows are unrecoverable by design (ADR-006 retention contract), which is why the feature ships disabled.

## Validation plan

- `uv run pytest tests/eventbus/test_eventbus_retention.py -q` (document 09).
- `uv run lint-imports` (contract KEPT) and the static chain from the Plan's Validation plan row.

## Completion criteria

- AC-2: tests prove age alone never purges and each blocker blocks purge; one Event's rows are removed atomically (rollback keeps all rows).
- AC-1: registry/maintenance-state access follows the approved shape.

## Out of Scope

- The lifespan wiring (document 05), the 410 responses (documents 06-07), the health payload (document 08), the tests themselves (document 09), and any WAL checkpoint around purge work (not part of this Plan; document 16 keeps it as a stated gap).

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
- **Requirement ID**: `REQ-001` (approved registry model), `REQ-002` (state-aware purge in one transaction), `REQ-004` (retention task state)
- **Source issue**: issues/20261125-103310_adrr004_eventbus-retention-replay.md
- **Source requirement**: N/A: no standalone requirement document is generated
- **Source plan**: plans/20261128-182251_adrr004_eventbus-retention-replay.md
- **Source implementation procedure**: N/A: this document is the generated implementation procedure
- **Generated at**: 20261129-075743
- **Related target files**: `scripts/eventbus/retention.py`
