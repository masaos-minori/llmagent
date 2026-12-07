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
"""

from __future__ import annotations

import asyncio
import dataclasses
import hashlib
import logging
import os
import queue
import socket
import struct
import threading
from collections.abc import Callable
from concurrent.futures import Future
from typing import Any

from audit_store import ipc_protocol as proto
from audit_store.events import AuditEvent, validate_event
from audit_store.identity import AuditStoreIdentityError, marker_path
from audit_store.store import AuditStore
from audit_store.writer_config import WriterConfig, effective_allowed_uids

logger = logging.getLogger(__name__)

PeerReader = Callable[[socket.socket], int]
StoreFactory = Callable[[str], AuditStore]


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
    if not os.path.exists(store_path) and marker_path(store_path).exists():
        raise AuditStoreIdentityError(
            "lost",
            "the store file is missing while its installation marker exists; "
            "refused, never recreated",
        )


@dataclasses.dataclass
class _Request:
    event: AuditEvent
    future: Future[str]


class AuditWriterServer:
    """Unix socket server in front of one append-only store worker."""

    def __init__(
        self,
        config: WriterConfig,
        socket_path: str,
        *,
        peer_reader: PeerReader = peer_uid,
        store_factory: StoreFactory = AuditStore,
    ) -> None:
        """Bind the server to its configuration, socket path and collaborators."""
        self._config = config
        self._socket_path = socket_path
        self._peer_reader = peer_reader
        self._store_factory = store_factory
        self._allowed = effective_allowed_uids(config)
        self._queue: queue.Queue[_Request | None] = queue.Queue(
            maxsize=config.queue_bound
        )
        self._ready = threading.Event()
        self._store_error: BaseException | None = None
        self._store_open = False
        self._worker: threading.Thread | None = None
        self._server: asyncio.Server | None = None

    # -- worker ---------------------------------------------------------------

    def _run_worker(self) -> None:
        """Own the store: open it here, commit requests in order, close on exit."""
        try:
            ensure_store_not_lost(self._config.store_path)
            store = self._store_factory(self._config.store_path)
        except Exception as exc:  # noqa: BLE001 — re-raised by start(), never swallowed
            self._store_error = exc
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
                    continue  # the requester gave up before the commit started
                try:
                    item.future.set_result(store.append(item.event))
                except Exception as exc:  # noqa: BLE001 — returned to the requester
                    item.future.set_exception(exc)
        finally:
            self._store_open = False
            store.close()

    # -- lifecycle ------------------------------------------------------------

    async def start(self) -> None:
        """Open the store in the worker, then start listening.

        A store that fails its identity check re-raises its typed error here, before
        any socket exists.
        """
        self._worker = threading.Thread(
            target=self._run_worker, name="audit-writer-store", daemon=True
        )
        self._worker.start()
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, self._ready.wait)
        if self._store_error is not None:
            raise self._store_error
        self._server = await asyncio.start_unix_server(
            self._handle_connection, path=self._socket_path
        )
        os.chmod(self._socket_path, 0o600)

    async def stop(self) -> None:
        """Stop accepting, drain queued requests, then close the open connections.

        The listener closes first, the worker commits everything already queued while
        the connections can still carry the replies, and only then are the remaining
        client connections closed (a persistent client would otherwise keep
        `wait_closed` waiting forever).
        """
        loop = asyncio.get_running_loop()
        server, self._server = self._server, None
        if server is not None:
            server.close()
        if self._worker is not None:
            await loop.run_in_executor(None, self._queue.put, None)
            await loop.run_in_executor(None, self._worker.join)
            self._worker = None
            await asyncio.sleep(
                0.05
            )  # let handlers send the replies of drained requests
        if server is not None:
            server.close_clients()
            await server.wait_closed()

    def status_snapshot(self) -> dict[str, Any]:
        """Store state and queue depth, as served to a `status` request."""
        return proto.ok_reply(
            store_open=self._store_open,
            queue_depth=self._queue.qsize(),
            protocol_version=proto.PROTOCOL_VERSION,
        )

    # -- connections ----------------------------------------------------------

    async def _send(
        self, writer: asyncio.StreamWriter, payload: dict[str, Any]
    ) -> None:
        writer.write(proto.encode_frame(payload, self._config.max_frame_bytes))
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
        try:
            while True:
                try:
                    frame = await proto.read_frame(reader, self._config.max_frame_bytes)
                except proto.FrameTooLargeError:
                    await self._send(
                        writer, proto.error_reply(proto.ERR_FRAME_TOO_LARGE)
                    )
                    break
                except proto.ProtocolError:
                    if reader.at_eof():
                        break
                    await self._send(writer, proto.error_reply(proto.ERR_BAD_REQUEST))
                    break
                if not authorized:
                    await self._send(writer, proto.error_reply(proto.ERR_UNAUTHORIZED))
                    break
                await self._send(writer, await self._dispatch(frame, identity))
        except (ConnectionError, OSError):
            logger.debug("audit writer connection closed by the peer")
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
        return proto.error_reply(proto.ERR_BAD_REQUEST)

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
        request = _Request(event=event, future=Future())
        try:
            self._queue.put_nowait(request)
        except queue.Full:
            return proto.error_reply(proto.ERR_QUEUE_FULL)
        try:
            record_hash = await asyncio.wait_for(
                asyncio.wrap_future(request.future),
                timeout=self._config.request_timeout_seconds,
            )
        except Exception:  # noqa: BLE001 — a timeout or store failure is a typed refusal
            return proto.error_reply(proto.ERR_STORE_REFUSED)
        return proto.ok_reply(record_hash=record_hash)
