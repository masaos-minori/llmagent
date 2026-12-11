"""tests/eventbus/test_eventbus_db_tools.py

EventBus-owned database tool: path resolution from the EventBus configuration only,
create-or-validate, refusal of stale databases, verified archives, and the CLI.
"""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest
from eventbus import db_tools


@pytest.fixture
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point EVENTBUS_CONFIG_PATH at a minimal eventbus.toml owning a tmp db_path."""
    path = tmp_path / "db" / "eventbus.sqlite"
    config = tmp_path / "eventbus.toml"
    config.write_text(f'db_path = "{path}"\n', encoding="utf-8")
    monkeypatch.setenv("EVENTBUS_CONFIG_PATH", str(config))
    for name in ("EVENTBUS_AUTH_TOKEN", "LLMAGENT_CONFIG_DIR"):
        monkeypatch.delenv(name, raising=False)
    return path


def _state(path: Path) -> tuple[int, list[tuple[str, str]]]:
    conn = sqlite3.connect(path)
    try:
        version = int(conn.execute("PRAGMA user_version").fetchone()[0])
        rows = conn.execute(
            "SELECT type, sql FROM sqlite_master ORDER BY type, name"
        ).fetchall()
    finally:
        conn.close()
    return version, [(str(r[0]), str(r[1])) for r in rows]


class TestReadDbPath:
    def test_reads_db_path_without_token_variables(self, db_path: Path) -> None:
        assert db_tools.read_db_path() == db_path

    def test_does_not_consult_agent_toml(
        self, db_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        agent_dir = tmp_path / "agent_cfg"
        agent_dir.mkdir()
        (agent_dir / "agent.toml").write_text(
            'eventbus_db_path = "/should/not/be/used.sqlite"\n', encoding="utf-8"
        )
        monkeypatch.setenv("LLMAGENT_CONFIG_DIR", str(agent_dir))
        assert db_tools.read_db_path() == db_path

    @pytest.mark.parametrize("body", ["", 'db_path = ""\n', "db_path = 5\n"])
    def test_rejects_missing_or_invalid_db_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str
    ) -> None:
        config = tmp_path / "eventbus.toml"
        config.write_text(body, encoding="utf-8")
        monkeypatch.setenv("EVENTBUS_CONFIG_PATH", str(config))
        with pytest.raises(ValueError, match="db_path"):
            db_tools.read_db_path()

    def test_rejects_unreadable_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("EVENTBUS_CONFIG_PATH", str(tmp_path / "missing.toml"))
        with pytest.raises(ValueError, match="cannot read"):
            db_tools.read_db_path()


class TestEnsure:
    def test_creates_fresh_database_and_accepts_current(self, db_path: Path) -> None:
        assert db_tools.ensure() == db_path
        version, rows = _state(db_path)
        assert version == 0
        assert any(r[0] == "table" for r in rows)
        db_tools.ensure()
        assert _state(db_path) == (version, rows)

    def test_refuses_shape_drift_at_current_version(self, db_path: Path) -> None:
        db_tools.ensure()
        conn = sqlite3.connect(db_path)
        conn.execute("ALTER TABLE events ADD COLUMN extra TEXT")
        conn.commit()
        conn.close()
        before = _state(db_path)
        with pytest.raises(RuntimeError, match="differ|missing|unexpected"):
            db_tools.ensure()
        assert _state(db_path) == before


class TestCreatedSchemaContent:
    """The database ensure() creates carries the delivery tables and event columns
    the service relies on (moved from the Agent-side create_schema tests)."""

    def _tables(self, path: Path) -> set[str]:
        conn = sqlite3.connect(path)
        try:
            rows = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        finally:
            conn.close()
        return {str(r[0]) for r in rows}

    def test_delivery_and_offset_tables_exist(self, db_path: Path) -> None:
        db_tools.ensure()
        assert {"events", "consumer_delivery", "consumer_offsets"} <= self._tables(
            db_path
        )

    def test_events_table_has_redelivered_from_column(self, db_path: Path) -> None:
        db_tools.ensure()
        conn = sqlite3.connect(db_path)
        try:
            columns = {row[1] for row in conn.execute("PRAGMA table_info(events)")}
        finally:
            conn.close()
        assert "redelivered_from" in columns


class _BackupFails(sqlite3.Connection):
    """Connection whose backup() always raises, for the fault-injection test."""

    def backup(self, target, *args, **kwargs):
        raise RuntimeError("injected backup failure")


class TestVerifyAndRotate:
    def test_verify_accepts_canonical_database(self, db_path: Path) -> None:
        db_tools.ensure()
        assert db_tools.verify() == db_path

    def test_verify_rejects_missing_database(self, db_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            db_tools.verify()

    def test_verify_rejects_shape_drift(self, db_path: Path) -> None:
        db_tools.ensure()
        conn = sqlite3.connect(db_path)
        conn.execute("ALTER TABLE events ADD COLUMN extra TEXT")
        conn.commit()
        conn.close()
        with pytest.raises(RuntimeError):
            db_tools.verify()

    def test_verify_rejects_a_file_that_is_not_a_database(self, db_path: Path) -> None:
        db_path.parent.mkdir(parents=True)
        db_path.write_bytes(b"not a sqlite database" * 64)
        with pytest.raises(RuntimeError):
            db_tools.verify()

    def test_rotate_writes_verified_archive(
        self, db_path: Path, tmp_path: Path
    ) -> None:
        db_tools.ensure()
        archive = db_tools.rotate(tmp_path / "arch")
        assert archive.parent == tmp_path / "arch"
        assert archive.name.startswith(f"{db_path.stem}_")
        assert archive.suffix == db_path.suffix
        assert db_tools.verify(archive) == archive

    def test_rotate_defaults_next_to_database(self, db_path: Path) -> None:
        db_tools.ensure()
        archive = db_tools.rotate()
        assert archive.parent == db_path.parent / "archive"

    def test_rotate_rejects_missing_source(self, db_path: Path) -> None:
        with pytest.raises(FileNotFoundError):
            db_tools.rotate()

    def test_rotate_checkpoints_wal_frames_into_the_archive(
        self, db_path: Path, tmp_path: Path
    ) -> None:
        """ADR-008 checkpoint-before-backup: committed sidecar frames land in the archive and the sidecar truncates."""
        db_tools.ensure()
        seeding = sqlite3.connect(db_path)
        # Default 1000-page autocheckpoint would truncate this small commit
        # before rotate ever sees the sidecar.
        seeding.execute("PRAGMA wal_autocheckpoint = 0")
        seeding.execute(
            "INSERT INTO retention_state (id, earliest_available_seq) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET earliest_available_seq = excluded.earliest_available_seq",
            (17,),
        )
        seeding.commit()
        sidecar = Path(f"{db_path}-wal")
        assert sidecar.exists() and sidecar.stat().st_size > 0

        archive = db_tools.rotate(tmp_path / "arch")
        archived = sqlite3.connect(archive)
        try:
            row = archived.execute(
                "SELECT earliest_available_seq FROM retention_state WHERE id = 1"
            ).fetchone()
        finally:
            archived.close()
        assert row is not None and row[0] == 17
        assert not sidecar.exists() or sidecar.stat().st_size == 0
        seeding.close()

    def test_rotate_succeeds_against_an_active_writer_without_disturbing_it(
        self, db_path: Path, tmp_path: Path
    ) -> None:
        """A live writer transaction makes the checkpoint busy or partial; rotate still succeeds and the committed replay floor is unchanged."""
        from eventbus.retention import get_earliest_available_seq

        db_tools.ensure()
        seeding = sqlite3.connect(db_path)
        seeding.execute(
            "INSERT INTO retention_state (id, earliest_available_seq) VALUES (1, ?) "
            "ON CONFLICT(id) DO UPDATE SET earliest_available_seq = excluded.earliest_available_seq",
            (7,),
        )
        seeding.commit()
        seeding.close()

        writer = sqlite3.connect(db_path, isolation_level=None)
        writer.execute("BEGIN")
        writer.execute(
            "INSERT INTO retention_state (id, earliest_available_seq) VALUES (1, 99) "
            "ON CONFLICT(id) DO UPDATE SET earliest_available_seq = excluded.earliest_available_seq",
        )

        reader = sqlite3.connect(db_path)
        reader.row_factory = sqlite3.Row  # retention reads rows by column name
        try:
            floor_before = get_earliest_available_seq(reader)
            archive = db_tools.rotate(tmp_path / "arch")
            assert archive.exists()
            assert get_earliest_available_seq(reader) == floor_before
            # the archive carries the committed floor, not the open transaction
            assert db_tools.verify(archive) == archive
            assert get_earliest_available_seq(reader) == 7
            # the writer's transaction survives the rotation
            writer.execute("COMMIT")
            assert get_earliest_available_seq(reader) == 99
        finally:
            reader.close()
            writer.close()

    def test_rotate_failure_keeps_the_partial_archive_and_the_source(
        self, db_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A failing backup raises with the destination file left in place for forensics and the source still verifies."""
        db_tools.ensure()
        original_connect = sqlite3.connect

        def fake_connect(database, *args, **kwargs):
            if Path(database) == db_path:
                return _BackupFails(str(database))
            return original_connect(database, *args, **kwargs)

        monkeypatch.setattr(db_tools.sqlite3, "connect", fake_connect)
        arch_dir = tmp_path / "arch"
        with pytest.raises(RuntimeError, match="injected backup failure"):
            db_tools.rotate(arch_dir)

        remaining = list(arch_dir.glob("eventbus_*.sqlite"))
        assert len(remaining) == 1
        assert db_tools.verify() == db_path

    def test_repeated_rotations_never_touch_existing_archives(
        self, db_path: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Recovery-candidate protection: a later rotation never removes or modifies an existing archive."""
        db_tools.ensure()
        stamps = iter(datetime(2026, 10, 15, 0, 0, sec, tzinfo=UTC) for sec in (1, 2))
        monkeypatch.setattr(
            db_tools, "datetime", SimpleNamespace(now=lambda tz: next(stamps))
        )
        arch_dir = tmp_path / "arch"

        first = db_tools.rotate(arch_dir)
        first_bytes = first.read_bytes()
        first_mtime_ns = first.stat().st_mtime_ns

        second = db_tools.rotate(arch_dir)
        assert second != first
        assert first.read_bytes() == first_bytes
        assert first.stat().st_mtime_ns == first_mtime_ns
        # Primary archive files only: _check_database opens the archived,
        # WAL-marked copy read-only, which can leave -wal/-shm sidecars.
        assert sorted(p.name for p in arch_dir.glob("*.sqlite")) == sorted(
            [first.name, second.name]
        )


class TestCli:
    def test_path(self, db_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
        assert db_tools.main(["path"]) == 0
        assert capsys.readouterr().out.strip() == str(db_path)

    def test_ensure_then_verify_then_rotate(
        self, db_path: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert db_tools.main(["ensure"]) == 0
        assert db_tools.main(["verify"]) == 0
        assert db_tools.main(["rotate", "--archive-dir", str(tmp_path / "a")]) == 0
        assert str(tmp_path / "a") in capsys.readouterr().out

    def test_errors_return_exit_code_one(
        self, db_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        assert db_tools.main(["verify"]) == 1
        assert "eventbus.db_tools verify" in capsys.readouterr().err
