"""tests/test_ingester_etag_guard.py
Unit tests for the ETagManager freshness-guard matrix over the live API:
is_stale_incoming() and resolve_incoming().
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from rag.ingestion.etag_manager import (
    ETagManager,
    InvalidIncomingTimestampError,
    InvalidStoredTimestampError,
    read_stored_freshness,
)


def _make_etag_mgr(
    stored_fetched_at: str | None,
    doc_id: int = 42,
    stored_etag: str | None = "stored-etag",
    stored_last_modified: str | None = "stored-lm",
) -> tuple[ETagManager, MagicMock]:
    """Build an ETagManager over a db mock that answers the single freshness read.

    read_stored_freshness selects the three-column row, so the mock returns it;
    a None stored_fetched_at models a missing documents row.
    """
    db = MagicMock()

    def fetchall(sql: str, params: object = ()) -> list[tuple[object, ...]]:
        if stored_fetched_at is None:
            return []
        return [(stored_etag, stored_last_modified, stored_fetched_at)]

    db.fetchall.side_effect = fetchall
    return ETagManager(db, doc_id), db


class TestFreshnessGuardMatrix:
    """The single owner of the guard matrix: is_stale_incoming and resolve_incoming.

    Retargeted from the retired update() cases and absorbing the mirrored
    resolve_incoming cases that used to sit in test_ingestion_freshness.py;
    also owns the direct tests of read_stored_freshness, the single reader.
    """

    # ── is_stale_incoming: the bool collapse of the tri-state ────────────────

    def test_stale_incoming_is_stale(self) -> None:
        etag_mgr, db = _make_etag_mgr("2026-06-10T10:00:00")

        assert (
            etag_mgr.is_stale_incoming(
                "etag-old", "Mon, 01 Jun 2026", "2026-06-01T10:00:00"
            )
            is True
        )
        db.commit.assert_not_called()

    def test_newer_incoming_is_not_stale(self) -> None:
        etag_mgr, db = _make_etag_mgr("2026-06-01T10:00:00")

        assert (
            etag_mgr.is_stale_incoming(
                "etag-new", "Mon, 02 Jun 2026", "2026-06-02T10:00:00"
            )
            is False
        )
        db.commit.assert_not_called()

    def test_equal_timestamps_are_not_stale(self) -> None:
        """The strict new_dt < stored_dt comparison treats equal as incoming-wins."""
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00")

        assert (
            etag_mgr.is_stale_incoming(
                "etag-equal", "Mon, 10 Jun 2026", "2026-06-10T10:00:00"
            )
            is False
        )

    def test_both_none_is_not_stale_without_a_db_read(self) -> None:
        etag_mgr, db = _make_etag_mgr("2026-06-10T10:00:00")

        assert etag_mgr.is_stale_incoming(None, None, "2026-06-01T10:00:00") is False
        db.fetchall.assert_not_called()

    def test_z_suffix_incoming_is_comparable_and_stale(self) -> None:
        """Timezone-aware comparison handles a 'Z'-suffixed incoming value."""
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00+00:00")

        assert (
            etag_mgr.is_stale_incoming(
                "etag-z", "Mon, 01 Jun 2026", "2026-06-01T10:00:00Z"
            )
            is True
        )

    def test_naive_timestamps_are_comparable_in_both_directions(self) -> None:
        """Naive values are normalized to UTC before the comparison."""
        naive_stored, _db1 = _make_etag_mgr("2026-06-10T10:00:00")
        assert (
            naive_stored.is_stale_incoming(
                "etag-x", "Mon, 01 Jun 2026", "2026-06-01T10:00:00Z"
            )
            is True
        )

        naive_stored2, _db2 = _make_etag_mgr("2026-06-10T10:00:00")
        assert (
            naive_stored2.is_stale_incoming(
                "etag-x", "Mon, 20 Jun 2026", "2026-06-20T10:00:00+00:00"
            )
            is False
        )

    def test_missing_stored_row_is_not_stale(self) -> None:
        etag_mgr, _db = _make_etag_mgr(None)

        assert (
            etag_mgr.is_stale_incoming("etag-new", "Mon, 02 Jun 2026", "2026-06-02")
            is False
        )

    def test_empty_fetched_at_raises_value_error(self) -> None:
        etag_mgr, db = _make_etag_mgr("2026-06-10T10:00:00")

        with pytest.raises(ValueError):
            etag_mgr.is_stale_incoming("etag-x", "Mon, 01 Jun 2026", "")
        db.commit.assert_not_called()

    def test_malformed_incoming_raises_incoming_subclass(self) -> None:
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00")

        with pytest.raises(InvalidIncomingTimestampError):
            etag_mgr.is_stale_incoming("etag-x", "Mon, 01 Jun 2026", "not-a-date")

    def test_malformed_stored_raises_stored_subclass(self) -> None:
        etag_mgr, _db = _make_etag_mgr("not-a-date")

        with pytest.raises(InvalidStoredTimestampError):
            etag_mgr.is_stale_incoming("etag-x", "Mon, 01 Jun 2026", "2026-06-01")

    def test_error_classes_subclass_value_error(self) -> None:
        """Callers may catch ValueError; the two subclasses distinguish the side."""
        assert issubclass(InvalidIncomingTimestampError, ValueError)
        assert issubclass(InvalidStoredTimestampError, ValueError)

    # ── resolve_incoming: the values the caller persists ─────────────────────

    def test_stale_incoming_keeps_stored_values(self) -> None:
        etag_mgr, db = _make_etag_mgr("2026-06-10T10:00:00")

        assert etag_mgr.resolve_incoming(
            "etag-stale", "lm-stale", "2026-06-01T10:00:00"
        ) == ("stored-etag", "stored-lm", "2026-06-10T10:00:00")
        db.commit.assert_not_called()

    def test_newer_incoming_returns_incoming_values(self) -> None:
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00")

        assert etag_mgr.resolve_incoming(
            "etag-new", "lm-new", "2026-06-20T10:00:00"
        ) == (
            "etag-new",
            "lm-new",
            "2026-06-20T10:00:00",
        )

    def test_fresh_incoming_values_are_returned_verbatim(self) -> None:
        """A fresher payload wins whole: no merge with the stored values."""
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00")

        etag, last_modified, fetched_at = etag_mgr.resolve_incoming(
            "etag-new", "Mon, 11 Jun 2026", "2026-06-11T10:00:00"
        )
        assert etag == "etag-new"
        assert last_modified == "Mon, 11 Jun 2026"
        assert fetched_at == "2026-06-11T10:00:00"

    def test_both_none_with_stored_row_keeps_stored(self) -> None:
        etag_mgr, db = _make_etag_mgr("2026-06-10T10:00:00")

        assert etag_mgr.resolve_incoming(None, None, "2026-06-20T10:00:00") == (
            "stored-etag",
            "stored-lm",
            "2026-06-10T10:00:00",
        )
        db.commit.assert_not_called()

    def test_both_none_without_stored_row_keeps_incoming(self) -> None:
        etag_mgr, _db = _make_etag_mgr(None)

        assert etag_mgr.resolve_incoming(None, None, "2026-06-20T10:00:00") == (
            None,
            None,
            "2026-06-20T10:00:00",
        )

    def test_no_stored_row_keeps_incoming(self) -> None:
        etag_mgr, _db = _make_etag_mgr(None)

        assert etag_mgr.resolve_incoming(
            "etag-new", "lm-new", "2026-06-20T10:00:00"
        ) == (
            "etag-new",
            "lm-new",
            "2026-06-20T10:00:00",
        )

    def test_resolve_empty_fetched_at_raises_value_error(self) -> None:
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00")

        with pytest.raises(ValueError):
            etag_mgr.resolve_incoming("etag", "lm", "")

    def test_resolve_malformed_incoming_raises_incoming_subclass(self) -> None:
        etag_mgr, _db = _make_etag_mgr("2026-06-10T10:00:00")

        with pytest.raises(InvalidIncomingTimestampError):
            etag_mgr.resolve_incoming("etag", "lm", "not-a-date")

    def test_resolve_malformed_stored_raises_stored_subclass(self) -> None:
        etag_mgr, _db = _make_etag_mgr("not-a-date")

        with pytest.raises(InvalidStoredTimestampError):
            etag_mgr.resolve_incoming("etag", "lm", "2026-06-20T10:00:00")

    # ── the read-only contract ───────────────────────────────────────────────

    def test_the_guard_never_writes(self) -> None:
        """Deciding freshness never issues a write on any outcome."""
        for stored in ("2026-06-10T10:00:00", None):
            etag_mgr, db = _make_etag_mgr(stored)
            for args in (
                ("etag-old", "lm-old", "2026-06-01T10:00:00"),
                ("etag-new", "lm-new", "2026-06-20T10:00:00"),
                (None, None, "2026-06-20T10:00:00"),
            ):
                etag_mgr.is_stale_incoming(*args)
                etag_mgr.resolve_incoming(*args)
            db.execute.assert_not_called()
            db.commit.assert_not_called()


class TestReadStoredFreshness:
    """Direct tests of read_stored_freshness, the module's single freshness SELECT."""

    def test_read_stored_freshness_returns_row(self) -> None:
        db = MagicMock()
        db.fetchall.return_value = [("stored-etag", "stored-lm", "2026-06-10T10:00:00")]

        stored = read_stored_freshness(db, 42)

        assert stored is not None
        assert (stored.etag, stored.last_modified, stored.fetched_at) == (
            "stored-etag",
            "stored-lm",
            "2026-06-10T10:00:00",
        )
        db.fetchall.assert_called_once_with(
            "SELECT etag, last_modified, fetched_at FROM documents WHERE doc_id = ?",
            (42,),
        )

    def test_read_stored_freshness_missing_row_returns_none(self) -> None:
        db = MagicMock()
        db.fetchall.return_value = []

        assert read_stored_freshness(db, 42) is None

    def test_read_stored_freshness_null_fetched_at_normalizes_to_empty(self) -> None:
        db = MagicMock()
        db.fetchall.return_value = [("stored-etag", "stored-lm", None)]

        stored = read_stored_freshness(db, 42)

        assert stored is not None
        assert stored.fetched_at == ""
