"""scripts/audit_store/identity.py — Store identity for the audit store.

Store UUID, generation, `PRAGMA user_version`, schema fingerprint, and the
installation marker, with refusal states that fire before any modification
(REQ-005). The pattern follows `scripts/shared/mcp_dedup_schema.py` but is
re-implemented here; the mcp_dedup modules are not imported (the audit store
defines its own authority, `docs/41_db/db_10_audit_store.md`).

Refusal vocabulary (recorded in
`docs/41_db/db_09_mcp_dedup_and_execution_snapshot.md`): `lost`, `replaced`,
`legacy_or_unverified`, `schema_mismatch`, `identity_mismatch`. A refused store
is never silently recreated or migrated; the operator runbook in
`docs/41_db/db_10_audit_store.md` resolves it. No file is changed on refusal;
the refusal is the whole behavior.

The `user_version` is 2, stamped at creation only; there is no migration
runner for the audit store. Identity check runs on every open and refuses
before any write.
"""

from __future__ import annotations

import hashlib
import sqlite3
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

import orjson
from shared.schema_fingerprint import Fingerprint, assert_matches, expected_fingerprint

from audit_store.ddl import AUDIT_CANONICAL_DDL, AUDIT_USER_VERSION

REFUSAL_STATES = frozenset(
    {
        "lost",
        "replaced",
        "legacy_or_unverified",
        "schema_mismatch",
        "identity_mismatch",
    }
)

_INSTALL_MARKER_NAME = ".audit_store_installed"


class AuditStoreIdentityError(RuntimeError):
    """Refusal raised before any modification of a persisted audit store."""

    def __init__(self, state: str, message: str) -> None:
        if state not in REFUSAL_STATES:
            raise ValueError(f"unknown refusal state: {state!r}")
        self.state = state
        super().__init__(f"{state}: {message}")


@dataclass(frozen=True)
class StoreIdentity:
    """Identity read from (or stamped onto) a persisted audit store."""

    path: str
    store_uuid: str
    generation: int
    user_version: int
    schema_fingerprint: str


def fingerprint_text(fingerprint: Fingerprint) -> str:
    """Store the fingerprint as text: SHA-256 over its canonical JSON."""
    return hashlib.sha256(
        orjson.dumps(fingerprint, default=list, option=orjson.OPT_SORT_KEYS)
    ).hexdigest()


def marker_path(db_path: str) -> Path:
    """Installation marker path beside the store file."""
    return Path(db_path).parent / _INSTALL_MARKER_NAME


# The installation marker holds the store UUID and the generation, one per line
_MARKER_LINES = 2


def _read_marker(path: Path) -> tuple[str, int] | None:
    """Read (store_uuid, generation) from the installation marker."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    if len(lines) < _MARKER_LINES:
        return None
    return lines[0], int(lines[1])


def verify_identity(conn: sqlite3.Connection, db_path: str) -> StoreIdentity:
    """Stamp a fresh store or compare the existing stamp on open (REQ-005).

    Runs on every open and refuses before any write. Returns the identity on
    `healthy`; raises AuditStoreIdentityError naming the refusal state and the
    file path on drift, a missing stamp, or a stamp naming a different store.
    """
    has_meta = (
        conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='store_meta'"
        ).fetchone()
        is not None
    )
    if not has_meta:
        # A pre-change or empty file with any table is never
        # first_initialization and never healthy (REQ-006): the stamp branch
        # runs only for a fresh store, nothing in sqlite_master yet.
        any_table = (
            conn.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone()
            is not None
        )
        if not any_table:
            return _stamp_fresh_store(conn, db_path)
        raise AuditStoreIdentityError(
            "legacy_or_unverified",
            f"the file carries tables but no store_meta identity row (pre-change or "
            f"unverifiable shape); refused, never recreated. File: {db_path}",
        )

    user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
    if user_version != AUDIT_USER_VERSION:
        raise AuditStoreIdentityError(
            "schema_mismatch",
            f"PRAGMA user_version={user_version} does not match the identity stamp "
            f"{AUDIT_USER_VERSION}; drift is refused, not migrated. File: {db_path}",
        )

    marker = _read_marker(marker_path(db_path))
    if marker is None:
        raise AuditStoreIdentityError(
            "legacy_or_unverified",
            f"store_meta exists but the installation marker {_INSTALL_MARKER_NAME} "
            f"is missing; identity unverifiable. File: {db_path}",
        )

    rec = conn.execute(
        "SELECT store_uuid, generation, schema_fingerprint FROM store_meta WHERE id = 1"
    ).fetchone()
    if rec is None:
        raise AuditStoreIdentityError(
            "legacy_or_unverified",
            f"store_meta carries no identity row. File: {db_path}",
        )
    stored_uuid, generation, stored_fingerprint = (
        str(rec[0]),
        int(rec[1]),
        str(rec[2]),
    )

    if marker[0] != stored_uuid:
        raise AuditStoreIdentityError(
            "replaced",
            f"the store file carries uuid {stored_uuid[:8]} while the "
            f"installation marker records {marker[0][:8]}; a foreign store replaced "
            f"this path. File: {db_path}",
        )

    # Acceptance of the persisted shape happens only through assert_matches
    # (shared/schema_fingerprint.py), never through a recomputed hash.
    try:
        assert_matches(conn, AUDIT_CANONICAL_DDL, label="audit.sqlite")
    except RuntimeError as exc:
        raise AuditStoreIdentityError(
            "schema_mismatch", f"{exc}. File: {db_path}"
        ) from exc

    return StoreIdentity(
        path=db_path,
        store_uuid=stored_uuid,
        generation=generation,
        user_version=user_version,
        schema_fingerprint=stored_fingerprint,
    )


def _stamp_fresh_store(conn: sqlite3.Connection, db_path: str) -> StoreIdentity:
    """Create a fresh store from the canonical DDL with version 2."""
    conn.executescript(AUDIT_CANONICAL_DDL)
    conn.execute(f"PRAGMA user_version = {AUDIT_USER_VERSION}")
    store_uuid = str(uuid.uuid4())
    fingerprint = fingerprint_text(expected_fingerprint(AUDIT_CANONICAL_DDL))
    conn.execute(
        "INSERT INTO store_meta (id, store_uuid, generation, schema_fingerprint, "
        "created_epoch) VALUES (1, ?, 1, ?, ?)",
        (store_uuid, fingerprint, time.time()),
    )
    _write_marker(store_uuid, 1, marker_path(db_path))
    return StoreIdentity(
        path=db_path,
        store_uuid=store_uuid,
        generation=1,
        user_version=AUDIT_USER_VERSION,
        schema_fingerprint=fingerprint,
    )


def _write_marker(store_uuid: str, generation: int, path: Path) -> None:
    """Write the installation marker atomically beside the store file."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(f"{store_uuid}\n{generation}\n", encoding="utf-8")
    Path(tmp).replace(path)
