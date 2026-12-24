---
title: "EventBus: Reference API"
area: eventbus
class: Reference
tags:
  - event-bus
  - api-reference
  - core-modules
  - app-py
  - config-py
  - db-py
  - dlq-py
  - route-handlers
  - publish-route
  - ack-route
  - dlq-route
  - replay-route
  - subscribe-route
  - health-route
  - broker
  - offsets
  - eventbroker
  - subscriber
related:
  - eventbus_00_document-guide.md
  - eventbus_01_system-overview.md
  - eventbus_03_dlq_operations.md
  - eventbus_05_dlq_offsets_and_delivery_semantics.md
  - eventbus_07_configuration-and-operations.md
---

# EventBus: Reference API

Module-level reference for `scripts/eventbus/`. HTTP-level contracts (request and response shapes, status codes, authorization) are specified once in `eventbus_03_dlq_operations.md`, `eventbus_04_dlq_endpoint.md`, `eventbus_10_health_endpoint.md`, `eventbus_11_replay_endpoint.md`, and `eventbus_12_ack_nack_endpoints.md`; this document does not restate them. The class and function listing below is a generated reference of top-level symbols, not a statement of which symbols are a public contract; the source and the contract documents above remain authoritative. Under ADR-015 the listing is regenerated from the source and never hand-edited.

## Module Responsibilities

- The route modules each own their routes: every route is registered once, by its module's router, together with the role dependency that gates it, and the application module only includes the routers and owns startup and shutdown. Consumer routes additionally authorize the `(consumer_id, topic)` pair. Event, delivery, and DLQ state changes live in the repository modules and the DLQ module.
- The DLQ modules own the DLQ lifecycle: the promotion paths commit the dead-letter marker together with an outbox generation request, and the outbox worker fulfills those requests with bounded retry. File and outbox divergences are reported by a reconciliation pass (see `eventbus_03_dlq_operations.md`).
- The broker is the in-memory live-delivery fan-out. It holds no durable state; SQLite is the replay source.
- The configuration module validates configuration at startup, including the unconditional loopback-only bind rule. Configuration semantics are in `eventbus_07_configuration-and-operations.md`.

## Module Class/Function Reference (auto-generated)

<!-- AUTO-GENERATED: generate_reference_table.py eventbus-class-function-reference -->
Generated from `registry/manifests/eventbus_api.yaml` (`scripts/eventbus/*.py` top-level public classes and functions). Do not hand-edit between the guard comments; run `python tools/generate_reference_table.py --manifests` to refresh.

| File | Class/Function | Signature | Summary |
|---|---|---|---|
| `scripts/eventbus/ack_route.py` | `authorize_event_pair` | `async def authorize_event_pair(request, db, principal, event_id, consumer_id) -> None` | Authorize the (consumer_id, event topic) pair before any delivery write. |
|  | `ack_event` | `async def ack_event(request, event_id, consumer_id, _principal) -> dict[str, Any]` | Acknowledge an event as successfully processed by a consumer. |
|  | `nack` | `async def nack(request, event_id, consumer_id, idempotency_key, _principal) -> dict[str, Any]` | Negatively acknowledge an event, triggering retry logic. |
| `scripts/eventbus/admin_route.py` | `update_topics_authorization` | `async def update_topics_authorization(request, principal) -> dict[str, Any] \| JSONResponse` | Update `consumer_authorization` at runtime and publish it as a new AuthzGeneration. |
|  | `decommission_consumer` | `async def decommission_consumer(request, consumer_id, principal) -> dict[str, Any]` | Decommission a retention participant (ADR-006 Decision Detail 18). |
| `scripts/eventbus/app.py` | `lifespan` | `async def lifespan(app) -> AsyncGenerator[None]` | FastAPI lifespan: initialize broker/db/lifecycle on startup; clean up on shutdown. |
| `scripts/eventbus/audit.py` | `AuditRecord` | `class AuditRecord` | Structured payload for one EventBus audit log line. |
|  | `AuthzChangeRecord` | `class AuthzChangeRecord` | Audit log-line payload for an authorization change; both generations are required. |
|  | `log_auth_failure` | `def log_auth_failure(consumer_id, request_id, route, target, error_type, detail) -> None` | Write one structured EventBus audit log line to the application log for an authorization failure. |
|  | `log_privileged_action` | `def log_privileged_action(consumer_id, request_id, route, target, detail, actor) -> None` | Write one structured EventBus audit log line to the application log for a privileged action. |
|  | `log_authorization_change` | `def log_authorization_change(consumer_id, request_id, route, target, detail, actor, *, previous_generation, new_generation) -> None` | Write one structured EventBus audit log line to the application log for an authorization change. |
| `scripts/eventbus/auth.py` | `Role` | `class Role` | Roles a bearer token can grant: publisher, consumer, operator, monitoring, admin. |
|  | `Principal` | `class Principal` | Authenticated identity carrying roles, consumer grants, and token fingerprint. |
|  | `AuthzGeneration` | `class AuthzGeneration` | Immutable authorization generation snapshot. |
|  | `unauthorized_response` | `def unauthorized_response(detail) -> JSONResponse` | Return a standardized HTTP 401 Unauthorized response. |
|  | `SharedConsumerTokenError` | `class SharedConsumerTokenError` | The shared consumer_token cannot be bound to one of several consumers. |
|  | `build_and_publish_generation` | `def build_and_publish_generation(config) -> None` | Build the principals map and publish it as a new AuthzGeneration. |
|  | `publish_generation` | `def publish_generation(new_generation) -> None` | Atomically publish a fully built AuthzGeneration. |
|  | `publish_generation_if_current` | `def publish_generation_if_current(expected, new_generation) -> bool` | Publish `new_generation` only while `expected` is still the generation in force. |
|  | `current_generation` | `def current_generation() -> AuthzGeneration \| None` | Return the AuthzGeneration in force, or None before the baseline publishes. |
|  | `resolve_principal` | `async def resolve_principal(request, credentials) -> Principal` | Resolve a bearer token to a Principal, or raise 401. |
|  | `require_role` | `def require_role(role)` | FastAPI dependency factory: verify caller's principal has the required role. |
|  | `authorize_consumer_access` | `def authorize_consumer_access(request, principal, consumer_id, topics) -> None` | Raise HTTP 403 unless every (consumer_id, topic) pair is granted. |
|  | `effective_topics` | `def effective_topics(principal, consumer_id, requested) -> list[str]` | Return the requested topics, or the consumer's granted topics when none. |
|  | `require_consumer_identity` | `async def require_consumer_identity(request, consumer_id, topics, principal) -> Principal` | FastAPI dependency: verify caller is authorized for consumer_id and topics. |
|  | `attach_request_id_middleware` | `def attach_request_id_middleware(app) -> None` | Register X-Request-Id middleware on a FastAPI app. |
| `scripts/eventbus/authz_ttl.py` | `sweep_expired_authorizations` | `def sweep_expired_authorizations(app, clock) -> AuthzGeneration \| None` | Run one expiry cycle; return the published removal generation, or None. |
|  | `authz_sweep_loop` | `async def authz_sweep_loop(app, clock) -> None` | Periodically sweep expired authorization grants (mirrors _dlq_loop). |
| `scripts/eventbus/broker.py` | `ConsumerAlreadyConnectedError` | `class ConsumerAlreadyConnectedError` | Raised when a second connection attempts the same non-empty consumer_id. |
|  | `SubscriberLimitReachedError` | `class SubscriberLimitReachedError` | Raised when a new subscriber would exceed `subscriber_count`. |
|  | `EventBroker` | `class EventBroker` | In-memory pub/sub broker with per-subscriber queues and topic filtering. |
| `scripts/eventbus/config.py` | `get_config_path` | `def get_config_path() -> Path` | Return the path to the Event Bus TOML configuration file. |
|  | `get_schema_path` | `def get_schema_path() -> Path` | Return the path to the Event Envelope JSON schema file. |
|  | `authorization_baseline_hash` | `def authorization_baseline_hash(cfg) -> str` | Return a SHA-256 hex digest over the canonical authorization pair set. |
|  | `EventBusConfig` | `class EventBusConfig` | Immutable configuration for the Event Bus service. |
|  | `load_config` | `def load_config(path) -> EventBusConfig` | Load and validate the EventBus TOML configuration file. |
| `scripts/eventbus/db_conn.py` | `get_db_lock` | `def get_db_lock() -> threading.Lock` | Return the lock that must be held for all DB operations. |
|  | `set_shutdown_flag` | `def set_shutdown_flag() -> None` | Mark shutdown as begun. |
|  | `is_shutting_down` | `def is_shutting_down() -> bool` | Return True once shutdown has begun. |
|  | `clear_shutdown_flag` | `def clear_shutdown_flag() -> None` | Reset the shutdown flag at the start of a fresh app lifecycle. |
|  | `bump_active_db_user` | `def bump_active_db_user() -> None` | Increment the count of live DB users (called by run_with_db_lock()). |
|  | `release_active_db_user` | `def release_active_db_user() -> None` | Decrement the count of live DB users after the locked critical section. |
|  | `open_db` | `def open_db(db_path) -> sqlite3.Connection` | Return a shared SQLite connection for the Event Bus. |
|  | `check_db` | `def check_db(conn) -> bool` | Return True if the DB connection is usable. |
| `scripts/eventbus/db_tools.py` | `read_db_path` | `def read_db_path() -> Path` | Return the database path from the EventBus configuration file's ``db_path``. |
|  | `schema_sql` | `def schema_sql() -> str` | Return the canonical DDL text of ``scripts/eventbus/schema.sql``. |
|  | `ensure` | `def ensure(db_path) -> Path` | Create the database when absent, or validate it when present. |
|  | `verify` | `def verify(db_path) -> Path` | Verify integrity and canonical shape of the database; return its path. |
|  | `rotate` | `def rotate(archive_dir) -> Path` | Write a verified, WAL-consistent archive of the database and return its path. |
|  | `main` | `def main(argv) -> int` | Command-line entry point; returns the process exit code. |
| `scripts/eventbus/delivery_repo.py` | `NackResult` | `class NackResult` | Return value for nack_event(). |
|  | `nack_event` | `def nack_event(conn, event_id, consumer_id, last_nack_attempt) -> NackResult` | Record a per-consumer NACK failure for an event. |
|  | `ack_event_for_consumer` | `def ack_event_for_consumer(conn, event_id, consumer_id, now) -> tuple[bool, bool, int \| None]` | Acknowledge an event for a specific consumer atomically. |
|  | `get_consumer_offset` | `def get_consumer_offset(conn, consumer_id) -> int` | Return the last-committed sequence offset for a consumer, or 0 if none exists. |
|  | `get_resume_position` | `def get_resume_position(conn, consumer_id) -> int` | Compute the resume position for a reconnecting consumer. |
| `scripts/eventbus/dlq.py` | `DlqEventRecord` | `class DlqEventRecord` | A single event record written to the dead-letter queue as a JSON file on disk. |
|  | `is_promotable` | `def is_promotable(db, event_id, max_retry) -> bool` | Return True if the event is not yet in the DLQ and meets the promotion rule. |
|  | `sweep_orphans` | `def sweep_orphans(db, max_retry) -> int` | Sweep events that meet the promotion rule but were not promoted inline. |
|  | `reconcile_missing_dlq_files` | `def reconcile_missing_dlq_files(db, deadletter_dir) -> dict[str, int]` | Detect and rebuild lost DLQ files, and classify outbox inconsistencies. |
|  | `promote_single` | `def promote_single(db, event_id, consumer_failure_count) -> bool` | Promote one event to DLQ immediately (inline on nack threshold). |
|  | `process_outbox` | `async def process_outbox(db, deadletter_dir, cfg, run_locked) -> dict[str, int]` | Consume due dlq_outbox rows and durably generate their DLQ artifacts. |
| `scripts/eventbus/dlq_repo.py` | `RequeueResult` | `class RequeueResult` | Typed result of a redeliver_event() call (replaces the (bool, str \| None) tuple). |
|  | `redeliver_event` | `def redeliver_event(conn, event_id, now) -> RequeueResult` | Redeliver a dead-lettered event by inserting a new row with lineage. |
|  | `insert_outbox_row` | `def insert_outbox_row(db, event_id, requested_at) -> None` | Insert a pending dlq_outbox row inside the caller's promotion transaction. |
|  | `fetch_due_pending` | `def fetch_due_pending(db, now) -> list[sqlite3.Row]` | Return pending outbox rows due now, oldest request first. |
|  | `mark_done` | `def mark_done(db, event_id, completed_at) -> None` | Mark one outbox row done inside the caller's locked transaction. |
|  | `record_attempt_failure` | `def record_attempt_failure(db, event_id, last_error, next_attempt_at, terminal) -> None` | Persist one failed generation attempt for an outbox row. |
|  | `get_outbox_state` | `def get_outbox_state(db, event_id) -> sqlite3.Row \| None` | Return the dlq_outbox row for one event, or None when absent. |
|  | `done_outbox_event_ids` | `def done_outbox_event_ids(db) -> set[str]` | Return event ids whose outbox row is done — the orphan classifier's set. |
|  | `count_failed_outbox` | `def count_failed_outbox(db) -> int` | Return the number of dlq_outbox rows in the terminal 'failed' status. |
| `scripts/eventbus/dlq_route.py` | `dlq_list` | `async def dlq_list(request, limit, offset, _principal) -> dict[str, Any]` | List dead-letter queue entries with pagination support (one snapshot). |
|  | `dlq_requeue` | `async def dlq_requeue(request, event_id, principal) -> dict[str, Any]` | Requeue a dead-letter queue entry back into the active event queue. |
| `scripts/eventbus/event_repo.py` | `insert_event` | `def insert_event(conn, event_id, topic, payload_str, producer, published_at) -> tuple[int \| None, bool, str]` | INSERT OR IGNORE. Returns (seq, inserted, status). |
|  | `get_seq` | `def get_seq(conn, event_id) -> int` | Return the seq for an existing event_id; 0 if not found. |
|  | `get_event_topic` | `def get_event_topic(conn, event_id) -> str \| None` | Return the topic of an existing event_id; None if not found. |
|  | `fetch_events_since` | `def fetch_events_since(conn, since_seq, topics, limit, offset) -> list[sqlite3.Row]` | Return events with seq > since_seq, optionally filtered by topics. |
|  | `fetch_dlq` | `def fetch_dlq(conn, limit, offset) -> list[sqlite3.Row]` | Return events currently in the DLQ (dlq_at IS NOT NULL). |
|  | `count_dlq` | `def count_dlq(conn) -> int` | Return the number of events currently in the DLQ. |
| `scripts/eventbus/health_route.py` | `is_ready` | `def is_ready(liveness, readiness) -> bool` | Return the readiness gate predicate used by the deployment gate. |
|  | `metrics` | `async def metrics(_principal) -> Response` | Return the process metrics registry in the Prometheus text format. |
|  | `health_check` | `async def health_check(request, _principal) -> JSONResponse` | Return DB/broker/DLQ task health status as a JSON response. |
| `scripts/eventbus/json_utils.py` | `dumps` | `def dumps(obj, option) -> str` | Serialize `obj` to a JSON string with orjson (sorted keys by default). |
|  | `now_iso` | `def now_iso() -> str` | Return the current UTC time as a `YYYY-MM-DDTHH:MM:SSZ` string. |
| `scripts/eventbus/publish_route.py` | `publish` | `async def publish(request, _principal) -> dict[str, Any]` | Publish an event after validating its envelope against the configured schema. |
| `scripts/eventbus/replay_route.py` | `replay` | `async def replay(request, principal, since_seq, fmt, limit, offset) -> Any` | Replay events from a given sequence number via SSE or JSON response. |
| `scripts/eventbus/retention.py` | `get_retention_state` | `def get_retention_state(conn) -> dict[str, Any]` | Return the persisted retention maintenance state. |
|  | `get_earliest_available_seq` | `def get_earliest_available_seq(conn) -> int` | Return the persisted replay floor (0 when no purge has ever run). |
|  | `get_latest_available_seq` | `def get_latest_available_seq(conn) -> int` | Return the highest `seq` still in `events` (0 for an empty store). |
|  | `get_legal_hold` | `def get_legal_hold(conn) -> bool` | Return the persisted legal-hold flag (False when no state row exists). |
|  | `count_blocked_events` | `def count_blocked_events(conn) -> tuple[int, int]` | Return (blocked Event count, retained Event count) for the health signal. |
|  | `run_retention_cycle` | `def run_retention_cycle(conn, clock) -> dict[str, Any]` | Run one retention cycle and return its outcome. |
|  | `retention_loop` | `async def retention_loop(app) -> None` | Dedicated retention maintenance task (ADR-006 Decision Detail 20, INV-22). |
| `scripts/eventbus/route_helpers.py` | `get_window_avg` | `def get_window_avg(hist) -> float \| None` | Return the average observation added since the previous read of ``hist``. |
|  | `reset_window_state` | `def reset_window_state() -> None` | Clear every window baseline so the next read starts a new window. |
|  | `get_counter_value` | `def get_counter_value(counter) -> int` | Return the current value of a Counter via the public API. |
|  | `get_db` | `def get_db(request) -> Any` | Return the app state DB connection or raise RuntimeError. |
|  | `get_config` | `def get_config(request) -> Any` | Return the app state config or raise RuntimeError. |
|  | `get_broker` | `def get_broker(request) -> 'EventBroker'` | Return the app state broker or raise RuntimeError. |
|  | `app_get_db` | `def app_get_db(app) -> Any` | Return app.state.db or raise RuntimeError. |
|  | `app_get_config` | `def app_get_config(app) -> Any` | Return app.state.config or raise RuntimeError. |
|  | `app_get_broker` | `def app_get_broker(app) -> 'EventBroker'` | Return app.state.broker or raise RuntimeError. |
|  | `EventBusDrainingError` | `class EventBusDrainingError` | The EventBus is shutting down and accepts no new database work. |
|  | `run_with_db_lock` | `async def run_with_db_lock(func) -> Any` | Execute a function inside get_db_lock() via asyncio.to_thread. |
| `scripts/eventbus/subscribe_route.py` | `resolve_subscribe_identity` | `async def resolve_subscribe_identity(request, consumer_id, topic, principal) -> Principal` | Resolve the caller and enforce its `consumer_id` and topic grants for `/subscribe`. |
|  | `subscribe` | `async def subscribe(request, topic, since_seq, consumer_id, _principal, _identity) -> Any` | Subscribe to events via SSE with optional topic filtering and offset recovery. |
<!-- END AUTO-GENERATED -->

## Keywords

- event-bus
- api-reference
- core-modules
- app-py
- config-py
- db-py
- dlq-py
- route-handlers
- publish-route
- ack-route
- dlq-route
- replay-route
- subscribe-route
- health-route
- broker
- offsets
- eventbroker
- subscriber
