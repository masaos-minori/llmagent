"""scripts/audit_store/writer_server.py — The Audit Writer's socket server.

The only code that opens `audit.sqlite` for write at runtime (ADR-018 INV-01). An
asyncio server accepts Unix socket connections, takes caller identity from kernel peer
credentials (`SO_PEERCRED`) checked against the configured allow-list, and puts each
`append` on a bounded queue. One worker thread owns the `AuditStore` (its SQLite
connection is created and used only there) and commits requests in order; a request is
acknowledged only after its commit. A full queue answers `queue_full` at once, so an
intent write fails closed instead of waiting.

The Writer owns identity-derived fields: the client-stamped `actor_id_hash` is replaced
by the hash of the identity derived from the peer credentials.

A second listener serves the maintenance socket with its own allow-list and its own kind
vocabulary (REQ-002, AC-2). The two vocabularies cannot serve each other's kinds: the
runtime dispatch refuses a maintenance kind and the maintenance dispatch refuses `append`,
both as `bad_request`. The worker thread is the only thread that touches either
connection, so a purge cannot run concurrently with an append, and the bounded startup
verification runs in that worker before the first request is answered (REQ-004). This file
only routes: the purge and verification algorithms live in `scripts/audit_store/retention.py`
and `scripts/audit_store/integrity.py`.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import hashlib
import logging
import pathlib
import queue
import socket
import struct
import threading
import time
import uuid
from collections.abc import Awaitable, Callable
from concurrent.futures import Future
from typing import Any

from shared.capacity_metrics import CapacityLevel, RevalidationTracker

from audit_store import (
    capacity,
    integrity,
    maintenance_backup,
    maintenance_export,
    maintenance_query,
    maintenance_resolve,
    retention,
)
from audit_store import ipc_protocol as proto
from audit_store import maintenance_protocol as mp
from audit_store.events import (
    INTENT_EVENT_TYPES,
    INTENT_OUTCOME,
    AuditEvent,
    validate_event,
)
from audit_store.identity import AuditStoreIdentityError, marker_path
from audit_store.maintenance_store import MaintenanceStore
from audit_store.store import (
    AuditPersistedDuplicateError,
    AuditStore,
    AuditStoreError,
)
from audit_store.writer_config import (
    WriterConfig,
    effective_allowed_uids,
    effective_uids,
)

logger = logging.getLogger(__name__)

PeerReader = Callable[[socket.socket], int]
StoreFactory = Callable[[str], AuditStore]
MaintenanceFactory = Callable[[str], MaintenanceStore]
# One frame in; the reply and whether the connection stays open.
Responder = Callable[[dict[str, Any]], Awaitable[tuple[dict[str, Any], bool]]]

# The default maintenance path is the runtime path with this suffix in the same run
# directory, the rule the entry point applies when `--maintenance-socket` is absent.
MAINTENANCE_SOCKET_SUFFIX = ".maintenance"


def peer_uid(sock: socket.socket) -> int:
    """The uid of the connected peer, from kernel-supplied credentials."""
    creds = sock.getsockopt(
        socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")
    )
    _pid, uid, _gid = struct.unpack("3i", creds)
    return int(uid)


def peer_identity(uid: int) -> str:
    """The identity string the Writer derives for a peer uid."""
    return f"uid:{uid}"


def actor_hash(identity: str) -> str:
    """SHA-256 hex of an identity string, the form the contract carries it in."""
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def ensure_store_not_lost(store_path: str) -> None:
    """Refuse a missing store file whose installation marker still exists.

    `AuditStore` would silently stamp an empty file as a new store; ADR-018 INV-05
    forbids recreating a lost store automatically, so the Writer checks first.
    """
    if not pathlib.Path(store_path).exists() and marker_path(store_path).exists():
        raise AuditStoreIdentityError(
            "lost",
            "the store file is missing while its installation marker exists; "
            "refused, never recreated",
        )


# Intent records are the ones that name an operation before it runs, so they are the
# records a critical store refuses; every other append is a completion record and is
# still written (REQ-003, AC-3).
# The key this Writer's store is recorded under in its revalidation tracker.
_CAPACITY_STORE = "audit"


def is_intent(event: AuditEvent) -> bool:
    """Whether one event records the start of an operation rather than its completion."""
    return event.event_type in INTENT_EVENT_TYPES and event.outcome == INTENT_OUTCOME


def thresholds_from_config(config: WriterConfig) -> capacity.Thresholds:
    """Build the classification thresholds from the validated configuration (REQ-002)."""
    return capacity.Thresholds(
        store_size_warning_mb=float(config.store_size_warning_mb),
        store_size_critical_mb=float(config.store_size_critical_mb),
        wal_size_warning_mb=float(config.wal_size_warning_mb),
        wal_size_critical_mb=float(config.wal_size_critical_mb),
        free_disk_warning_mb=float(config.free_disk_warning_mb),
        free_disk_critical_mb=float(config.free_disk_critical_mb),
    )


@dataclasses.dataclass
class _Request:
    event: AuditEvent
    future: Future[str]
    enqueued_at: float = dataclasses.field(default_factory=time.monotonic)


@dataclasses.dataclass
class _MaintenanceJob:
    """One parsed maintenance request waiting for the worker that owns both connections.

    `job_id` is the run the worker reports in the purge event, and the hold identifier when
    the request did not name one: the protocol requires only the scope for a hold.
    """

    request: mp.MaintenanceRequest
    job_id: str
    future: Future[dict[str, Any]]
    enqueued_at: float = dataclasses.field(default_factory=time.monotonic)


class AuditWriterServer:
    """Unix socket server in front of one append-only store worker."""

    def __init__(
        self,
        config: WriterConfig,
        socket_path: str,
        *,
        maintenance_socket_path: str | None = None,
        thresholds: capacity.Thresholds | None = None,
        window: capacity.Window | None = None,
        peer_reader: PeerReader = peer_uid,
        store_factory: StoreFactory = AuditStore,
        maintenance_factory: MaintenanceFactory = MaintenanceStore,
    ) -> None:
        """Bind the server to its configuration, both sockets and collaborators.

        The allow-list and the verification depth are configuration values, so they are read
        from the config here rather than passed separately; the maintenance allow-list is the
        maintenance list resolved by the same rule as the runtime one.
        """
        self._config = config
        self._socket_path = socket_path
        self._maintenance_socket_path = (
            maintenance_socket_path or f"{socket_path}{MAINTENANCE_SOCKET_SUFFIX}"
        )
        self._peer_reader = peer_reader
        self._store_factory = store_factory
        self._maintenance_factory = maintenance_factory
        self._allowed = effective_allowed_uids(config)
        self._maintenance_allowed = effective_uids(config.maintenance_allowed_uids)
        self._thresholds = thresholds or thresholds_from_config(config)
        self._window = window or capacity.Window()
        self._state: CapacityLevel | None = None
        self._tracker = RevalidationTracker()
        self._reading: capacity.Reading | None = None
        self._sampler: asyncio.Task[None] | None = None
        self._last_commit_time: float | None = None
        self._queue: queue.Queue[_Request | _MaintenanceJob | None] = queue.Queue(
            maxsize=config.queue_bound
        )
        self._ready = threading.Event()
        self._store_error: BaseException | None = None
        self._store_open = False
        self._worker: threading.Thread | None = None
        self._server: asyncio.Server | None = None
        self._maintenance_server: asyncio.Server | None = None

    # -- worker ---------------------------------------------------------------

    def _run_worker(self) -> None:
        """Own both connections: open them here, serve jobs in order, close on exit."""
        try:
            ensure_store_not_lost(self._config.store_path)
            store = self._store_factory(self._config.store_path)
            maintenance = self._maintenance_factory(self._config.store_path)
        except Exception as exc:  # noqa: BLE001 — re-raised by start(), never swallowed
            self._store_error = exc
            self._ready.set()
            return
        try:
            # REQ-004: the bounded window is proved before the process serves anything.
            integrity.verify_recent(
                maintenance.connection,
                startup_depth=self._config.startup_verify_events,
            )
        except Exception as exc:  # noqa: BLE001 — re-raised by start(), never swallowed
            self._store_error = exc
            maintenance.close()
            store.close()
            self._ready.set()
            return
        self._store_open = True
        self._ready.set()
        try:
            while True:
                item = self._queue.get()
                if item is None:
                    break
                if not item.future.set_running_or_notify_cancel():
                    continue  # the requester gave up before the job started
                try:
                    if isinstance(item, _MaintenanceJob):
                        item.future.set_result(self._execute(store, maintenance, item))
                    else:
                        item.future.set_result(store.append(item.event))
                except Exception as exc:  # noqa: BLE001 — returned to the requester
                    self._log_store_failure(item, exc)
                    item.future.set_exception(exc)
                else:
                    self._record_commit(item.enqueued_at)
        finally:
            self._store_open = False
            maintenance.close()
            store.close()

    # -- capacity -------------------------------------------------------------

    def _record_commit(self, enqueued_at: float) -> None:
        """Record the latency the client waited on and the time of the commit (REQ-001)."""
        self._window.add((time.monotonic() - enqueued_at) * 1000.0)
        self._last_commit_time = time.time()

    def _sample(self) -> capacity.Reading:
        """Take one reading and publish the state it classifies to.

        Runs on an executor thread because `stat` and `disk_usage` can block the loop.
        """
        reading = capacity.sample(
            self._config.store_path,
            queue_depth=self._queue.qsize(),
            last_commit_time=self._last_commit_time,
            window=self._window,
        )
        self._reading = reading
        decision = capacity.classify(reading, self._thresholds)
        # A Writer that is serving has passed its startup verification, so the integrity
        # confirmation of the revalidation rule holds.
        self._state = self._tracker.record(
            _CAPACITY_STORE, decision.state, integrity_ok=True
        )
        return reading

    async def _sampling_task(self) -> None:
        """Sample at the configured interval until the stop path cancels it (REQ-001)."""
        while True:
            await asyncio.sleep(self._config.sampling_interval_seconds)
            await asyncio.to_thread(self._sample)

    # -- lifecycle ------------------------------------------------------------

    async def start(self) -> None:
        """Open both connections in the worker, then start listening on both sockets.

        A store that fails its identity check, or a chain that fails the bounded startup
        verification, re-raises its typed error here, before any socket exists.
        """
        self._worker = threading.Thread(
            target=self._run_worker, name="audit-writer-store", daemon=True
        )
        self._worker.start()
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self._ready.wait)
        if self._store_error is not None:
            raise self._store_error
        # The first reading is taken before the socket accepts, so the first `status`
        # reply is never empty (AC-1).
        await asyncio.to_thread(self._sample)
        self._sampler = asyncio.create_task(self._sampling_task())
        self._server = await asyncio.start_unix_server(
            self._handle_connection, path=self._socket_path
        )
        pathlib.Path(self._socket_path).chmod(0o600)
        self._maintenance_server = await asyncio.start_unix_server(
            self._handle_maintenance_connection, path=self._maintenance_socket_path
        )
        pathlib.Path(self._maintenance_socket_path).chmod(0o600)

    async def stop(self) -> None:
        """Stop accepting on both sockets, drain queued jobs, then close the connections.

        The listeners close first, the worker commits everything already queued while
        the connections can still carry the replies, and only then are the remaining
        client connections closed (a persistent client would otherwise keep
        `wait_closed` waiting forever).
        """
        loop = asyncio.get_running_loop()
        if self._sampler is not None:
            self._sampler.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._sampler
            self._sampler = None
        servers = [self._server, self._maintenance_server]
        self._server = None
        self._maintenance_server = None
        for server in servers:
            if server is not None:
                server.close()
        if self._worker is not None:
            await loop.run_in_executor(None, self._queue.put, None)
            await loop.run_in_executor(None, self._worker.join)
            self._worker = None
            await asyncio.sleep(0.05)  # let handlers send the replies of drained jobs
        for server in servers:
            if server is not None:
                server.close_clients()
                await server.wait_closed()
        # The maintenance socket file is removed here; the runtime socket file is removed
        # by the entry point, which owns the lifecycle for both paths.
        with contextlib.suppress(FileNotFoundError):
            pathlib.Path(self._maintenance_socket_path).unlink()

    def status_snapshot(self) -> dict[str, Any]:
        """Store state and queue depth, as served to a `status` request."""
        return proto.ok_reply(
            store_open=self._store_open,
            queue_depth=self._queue.qsize(),
            protocol_version=proto.PROTOCOL_VERSION,
            capacity_state=None if self._state is None else self._state.value,
            readings=dataclasses.asdict(self._reading)
            if self._reading is not None
            else {},
        )

    # -- connections ----------------------------------------------------------

    async def _send(
        self,
        writer: asyncio.StreamWriter,
        payload: dict[str, Any],
        max_frame_bytes: int,
    ) -> None:
        """Encode one reply with the limit of the socket it is written to (AC-3)."""
        writer.write(proto.encode_frame(payload, max_frame_bytes))
        await writer.drain()

    async def _handle_connection(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        sock = writer.get_extra_info("socket")
        try:
            uid = self._peer_reader(sock)
        except OSError:
            writer.close()
            return
        identity = peer_identity(uid)
        authorized = uid in self._allowed
        # The runtime socket keeps `max_frame_bytes` on both directions, so the runtime
        # boundary does not widen (AC-3).
        limit = self._config.max_frame_bytes

        async def respond(frame: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            if not authorized:
                return proto.error_reply(proto.ERR_UNAUTHORIZED), False
            return await self._dispatch(frame, identity), True

        await self._serve_frames(
            reader,
            writer,
            limit,
            respond,
            "audit writer connection closed by the peer",
        )

    async def _handle_maintenance_connection(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        """Serve the maintenance socket; the allow-list is read before any request is."""
        sock = writer.get_extra_info("socket")
        try:
            uid = self._peer_reader(sock)
        except OSError:
            writer.close()
            return
        # The maintenance socket uses its own configured limit in both directions: a full-cap
        # reply is inside it (REQ-003), so the reply a query can produce is also a reply the
        # socket can deliver. The runtime socket keeps `max_frame_bytes` (AC-3).
        limit = self._config.maintenance_frame_bytes
        if uid not in self._maintenance_allowed:
            await self._send(writer, proto.error_reply(proto.ERR_UNAUTHORIZED), limit)
            writer.close()
            return

        async def respond(frame: dict[str, Any]) -> tuple[dict[str, Any], bool]:
            return await self._maintenance_dispatch(frame), True

        await self._serve_frames(
            reader,
            writer,
            limit,
            respond,
            "audit writer maintenance connection closed by the peer",
        )

    async def _serve_frames(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        limit: int,
        respond: Responder,
        closed_message: str,
    ) -> None:
        """Answer frames until `respond` or a framing error ends the connection; close it."""
        try:
            while True:
                try:
                    frame = await proto.read_frame(reader, limit)
                except proto.FrameTooLargeError:
                    await self._send(
                        writer, proto.error_reply(proto.ERR_FRAME_TOO_LARGE), limit
                    )
                    break
                except proto.ProtocolError:
                    if reader.at_eof():
                        break
                    await self._send(
                        writer, proto.error_reply(proto.ERR_BAD_REQUEST), limit
                    )
                    break
                reply, keep_open = await respond(frame)
                await self._send(writer, reply, limit)
                if not keep_open:
                    break
        except ConnectionError, OSError:
            logger.debug(closed_message)
        finally:
            writer.close()

    async def _dispatch(self, frame: dict[str, Any], identity: str) -> dict[str, Any]:
        kind = frame.get("kind")
        if kind == proto.KIND_HELLO:
            return proto.ok_reply(
                identity=identity, protocol_version=proto.PROTOCOL_VERSION
            )
        if kind == proto.KIND_STATUS:
            return self.status_snapshot()
        if kind == proto.KIND_APPEND:
            return await self._append(frame, identity)
        # AC-2: a maintenance kind is outside the runtime vocabulary, so it is refused here.
        return proto.error_reply(proto.ERR_BAD_REQUEST)

    def _timeout_code(self, future: Future) -> str:
        """Classify a timed-out request by whether the job had already started.

        A cancelled future means the worker never ran the job, so the record can
        not appear and the refusal stays `store_refused`; a job that was already
        running may still commit, so the outcome is unknown (REQ-003, AC-4). Appends
        and maintenance jobs share the rule.
        """
        return (
            proto.ERR_STORE_REFUSED if future.cancelled() else proto.ERR_APPEND_UNKNOWN
        )

    async def _append(self, frame: dict[str, Any], identity: str) -> dict[str, Any]:
        payload = {key: value for key, value in frame.items() if key != "kind"}
        try:
            event = proto.event_from_payload(payload)
        except proto.ProtocolError:
            return proto.error_reply(proto.ERR_BAD_REQUEST)
        try:
            validate_event(event)
        except ValueError:
            return proto.error_reply(proto.ERR_INVALID_EVENT)
        event = dataclasses.replace(event, actor_id_hash=actor_hash(identity))
        # A saturated queue keeps its own reply, so the full check comes first: REQ-003 says
        # a full queue answers `queue_full` even while the store is critical.
        if self._queue.full():
            self._window.count_busy()
            return proto.error_reply(proto.ERR_QUEUE_FULL)
        if is_intent(event) and self._state == CapacityLevel.CRITICAL:
            # The completion record of an operation that already ran is never refused, so
            # only an intent record is refused here (REQ-003, AC-3).
            return proto.error_reply(proto.ERR_CAPACITY_CRITICAL)
        request = _Request(event=event, future=Future())
        try:
            self._queue.put_nowait(request)
        except queue.Full:
            self._window.count_busy()
            return proto.error_reply(proto.ERR_QUEUE_FULL)
        try:
            record_hash = await asyncio.wait_for(
                asyncio.wrap_future(request.future),
                timeout=self._config.request_timeout_seconds,
            )
        except TimeoutError:
            self._window.count_timeout()
            return proto.error_reply(self._timeout_code(request.future))
        except AuditPersistedDuplicateError as exc:
            # A resend of a committed event is acknowledged as persisted, not
            # refused (REQ-003, AC-3).
            return proto.ok_reply(
                record_hash=exc.record_hash, **{proto.FIELD_PERSISTED: True}
            )
        except Exception:  # noqa: BLE001 — a store failure is a typed refusal
            return proto.error_reply(proto.ERR_STORE_REFUSED)
        return proto.ok_reply(record_hash=record_hash)

    async def _maintenance_dispatch(self, frame: dict[str, Any]) -> dict[str, Any]:
        """Route one maintenance request to the worker that owns the maintenance connection.

        A runtime kind cannot be routed here: `parse_maintenance_request` refuses a kind
        outside the maintenance vocabulary, which is the AC-2 refusal for `append`. A full
        queue answers `queue_full` for a maintenance job exactly as it does for an append.
        """
        try:
            request = mp.parse_maintenance_request(frame)
        except proto.ProtocolError:
            return proto.error_reply(proto.ERR_BAD_REQUEST)
        job = _MaintenanceJob(
            request=request, job_id=str(uuid.uuid4()), future=Future()
        )
        try:
            self._queue.put_nowait(job)
        except queue.Full:
            return proto.error_reply(proto.ERR_QUEUE_FULL)
        try:
            reply = await asyncio.wait_for(
                asyncio.wrap_future(job.future),
                timeout=self._config.request_timeout_seconds,
            )
        except TimeoutError:
            # A started job keeps running, so only a cancelled one is a refusal.
            logger.warning("maintenance %s timed out", request.kind)
            return proto.error_reply(self._timeout_code(job.future))
        except mp.PartialEffectError:
            # The job may have changed state, so it is not a refusal.
            return proto.error_reply(proto.ERR_APPEND_UNKNOWN)
        except Exception:  # noqa: BLE001 — a store failure is a typed refusal
            return proto.error_reply(proto.ERR_STORE_REFUSED)
        return reply

    def _log_store_failure(
        self, item: _Request | _MaintenanceJob, exc: Exception
    ) -> None:
        """Record why the worker's job failed; the reply to the client names no cause.

        Logged on the worker, so a job that fails after its requester timed out is
        recorded too. Only `AuditStoreError` text is logged: it names no event
        content, while another exception's message might.
        """
        if isinstance(exc, AuditPersistedDuplicateError):
            return  # a resend of a committed event is a success, not a failure
        kind = item.request.kind if isinstance(item, _MaintenanceJob) else "append"
        detail = str(exc) if isinstance(exc, AuditStoreError) else ""
        if isinstance(exc, mp.PartialEffectError):
            # The fixed message plus the cause's class: no event content.
            detail = f"{exc} ({type(exc.__cause__).__name__})"
        logger.error("audit store %s failed: %s %s", kind, type(exc).__name__, detail)

    def _execute(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        """Run one job on the maintenance connection; the algorithms are not here."""
        # An unrecognized kind raises here, which the worker answers as a store refusal.
        run = {
            mp.KIND_PURGE: self._run_purge,
            mp.KIND_VERIFY: self._run_verify,
            mp.KIND_HOLD: self._run_hold,
            mp.KIND_RELEASE: self._run_release,
            mp.KIND_QUERY: self._run_query,
            mp.KIND_EXPORT: self._run_export,
            mp.KIND_RESOLVE: self._run_resolve,
            mp.KIND_BACKUP: self._run_backup,
        }[job.request.kind]
        return run(store, maintenance, job)

    def _run_purge(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        results = retention.run_purge(
            maintenance.connection,
            append=store.append,
            retention_days=self._config.retention_days,
            batch_rows=self._config.batch_rows,
            run_id=job.job_id,
            stream_id=job.request.stream_id or None,
        )
        return mp.maintenance_reply(
            mp.KIND_PURGE,
            deleted=sum(result.deleted for result in results),
            blocked=sum(result.blocked for result in results),
            batches=sum(result.batches for result in results),
            findings=[],
        )

    def _run_verify(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        conn = maintenance.connection
        stream_id = job.request.stream_id
        findings = (
            integrity.verify_stream(conn, stream_id)
            if stream_id
            else integrity.verify_all(conn)
        )
        return mp.maintenance_reply(
            mp.KIND_VERIFY,
            findings=[dataclasses.asdict(finding) for finding in findings],
        )

    def _run_hold(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        # The protocol requires the scope only, so an unnamed hold takes the job's id.
        retention.create_hold(
            maintenance.connection,
            hold_id=job.request.hold_id or job.job_id,
            scope=job.request.scope,
        )
        return mp.maintenance_reply(mp.KIND_HOLD, created=1)

    def _run_release(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        return mp.maintenance_reply(
            mp.KIND_RELEASE,
            released=retention.release_hold(
                maintenance.connection, hold_id=job.request.hold_id
            ),
        )

    def _run_query(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        query = maintenance_query.run_query(
            maintenance.connection,
            append=store.append,
            config=self._config,
            request=job.request,
        )
        return mp.maintenance_reply(
            mp.KIND_QUERY, rows=query.rows, truncated=query.truncated
        )

    def _run_export(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        export = maintenance_export.run_export(
            maintenance.connection,
            append=store.append,
            config=self._config,
            request=job.request,
            run_id=job.job_id,
        )
        # The reply is the manifest, not the rows: `rows` is the query projection and cannot
        # carry the export projection's `details_json` (owner decision of 2026-12-08).
        return mp.maintenance_reply(mp.KIND_EXPORT, manifest=export.manifest)

    def _run_resolve(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        result = maintenance_resolve.run_resolve(
            maintenance.connection, append=store.append, request=job.request
        )
        return mp.maintenance_reply(mp.KIND_RESOLVE, resolved=result.resolved)

    def _run_backup(
        self, store: AuditStore, maintenance: MaintenanceStore, job: _MaintenanceJob
    ) -> dict[str, Any]:
        return mp.maintenance_reply(
            mp.KIND_BACKUP,
            manifest=maintenance_backup.run_backup(
                maintenance,
                append=store.append,
                config=self._config,
                request=job.request,
                run_id=job.job_id,
            ).manifest,
        )
