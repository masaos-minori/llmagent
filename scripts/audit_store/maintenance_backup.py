"""scripts/audit_store/maintenance_backup.py — The verified backup path.

A backup copies the live store through the SQLite online backup API into a staging file,
verifies that copy, and only then accepts it into the configured backup root (REQ-005, AC-1).
The staging file lives outside the backup root, so a failed verification leaves nothing behind
inside the root: the directory only ever holds verified generations.

Verification is three ordered steps (REQ-006): the copy's identity row against the live store's
stamped identity, the whole hash chain through `integrity.verify_all()`, and every stream head
against the live store's. The installation-marker rule is not applied here, because one marker
belongs to the live store's parent directory and a generation would read the marker of whatever
directory holds it; identity for a generation is the row comparison.

The copy connection carries the maintenance authorizer, so the backup path keeps the same
capability boundary as the rest of the maintenance surface: `backup()` itself issues no
authorizer callback, but a write or an identity stamp on the copy is refused, which is what
keeps a generation from ever being treated as a live store.

The run id is the job id the Writer worker assigns, as `retention.py` receives its own, so the
generation name and the manifest's `backup_id` are the Writer's. One `maintenance_op` record is
appended after acceptance, through the normal append path; the record names the generation as
`path_hash`, because an absolute path cannot enter `details_json`.

Modes are set explicitly rather than through the mode argument alone, because `os.makedirs` and
`os.open` apply the process umask: the root is `0700` and every file inside it is `0600`.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import orjson
from shared.json_utils import dumps, now_iso

from audit_store import integrity
from audit_store.events import AuditEvent, carry_value, detail_value, maintenance_event
from audit_store.identity import StoreIdentity
from audit_store.maintenance_protocol import (
    KIND_BACKUP,
    MaintenanceRequest,
    PartialEffectError,
)
from audit_store.maintenance_store import MaintenanceStore, maintenance_authorizer
from audit_store.writer_config import WriterConfig

OP_BACKUP = "backup"

# Manifest fields (REQ-006), pinned by the companion test.
MANIFEST_FIELDS = frozenset(
    {
        "backup_id",
        "store_uuid",
        "generation",
        "user_version",
        "schema_fingerprint",
        "row_count",
        "verified_at",
        "source_store_path_hash",
    }
)

DIRECTORY_MODE = 0o700
FILE_MODE = 0o600

# A generation is `<backup_id>.sqlite` with `<backup_id>.manifest.json` beside it.
GENERATION_SUFFIX = ".sqlite"
MANIFEST_SUFFIX = ".manifest.json"
STAGING_PREFIX = "audit-backup-"

IDENTITY_QUERY = (
    "SELECT store_uuid, generation, schema_fingerprint FROM store_meta WHERE id = 1"
)
_HEADS_QUERY = (
    "SELECT stream_id, last_event_seq, last_record_hash FROM audit_stream_heads "
    "ORDER BY stream_id"
)


class BackupError(RuntimeError):
    """A backup run that verification refused, or a name outside the configured root."""


@dataclass(frozen=True)
class BackupResult:
    """One accepted generation, the manifest that describes it, and what retention removed."""

    backup_id: str
    path: str
    manifest: dict[str, str | int]
    removed: list[str] = field(default_factory=list)


def ensure_backup_root(root: str) -> Path:
    """Create the backup root with owner-only permissions, or confirm the existing one."""
    root_path = Path(root)
    Path(root_path).mkdir(mode=DIRECTORY_MODE, exist_ok=True, parents=True)
    Path(root_path).chmod(DIRECTORY_MODE)
    return root_path


def generation_path(root: Path, backup_id: str, suffix: str) -> Path:
    """One generation's file inside the root, refused when the name would leave it."""
    name = f"{backup_id}{suffix}"
    target = root / name
    if target.name != name or target.parent != root:
        raise BackupError("generation name would fall outside the configured root")
    return target


def open_granted(path: Path) -> sqlite3.Connection:
    """A connection that keeps the maintenance capability boundary without identity stamping.

    Read stays on the granted set, `store_meta` included, and every write is refused, so neither
    the backup path nor the restore path can stamp an identity onto a generation. `MaintenanceStore`
    cannot be used for this because it runs `verify_identity()` before the authorizer. Used by
    `scripts/audit_store/maintenance_restore.py` in the same way.
    """
    conn = sqlite3.connect(str(path), isolation_level=None)
    conn.set_authorizer(maintenance_authorizer)
    return conn


def copy_identity(conn: sqlite3.Connection) -> tuple[str, int, int, str]:
    """The copy's identity row plus its `PRAGMA user_version`, as the manifest records them."""
    row = conn.execute(IDENTITY_QUERY).fetchone()
    if row is None:
        raise BackupError("the copy carries no store_meta identity row")
    user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    return str(row[0]), int(row[1]), user_version, str(row[2])


def stream_heads(conn: sqlite3.Connection) -> dict[str, tuple[int, str]]:
    """Head sequence and last record hash per stream, for the copy and the live store."""
    return {
        str(row[0]): (int(row[1]), str(row[2])) for row in conn.execute(_HEADS_QUERY)
    }


def verify_copy(
    copy: sqlite3.Connection, live: sqlite3.Connection, expected: StoreIdentity
) -> None:
    """Verify a copy before it is accepted, in the order REQ-006 states (AC-1).

    The marker rule is not used: `expected` is the live store's stamped identity, so a copy is
    never treated as a live store. Any failing step raises before the copy is moved.
    """
    store_uuid, generation, user_version, fingerprint = copy_identity(copy)
    if (store_uuid, generation, user_version, fingerprint) != (
        expected.store_uuid,
        expected.generation,
        expected.user_version,
        expected.schema_fingerprint,
    ):
        raise BackupError(
            f"copy identity does not match the live store's stamp: "
            f"{store_uuid}/{generation}/{user_version}/{fingerprint}"
        )
    findings = integrity.verify_all(copy)
    if findings:
        raise BackupError(
            f"copy chain verification refused: {len(findings)} finding(s), first: "
            f"{findings[0].stream_id}/{findings[0].event_seq}/{findings[0].reason}"
        )
    # The single worker thread owns both connections, so no append can move a live head during
    # the run and the comparison is exact rather than a prefix check.
    if stream_heads(copy) != stream_heads(live):
        raise BackupError("copy stream heads do not match the live store")


def build_manifest(
    copy: sqlite3.Connection, backup_id: str, source_path: str
) -> dict[str, str | int]:
    """The manifest for one verified copy, written after verification and never before it."""
    store_uuid, generation, user_version, fingerprint = copy_identity(copy)
    manifest: dict[str, str | int] = {
        "backup_id": backup_id,
        "store_uuid": store_uuid,
        "generation": generation,
        "user_version": user_version,
        "schema_fingerprint": fingerprint,
        "row_count": int(
            copy.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        ),
        "verified_at": now_iso(),
        "source_store_path_hash": carry_value(source_path),
    }
    if set(manifest) != MANIFEST_FIELDS:
        raise BackupError(f"manifest fields outside the contract: {sorted(manifest)}")
    return manifest


def write_manifest(path: Path, manifest: dict[str, str | int]) -> None:
    """Write the manifest with the explicit file mode rather than a default-umask write."""
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, FILE_MODE)
    try:
        os.fchmod(fd, FILE_MODE)
    except OSError:
        os.close(fd)
        raise
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
        handle.write(dumps(manifest))


def read_manifest(path: Path) -> dict[str, Any] | None:
    """The manifest as an object, or None when it cannot be read: such a generation stays."""
    try:
        value = orjson.loads(path.read_bytes())
    except OSError, ValueError:
        return None
    return value if isinstance(value, dict) else None


def enforce_retention(root: Path, limit: int) -> list[str]:
    """Remove the oldest verified generations beyond `limit` (REQ-005, the Writer does it).

    A generation whose manifest cannot be read is never removed, so evidence is not dropped by a
    manifest failure; it is not counted either, because retention orders generations by the
    `verified_at` the manifest carries.
    """
    entries: list[tuple[str, str]] = []
    for generation in sorted(root.glob(f"*{GENERATION_SUFFIX}")):
        manifest = read_manifest(root / f"{generation.stem}{MANIFEST_SUFFIX}")
        if manifest is None:
            continue
        verified_at = manifest.get("verified_at")
        backup_id = manifest.get("backup_id") or generation.stem
        if isinstance(verified_at, str) and verified_at:
            entries.append((verified_at, str(backup_id)))
    entries.sort()
    removed: list[str] = []
    for _, backup_id in entries[: max(0, len(entries) - limit)]:
        generation_path(root, backup_id, GENERATION_SUFFIX).unlink()
        generation_path(root, backup_id, MANIFEST_SUFFIX).unlink(missing_ok=True)
        removed.append(backup_id)
    return removed


def run_backup(
    maintenance: MaintenanceStore,
    *,
    append: Callable[[AuditEvent], str],
    config: WriterConfig,
    request: MaintenanceRequest,
    run_id: str,
) -> BackupResult:
    """Stage, verify, accept, and retain one generation, then append its record.

    Nothing enters the backup root until all three verification steps pass, so a refused run
    creates neither a generation, nor a manifest, nor a record. The staging file stays outside
    the root, where a failed verification leaves it.
    """
    if request.kind != KIND_BACKUP:
        raise BackupError(f"kind is not the backup kind: {request.kind!r}")
    if not run_id:
        raise BackupError("run id cannot name a generation")
    staging_dir = Path(tempfile.mkdtemp(prefix=STAGING_PREFIX))
    staged = staging_dir / f"{run_id}{GENERATION_SUFFIX}"
    copy = open_granted(staged)
    published: Path | None = None
    try:
        maintenance.connection.backup(copy)
        verify_copy(copy, maintenance.connection, maintenance.identity)
        manifest = build_manifest(copy, run_id, maintenance.identity.path)
        root = ensure_backup_root(config.backup_dir)
        generation = generation_path(root, run_id, GENERATION_SUFFIX)
        # `shutil.move` rather than `os.rename`: the staging root and the backup root can sit on
        # different filesystems, where rename raises EXDEV. The staged file carries the mode the
        # copy connection created it with, so the mode is set again after the move.
        published = generation
        shutil.move(str(staged), str(generation))
        Path(generation).chmod(FILE_MODE)
        write_manifest(root / f"{run_id}{MANIFEST_SUFFIX}", manifest)
        removed = enforce_retention(root, config.backup_generations)
        result = BackupResult(
            backup_id=run_id, path=str(generation), manifest=manifest, removed=removed
        )
    except Exception as exc:
        if published is not None and published.exists():
            raise PartialEffectError(
                "backup failed after publishing its generation"
            ) from exc
        raise
    finally:
        copy.close()
        shutil.rmtree(staging_dir, ignore_errors=True)
    try:
        append(
            maintenance_event(
                {
                    "op": detail_value(OP_BACKUP),
                    "backup_id": detail_value(run_id),
                    "rows_returned": detail_value(manifest["row_count"]),
                    "path_hash": carry_value(result.path),
                    "format": detail_value(""),
                    "truncated": detail_value(""),
                },
            )
        )
    except Exception as exc:
        raise PartialEffectError(
            "backup failed after publishing its generation"
        ) from exc
    return result
