"""scripts/audit_store/maintenance_store.py — Maintenance connection for the audit store.

This is the only connection with `DELETE` capability (REQ-001, AC-1). The runtime
authorizer in `scripts/audit_store/store.py` is not changed by this module: the append-only
denial holds while maintenance is running, because the two connections never share an
authorizer.

The authorizer is an allow-list, so a table that is not named here is refused until it is
added: a grant exists only for the action the retention design performs on that table.
Durability settings are the same pragmas as the runtime connection, read from
`scripts/audit_store/store.py` (`BUSY_TIMEOUT_MS`), so both connections behave the same way
under contention. No statement text is built here: the caller passes typed arguments
resolved by `scripts/audit_store/maintenance_protocol.py` (AC-8).
"""

from __future__ import annotations

import sqlite3

from audit_store.identity import StoreIdentity, verify_identity
from audit_store.store import BUSY_TIMEOUT_MS

# SQLITE_AUTH action codes as this build reports them (CPython 3.13, SQLite 3.53.4).
# `INSERT` (18), `PRAGMA` (19), table read (20), `CREATE_TABLE` (2) and `CREATE_INDEX` (1)
# hold the same values as the constants in `scripts/audit_store/store.py`; the codes reported
# for `DELETE` and `UPDATE` are one higher than the values recorded there (9 and 23, against 8
# and 22), so this module uses the reported values because it grants through a map. The offset
# does not change `store.py`'s behavior: its default is deny, so a code outside its denied set
# is still refused, and the runtime denial of `DELETE` and `UPDATE` comes from that default.
# A test compares only the codes that agree.
AUTH_CREATE_INDEX = 1
AUTH_CREATE_TABLE = 2
AUTH_DELETE = 9
AUTH_DROP_TABLE = 11
AUTH_INSERT = 18
AUTH_PRAGMA = 19
AUTH_READ = 20  # table-level read access, reported for SELECT
AUTH_STATEMENT_START = 21  # reported with no table argument at the start of a statement
AUTH_TRANSACTION = (
    22  # reported for BEGIN, COMMIT, and ROLLBACK (store.py records 21 for TRANSACTION)
)
AUTH_UPDATE = 23
AUTH_ALTER_TABLE = 26
AUTH_UNSCOPED = 31  # reported with no table argument

# Tables the maintenance path reads. `store_meta` is not in this set: it is the audit-table
# boundary the pin asserts. It is granted for read only through `IDENTITY_READ_TABLES`
# below, and a table outside the read set is refused by default.
AUDIT_TABLES = frozenset(
    {
        "audit_events",
        "audit_stream_heads",
        "audit_retention_state",
        "audit_retention_anchors",
        "audit_legal_holds",
    }
)

# Read grant set: the audit tables plus the identity table (REQ-006, owner decision of
# 2026-12-08). A backup generation's identity row is read through the granted connection,
# so `store_meta` needs the read code. Read only: the identity stamp is still read before
# the authorizer is installed, and `store_meta` is not granted for INSERT, UPDATE or DELETE.
IDENTITY_READ_TABLES = AUDIT_TABLES | {"store_meta"}

# Tables retention mutates. `audit_events` receives INSERT for the append path and DELETE
# for the purge; the retention and hold tables receive INSERT, UPDATE and DELETE.
_MUTABLE_TABLES = frozenset(
    {"audit_retention_state", "audit_retention_anchors", "audit_legal_holds"}
)

# Transaction control statements are reported under the transaction code with the statement
# name as the table argument, as `store.py` records, so the grant is the statement names.
TRANSACTION_NAMES = frozenset({"BEGIN", "COMMIT", "ROLLBACK"})

# Capability boundary: action code to the tables it is granted on (AC-1). Everything else,
# including every DDL code, is refused. Read is the only action widened to the identity
# table; the other actions stay on their own sets.
MAINTENANCE_GRANTS: dict[int, frozenset[str]] = {
    AUTH_READ: IDENTITY_READ_TABLES,
    AUTH_INSERT: AUDIT_TABLES,
    AUTH_UPDATE: _MUTABLE_TABLES,
    AUTH_DELETE: AUDIT_TABLES,
    AUTH_TRANSACTION: TRANSACTION_NAMES,
}

# Connection policy codes carry no table argument: the durability pragmas must survive the
# authorizer, so these pass through as they do in the runtime authorizer.
PASSTHROUGH_CODES = frozenset({AUTH_PRAGMA, AUTH_STATEMENT_START, AUTH_UNSCOPED})


def maintenance_authorizer(
    code: int,
    table_name: str | None,
    _column_name: str | None,
    _database_name: str | None,
    _trigger_name: str | None,
) -> int:
    """Maintenance authorizer: the granted action on a granted table, otherwise refused."""
    if code in PASSTHROUGH_CODES:
        return 0
    tables = MAINTENANCE_GRANTS.get(code)
    if tables is not None and table_name in tables:
        return 0
    return 1


class MaintenanceStore:
    """Maintenance connection; the only connection that can delete audit rows."""

    def __init__(self, db_path: str) -> None:
        self._db_path = db_path
        self._conn = sqlite3.connect(db_path, isolation_level=None)
        # Identity verification runs before the authorizer, matching the order in
        # `AuditStore.__init__`, so the creation stamp is not refused.
        self._identity = verify_identity(self._conn, db_path)
        self._conn.commit()
        self._conn.set_authorizer(maintenance_authorizer)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=FULL")
        self._conn.execute("PRAGMA foreign_keys=ON")
        self._conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")

    @property
    def identity(self) -> StoreIdentity:
        """Identity verified at open."""
        return self._identity

    @property
    def connection(self) -> sqlite3.Connection:
        """The held connection, read and written by the retention and integrity modules."""
        return self._conn

    def close(self) -> None:
        """Close the connection; the only release path."""
        self._conn.close()
