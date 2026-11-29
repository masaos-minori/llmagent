---
title: "Event Bus: Persistence, Schema, and Replay"
area: eventbus
tags:
  - event-bus
  - sqlite
  - schema
  - wal
  - replay
  - consumer-offset
related:
  - eventbus_00_document-guide.md
  - eventbus_01_system-overview.md
  - eventbus_03_dlq_operations.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - eventbus_02_api-reference-index.md
  - governance_03_issue-and-uncertainty-management.md
  - eventbus_11_replay_endpoint.md
---

# Event Bus: Persistence, Schema, and Replay

## SQLite Database

Primary store for all events. WAL mode is enabled to allow concurrent reads. DB operations are serialized using `asyncio.to_thread()` + `threading.Lock`.

## Schema

`events` holds one row per event, keyed by a monotonic `seq` with a UNIQUE `event_id`. The per-consumer failure count and last NACK attempt live in `consumer_delivery`, not in `events`. `scripts/eventbus/schema.sql` is the only DDL definition; the EventBus service and its tool read it. `events` carries a partial unique index `idx_events_redelivered_from` on `events(redelivered_from) WHERE redelivered_from IS NOT NULL`, so at most one redelivery descendant per original event is allowed — the database, not application code, enforces this.

The schema is created from `schema.sql` when the database is new. An existing database is validated before any mutation: the EventBus tool (`python -m eventbus.db_tools ensure`) and the service startup path (`open_db()`) accept it only when its shape matches the canonical DDL by the shared fingerprint — `assert_matches` in `shared/schema_fingerprint.py` compares tables, columns, indexes, and constraints against the structural fingerprint computed from `schema.sql` at runtime; an accepted database receives zero DDL. Any shape deviation is refused with the fixed message: automatic migration and version stamping are not supported, the refused file is left unchanged, and the operator archives it, removes or renames it, and recreates it from the current schema (db_03 section 8e runbook; db_07 section 11 procedure). The current DDL includes the retention tables (`retention_participants`, `retention_state`), so a database created before them is a shape deviation: it is refused at startup and must be archived and recreated through the procedure below. `dlq_outbox` is part of the current schema in its single inline-FK form — that shape is simply the current schema now, not a migration step. `events.published_at` carries a `DEFAULT` expression in `schema.sql` that applies to newly created databases; every insert path passes the column explicitly.

- Identity contract: canonical identity is the structural fingerprint (tables, views, columns, indexes including partial-index predicates, table-level constraints, foreign keys, triggers) compared by `assert_matches` in `shared/schema_fingerprint.py`; any shape deviation is refused before any write.
- `dlq_outbox` carries a single inline `PRIMARY KEY REFERENCES events(event_id)` and no table-level `FOREIGN KEY`, so `PRAGMA foreign_key_list(dlq_outbox)` returns exactly one entry.
- EventBus-generated timestamps are UTC strings in the form `YYYY-MM-DDTHH:MM:SSZ` (the `%Y-%m-%dT%H:%M:%SZ` format of `now_iso()` in `scripts/eventbus/json_utils.py`); examples are `dlq_at` (events) and `requested_at` (dlq_outbox). `published_at` is publisher-supplied and stored unchanged, so it may carry any valid RFC 3339 offset, not necessarily `Z`.

Recreate procedure:

1. Stop the eventbus service and back up `eventbus.sqlite`.
2. On the backup, run the read-only duplicate query: `SELECT redelivered_from, COUNT(*) AS n FROM events WHERE redelivered_from IS NOT NULL GROUP BY redelivered_from HAVING n > 1;` If it returns any row, stop and escalate instead of recreating — duplicates predate the constraint and recreation would hide them.
3. Re-create via `deploy/init_db.sh`, which validates the resulting shape against the shared canonical fingerprint, then restart the service.

### Per-consumer delivery state

`consumer_delivery` has a composite key on `(consumer_id, event_id)` and tracks per-consumer delivery state; `acked` is a boolean set on the first ACK and never lowered. Idempotent via `INSERT ... ON CONFLICT DO UPDATE`, which keeps the higher of the stored and new `acked` value.

### Per-consumer offset

`consumer_offsets` holds the last-committed sequence offset per consumer; the update only applies when the new offset is greater than the stored one (monotonic).

### Retention maintenance state

`retention_participants` is the purge-blocker registry: `consumer_id` is the primary key, `status` is `active` or `decommissioned` (a table-level `CHECK`), and `registered_at`/`updated_at` are EventBus-generated timestamps in the `now_iso()` form described above. A Consumer gains its row in the transaction of its first successful ACK (`ack_event_for_consumer` in `scripts/eventbus/delivery_repo.py`); the ADMIN operation `POST /admin/consumers/{consumer_id}/decommission` updates `status` to `decommissioned` and never inserts, so an unknown `consumer_id` is a 404.

`retention_state` is the single-row maintenance table (`id = 1` with a `CHECK`): `earliest_available_seq` is the persisted replay floor (default 0 — no purge has ever run, so no position is expired), `legal_hold` is the one flag the purge query reads, and `last_retention_result`/`last_retention_at` record the outcome and time of the most recent retention cycle (`scripts/eventbus/retention.py`).

## No Event Replica

`eventbus.sqlite` is the only EventBus system of record (ADR-006). The EventBus keeps no event replica: structured security audit records are separate operational logs and are not a backup, replay source, or recovery source, and the dead-letter JSON files are derived artifacts that can be reconstructed from SQLite. The current code still appends an `events.jsonl` file after the commit (EVENTBUS-001); it is never read as primary data and is not part of the contract.

### Idempotency Contract

- **Insert**: `INSERT OR IGNORE` ensures that if an event_id already exists, no new row is created. The return value `(seq, inserted, status)` distinguishes three outcomes:
  - `status="inserted"`: new event, seq returned
  - `status="duplicate"`: identical content retry, original seq returned
  - `status="conflict"`: conflicting content, rejected with HTTP 409
- **Canonical equality**: Two events are considered identical when their canonical fields match: `topic`, `payload` (canonical JSON via `orjson.dumps()` with `OPT_SORT_KEYS`), and `producer`. `published_at` is excluded because it is supplied by the client and may differ between retries.
- **published_at ownership**: `published_at` is publisher-supplied and stored unchanged; the column is `NOT NULL` with no database default. The publish route validates it with a `jsonschema` `FormatChecker` (`rfc3339-validator` registers the `date-time` checker), so a malformed value is rejected with HTTP 422. The check is format-only: no clock-skew or future-value limit. Retention decisions never use `published_at`; any age condition uses an EventBus-generated timestamp, and the `events` table stores no such receive time yet.

## Consumer ID Stability

See [Consumer Identity](eventbus_05_dlq_offsets_and_delivery_semantics.md#consumer-identity) in the DLQ, offsets and delivery semantics document.

## Retention

A bounded retention task (`retention_loop` in `scripts/eventbus/retention.py`, dedicated task per `config/eventbus.toml`) purges at most one Event per cycle. Eligibility is the blocker set only — age alone never qualifies, because `events` stores no EventBus-generated event timestamp and candidate selection is oldest-first by `seq`. An Event is blocked while:

- an `active` `retention_participants` row has no acknowledged `consumer_delivery` row for it (a stored offset is not acknowledgement evidence);
- a `dlq_outbox` row for it is `pending` or `failed` — this is what incomplete DLQ processing and in-flight requeue lineage mean once the lineage is judged from `dlq_at` plus the outbox status; a `dlq_at` stamp on its own is not a blocker, because a `done` outbox row is the durable generation record and leaves with its Event, and `promote_single` writes `dlq_at` and the outbox row in one transaction;
- `retention_state.legal_hold` is set, which blocks every Event.

The purge unit is one Event plus its dependent rows, deleted in one transaction in FK-safe order (`consumer_delivery`, `dlq_outbox`, then `events`; `_purge_one_event`) with a single commit; a failure rolls the whole transaction back and records `failed` for the cycle. `consumer_offsets` rows are never deleted, and a purge advances `earliest_available_seq` to the purged `seq + 1` only when nothing below it remains, so the floor never claims that a still-retained Event is gone.

## Replay Behavior

`GET /replay?since_seq=N` returns events where `seq > N` in ascending order of `seq`. SSE format provides sequential streaming; JSON format provides a `{total, limit, offset, items}` pagination object. `total` is available only in JSON format. A start position before `earliest_available_seq` fails with HTTP 410 and the fixed body `{"error": "replay_position_expired", "requested_seq": <n>, "earliest_available_seq": <floor>}`: `/replay` compares the request cursor with the floor and `/subscribe` compares its resolved start position, and a rejection never advances a consumer offset. The full endpoint contract is in `eventbus_11_replay_endpoint.md`.

## SQLite Consistency Check and Recovery Procedure

### Step 1: Verify WAL file integrity

Run the following command to verify the SQLite WAL file integrity:

```bash
sqlite3 /path/to/eventbus.sqlite "PRAGMA integrity_check;"
```

Expected output: `ok`

If the output is not `ok`, the database may be corrupted. Proceed to Step 5 (controlled restart) before continuing.

### Step 2: Validate sequence continuity

`seq` is an `AUTOINCREMENT` key and is not guaranteed to be contiguous: a rolled-back insert or a removed row leaves a gap. A gap in `seq` MUST NOT be treated as event loss, and `MAX(seq) - MIN(seq) != COUNT(*) - 1` is not a valid check.

`MIN(seq)` is also the retention floor boundary: `earliest_available_seq` is the smallest seq the retention engine has confirmed as available, so a floor above 1 is retention progress, not event loss (`retention.py` advances it only past a purged `seq` once nothing below it remains).

### Step 3: Check consumer progress

Verify that consumer offsets are consistent with the latest event:

```bash
sqlite3 /path/to/eventbus.sqlite "SELECT consumer_id, offset FROM consumer_offsets ORDER BY consumer_id;"
```

For each consumer, compare the offset with the maximum `seq` in the `events` table. If a consumer's offset is greater than the maximum `seq`, it indicates a potential inconsistency.

### Step 4: Verify DLQ state consistency

Check that events marked for DLQ promotion match the DLQ directory:

```bash
sqlite3 /path/to/eventbus.sqlite "SELECT event_id FROM events WHERE dlq_at IS NOT NULL;"
ls -la /path/to/deadletter_dir/
```

Compare the list of event IDs from the database with the list of files in the DLQ directory. Any discrepancies indicate a potential inconsistency.

### Step 5: Controlled restart procedure

If inconsistencies are detected, follow this controlled restart procedure:

1. Stop the EventBus process gracefully:
   ```bash
   kill -TERM $(pgrep -f "eventbus.app")
   ```

2. Wait for the process to stop completely:
   ```bash
   sleep 5
   ```

3. Run the checkpoint command to flush WAL to the main database:
   ```bash
   sqlite3 /path/to/eventbus.sqlite "PRAGMA wal_checkpoint(TRUNCATE);"
   ```

4. Start the EventBus process again:
   ```bash
   PYTHONPATH=/opt/llm/scripts python -m eventbus.app >> /opt/llm/logs/eventbus.log 2>&1 &
   ```

   Start the process through `eventbus.app` as the entry point (the same command as `deploy/setup_services.sh`). Do not invoke `uvicorn` directly, because that bypasses the post-start check that the bound socket is a loopback address.

5. Verify the process started successfully:
   ```bash
   curl -H "Authorization: Bearer ${MONITORING_TOKEN}" http://<eventbus-host>:<port>/health
   ```

   `/health` requires the `monitoring` role; a request without a valid Bearer token receives HTTP 401, which does not indicate an unhealthy process.

6. Re-run Steps 1–4 to confirm consistency.

## Keywords

- sqlite
- wal
- schema
- idempotency
- replay
- consumer offsets
- consistency check
- controlled restart
- retention
