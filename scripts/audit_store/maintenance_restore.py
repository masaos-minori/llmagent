"""scripts/audit_store/maintenance_restore.py — The offline restore path.

Restore activates one backup generation as the live store (REQ-007). Nothing is touched before
the candidate is validated: the manifest is read, its identity fields are compared with the
candidate's own identity row, and `source_store_path_hash` is compared with the live store path,
which is what makes the candidate a generation of this store rather than a foreign file that
carries a matching identity row.

Restore is offline. It refuses while the maintenance socket answers a connection, because the
Writer holds the store file and the installation-marker relationship, and it refuses a `-wal`
sibling the live store already had when the run started, because those frames belong to the
store being replaced. That refusal is a pre-open step in the caller: the append connection the
offline command opens creates the sidecar itself, so the check cannot run after the open.

The swap is two renames: the live file moves aside to a sibling name, then the candidate is
activated with `os.replace()`, which is atomic on the same filesystem. A failure the module can
name, a verification finding after activation, rolls the original back. An unknown failure
stops with both files present and names them, because the module cannot decide which one the
operator should trust.

The module never stamps an identity and never calls `verify_identity()`, on the candidate or on
the activated file: the installation marker belongs to the live store's parent directory, and a
restored generation carries the same `store_uuid` as the live store by the validation rule. The
record is appended after activation through the caller's `append` callable, as
`scripts/audit_store/retention.py` does, and `event_id` is a fresh `uuid4` because an offline run
has no job id.
"""

from __future__ import annotations

import socket
import sqlite3
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from audit_store import integrity
from audit_store.events import AuditEvent, carry_value, detail_value
from audit_store.maintenance_backup import (
    GENERATION_SUFFIX,
    IDENTITY_QUERY,
    MANIFEST_FIELDS,
    MANIFEST_SUFFIX,
    open_granted,
    read_manifest,
)
from audit_store.writer_config import WriterConfig

SOURCE = "maintenance"
OP_RESTORE = "restore"

PRE_RESTORE_SUFFIX = ".pre-restore"


class RestoreError(RuntimeError):
    """A restore run that validation refused, or a failure named after activation."""


@dataclass(frozen=True)
class RestoreResult:
    """One activated generation, the file it replaced, and what the post-activation check saw."""

    backup_id: str
    store_path: str
    aside_path: str
    rows_returned: int


def validate_candidate(
    config: WriterConfig, backup_id: str
) -> tuple[Path, dict[str, Any]]:
    """The candidate generation and its manifest, refused before any filesystem change (REQ-007).

    The identity fields are compared with the manifest, the manifest's `source_store_path_hash`
    is compared with the live store path, and a candidate with no identity row is refused: this
    module cannot stamp one, so an empty file has nothing to compare.
    """
    root = Path(config.backup_dir)
    candidate = root / f"{backup_id}{GENERATION_SUFFIX}"
    manifest = _load_manifest(root / f"{backup_id}{MANIFEST_SUFFIX}", backup_id)
    if not candidate.is_file():
        raise RestoreError(
            f"generation {backup_id!r} is not in the configured backup root"
        )
    if carry_value(config.store_path) != str(manifest["source_store_path_hash"]):
        raise RestoreError(
            f"generation {backup_id!r} was backed up from another store path; refused"
        )
    _compare_identity(_read_candidate_identity(candidate, backup_id), manifest)
    return candidate, manifest


def _load_manifest(manifest_path: Path, backup_id: str) -> dict[str, Any]:
    """The complete manifest of one generation, or a refusal."""
    manifest = read_manifest(manifest_path)
    if manifest is None:
        raise RestoreError(
            f"manifest for generation {backup_id!r} is missing or unreadable"
        )
    missing = MANIFEST_FIELDS - manifest.keys()
    if missing:
        raise RestoreError(f"manifest is missing fields: {', '.join(sorted(missing))}")
    if any(str(value) == "" for value in manifest.values()):
        raise RestoreError("manifest carries an empty field value")
    return manifest


def _read_candidate_identity(
    candidate: Path, backup_id: str
) -> tuple[str, int, str, int]:
    """The candidate's store_uuid, generation, schema fingerprint and user_version."""
    try:
        conn = open_granted(candidate)
        try:
            try:
                row = conn.execute(IDENTITY_QUERY).fetchone()
            except sqlite3.OperationalError:
                # An empty file has no `store_meta` table at all, which is the same refusal
                # as a table with no identity row: this module cannot stamp one, so it
                # never recreates.
                row = None
            if row is None:
                raise RestoreError(
                    f"generation {backup_id!r} carries no store_meta identity row; "
                    "refused, never recreated"
                )
            user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            return str(row[0]), int(row[1]), str(row[2]), user_version
        finally:
            conn.close()
    except (sqlite3.DatabaseError, TypeError, ValueError) as exc:
        raise RestoreError(
            f"generation {backup_id!r} cannot be read as an audit store: {exc}"
        ) from exc


def _manifest_int(manifest: dict[str, Any], field: str) -> int:
    """One manifest number, or a refusal when it is not a number."""
    try:
        return int(manifest[field])
    except (TypeError, ValueError) as exc:
        raise RestoreError(f"manifest field {field!r} is not a number") from exc


def _compare_identity(
    identity: tuple[str, int, str, int], manifest: dict[str, Any]
) -> None:
    """Refuse a candidate whose identity differs from its manifest."""
    stored_uuid, generation, fingerprint, user_version = identity
    if stored_uuid != str(manifest["store_uuid"]):
        raise RestoreError(
            f"candidate store_uuid {stored_uuid[:8]} does not match the manifest's "
            f"{str(manifest['store_uuid'])[:8]}"
        )
    if generation != _manifest_int(manifest, "generation"):
        raise RestoreError(
            f"candidate generation {generation} does not match the manifest's {manifest['generation']}"
        )
    if user_version != _manifest_int(manifest, "user_version"):
        raise RestoreError(
            f"candidate PRAGMA user_version={user_version} does not match the manifest's "
            f"{manifest['user_version']}; drift is refused, not migrated"
        )
    if fingerprint != str(manifest["schema_fingerprint"]):
        raise RestoreError(
            f"candidate schema fingerprint {fingerprint[:8]} does not match the manifest's "
            f"{str(manifest['schema_fingerprint'])[:8]}"
        )


def refuse_live_writer(socket_path: str) -> None:
    """Refuse while the maintenance socket answers, the liveness check AC-5 names."""
    client = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    try:
        client.settimeout(2.0)
        client.connect(socket_path)
    except OSError:
        return
    finally:
        client.close()
    raise RestoreError(
        f"the maintenance socket {socket_path!r} answers: restore runs only with the Writer stopped"
    )


def refuse_open_wal(store_path: Path) -> None:
    """Refuse a `-wal` sibling the store already had when the run started, its leftover state
    (procedure choice).

    The offline command calls this before it opens the live store: its own append connection would
    create the sidecar, so a check after the open could not tell the run's sidecar from the refusal.
    """
    wal = store_path.with_name(store_path.name + "-wal")
    if wal.exists():
        raise RestoreError(
            f"{wal} exists: a sidecar that belongs to the store being replaced is still present, "
            "so restore refuses before any filesystem change"
        )


def rename_aside(store_path: Path) -> Path:
    """Move the live store to its `.pre-restore` sibling; the original is kept, not deleted."""
    aside = store_path.with_name(store_path.name + PRE_RESTORE_SUFFIX)
    Path(store_path).rename(aside)
    return aside


def activate(candidate: Path, store_path: Path) -> None:
    """Swap the candidate into the live path atomically on the same filesystem."""
    Path(candidate).replace(store_path)


def verify_activated(store_path: Path) -> tuple[list[integrity.Finding], int]:
    """The post-activation check: the chain walk and the row count, nothing else."""
    conn = open_granted(store_path)
    try:
        findings = integrity.verify_all(conn)
        rows = int(conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0])
    finally:
        conn.close()
    return findings, rows


def rollback(aside_path: Path, store_path: Path) -> Path:
    """Put the pre-restore file back at the live path."""
    Path(aside_path).replace(store_path)
    return store_path


def run_restore(
    config: WriterConfig,
    backup_id: str,
    append: Callable[[AuditEvent], str],
    socket_path: str,
) -> RestoreResult:
    """Validate, swap, verify, and append the record for one offline restore (REQ-007).

    The socket path is passed by the caller because importing `MAINTENANCE_SOCKET_SUFFIX` from
    `scripts/audit_store/writer_server.py` here would create an import cycle.
    """
    candidate, _ = validate_candidate(config, backup_id)
    store_path = Path(config.store_path)
    refuse_live_writer(socket_path)

    aside_path = rename_aside(store_path)
    try:
        activate(candidate, store_path)
    except OSError as exc:
        rollback(aside_path, store_path)
        raise RestoreError(
            f"activation refused before the swap; the original is back at {store_path}: {exc}"
        ) from exc

    try:
        findings, rows = verify_activated(store_path)
    except sqlite3.Error as exc:
        raise RestoreError(
            f"unknown failure after activation; both files are preserved: activated={store_path}, "
            f"original={aside_path}"
        ) from exc
    if findings:
        rollback(aside_path, store_path)
        raise RestoreError(
            f"post-activation verification refused ({findings[0].reason} at stream "
            f"{findings[0].stream_id} sequence {findings[0].event_seq}); rolled back to {aside_path}"
        )

    result = RestoreResult(
        backup_id=backup_id,
        store_path=str(store_path),
        aside_path=str(aside_path),
        rows_returned=rows,
    )
    append(
        AuditEvent(
            event_id=str(uuid.uuid4()),
            event_type="maintenance_op",
            occurred_at=time.time(),
            source=SOURCE,
            outcome="ok",
            details_json={
                "op": detail_value(OP_RESTORE),
                "backup_id": detail_value(backup_id),
                "path_hash": carry_value(store_path),
                "rows_returned": detail_value(rows),
                "format": detail_value(""),
                "truncated": detail_value(""),
            },
        )
    )
    return result
