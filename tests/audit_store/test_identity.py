"""
tests/audit_store/test_identity.py
Unit tests for audit_store/identity.py (implementation procedure 4).

Covers: fresh store stamped from the canonical DDL with version 2; fingerprint
drift, missing stamp, foreign store, and missing marker refused before any
write; no file is changed on refusal (AC-3, REQ-005).
"""

from __future__ import annotations

import sqlite3

import pytest
from audit_store import identity as mod


def _open(tmp_path, name: str = "audit.sqlite") -> sqlite3.Connection:
    """Open a persisted store path (not in-memory) for identity checks.

    Autocommit so the stamp and the drifted state are visible to the next open.
    """
    path = tmp_path / name
    return sqlite3.connect(str(path), isolation_level=None)


class TestFreshStore:
    def test_fresh_store_is_stamped_with_version_two(self, tmp_path) -> None:
        conn = _open(tmp_path)
        try:
            identity = mod.verify_identity(conn, str(tmp_path / "audit.sqlite"))
            assert identity.user_version == mod.AUDIT_USER_VERSION == 2
            assert identity.generation == 1
            assert identity.store_uuid
            assert identity.marker_name == ".audit_store_installed"
            assert conn.execute("PRAGMA user_version").fetchone()[0] == 2
        finally:
            conn.close()

    def test_marker_is_written_on_stamp(self, tmp_path) -> None:
        conn = _open(tmp_path)
        try:
            identity = mod.verify_identity(conn, str(tmp_path / "audit.sqlite"))
            lines = (
                mod.marker_path(str(tmp_path / "audit.sqlite"))
                .read_text(encoding="utf-8")
                .splitlines()
            )
            assert lines[0] == identity.store_uuid
            assert int(lines[1]) == 1
        finally:
            conn.close()

    def test_reopen_returns_the_same_identity(self, tmp_path) -> None:
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            first = mod.verify_identity(conn, path)
        finally:
            conn.close()
        conn = _open(tmp_path)
        try:
            second = mod.verify_identity(conn, path)
            assert second == first
        finally:
            conn.close()


class TestRefusalStates:
    def test_user_version_drift_is_refused(self, tmp_path) -> None:
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            mod.verify_identity(conn, path)
            conn.execute("PRAGMA user_version = 3")
            conn.commit()
        finally:
            conn.close()
        conn = _open(tmp_path)
        try:
            with pytest.raises(
                mod.AuditStoreIdentityError, match="schema_mismatch"
            ) as exc:
                mod.verify_identity(conn, path)
            assert exc.value.state == "schema_mismatch"
            assert path in str(exc.value)
        finally:
            conn.close()

    def test_shape_drift_is_refused(self, tmp_path) -> None:
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            mod.verify_identity(conn, path)
            # Drift the persisted shape after stamping.
            conn.execute("ALTER TABLE audit_events RENAME TO audit_events_old")
            with pytest.raises(
                mod.AuditStoreIdentityError, match="schema_mismatch"
            ) as exc:
                mod.verify_identity(conn, path)
            assert exc.value.state == "schema_mismatch"
        finally:
            conn.close()

    def test_foreign_store_at_the_path_is_refused(self, tmp_path) -> None:
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            identity = mod.verify_identity(conn, path)
            # The installation marker names a different store.
            mod._write_marker(
                "00000000-0000-0000-0000-000000000000", 1, mod.marker_path(path)
            )
            with pytest.raises(mod.AuditStoreIdentityError, match="replaced") as exc:
                mod.verify_identity(conn, path)
            assert exc.value.state == "replaced"
            assert path in str(exc.value)
            # The identity row itself was not modified by the refusal.
            rec = conn.execute(
                "SELECT store_uuid FROM store_meta WHERE id = 1"
            ).fetchone()
            assert str(rec[0]) == identity.store_uuid
        finally:
            conn.close()

    def test_missing_marker_is_refused(self, tmp_path) -> None:
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            mod.verify_identity(conn, path)
            mod.marker_path(path).unlink()
            with pytest.raises(
                mod.AuditStoreIdentityError, match="legacy_or_unverified"
            ) as exc:
                mod.verify_identity(conn, path)
            assert exc.value.state == "legacy_or_unverified"
        finally:
            conn.close()

    def test_missing_identity_row_is_refused(self, tmp_path) -> None:
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            mod.verify_identity(conn, path)
            conn.execute("DELETE FROM store_meta")
            with pytest.raises(
                mod.AuditStoreIdentityError, match="legacy_or_unverified"
            ) as exc:
                mod.verify_identity(conn, path)
            assert exc.value.state == "legacy_or_unverified"
        finally:
            conn.close()

    def test_pre_change_file_is_refused_not_recreated(self, tmp_path) -> None:
        # A pre-change or empty file: no store_meta anywhere; never
        # first_initialization and never healthy.
        path = str(tmp_path / "audit.sqlite")
        conn = _open(tmp_path)
        try:
            conn.execute("CREATE TABLE legacy (id INTEGER PRIMARY KEY)")
        finally:
            conn.close()
        # Reopen: the file exists with no store_meta row anywhere, so the
        # stamp branch cannot run and the refusal fires before any write.
        conn = _open(tmp_path)
        try:
            with pytest.raises(
                mod.AuditStoreIdentityError, match="legacy_or_unverified"
            ):
                mod.verify_identity(conn, path)
            # No file change on refusal: the legacy table is untouched.
            assert (
                conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE name = 'legacy'"
                ).fetchone()
                is not None
            )
            assert conn.execute("PRAGMA user_version").fetchone()[0] == 0
        finally:
            conn.close()

    def test_refusal_states_are_the_recorded_vocabulary(self) -> None:
        assert mod.REFUSAL_STATES == frozenset(
            {
                "lost",
                "replaced",
                "legacy_or_unverified",
                "schema_mismatch",
                "identity_mismatch",
            }
        )
