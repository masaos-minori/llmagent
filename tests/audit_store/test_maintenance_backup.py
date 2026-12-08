"""
tests/audit_store/test_maintenance_backup.py
Unit tests for audit_store/maintenance_backup.py (implementation procedure 14).

Covers: verification before acceptance, the identity comparison without the installation-marker
rule, the manifest contents, the copy path through an authorizer that denies `store_meta` for
write, generation retention at the configured count, the staging root being outside the configured
root and removed at the end of the run, and the audited record appended after acceptance
(REQ-005, REQ-006, REQ-008; AC-1, AC-2, AC-6).

Rows are written through the runtime append path; the backup runs on the granted maintenance
connection. Tampering is done through a plain connection, because the granted connection refuses
the write: that refusal is what the copy-path case pins.
"""

from __future__ import annotations

import hashlib
import shutil
import sqlite3
import tempfile
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from audit_store import maintenance_backup as mod
from audit_store import maintenance_protocol as protocol
from audit_store import store as store_mod
from audit_store.events import AuditEvent
from audit_store.identity import AuditStoreIdentityError, StoreIdentity, verify_identity
from audit_store.maintenance_store import MaintenanceStore
from audit_store.writer_config import WriterConfig
from shared.json_utils import dumps

DB = "audit.sqlite"
NOW = time.time()
PLACEHOLDER_HASH = "0" * 64
RUN_ID = "run-1"
EMITTED: list[AuditEvent] = []
MANIFEST_AT_APPEND: list[str | None] = []

Granted = tuple[store_mod.AuditStore, MaintenanceStore, Path]


@pytest.fixture(autouse=True)
def clear_emitted() -> None:
    """Reset the recorded events and the append-time observations between tests."""
    EMITTED.clear()
    MANIFEST_AT_APPEND.clear()


def _recorder(root: Path) -> Callable[[AuditEvent], str]:
    """Stand in for the runtime append path and observe the backup root at call time."""

    def record(event: AuditEvent) -> str:
        EMITTED.append(event)
        manifest = root / f"{event.details_json['backup_id']}{mod.MANIFEST_SUFFIX}"
        MANIFEST_AT_APPEND.append(
            manifest.read_text(encoding="utf-8") if manifest.exists() else None
        )
        return PLACEHOLDER_HASH

    return record


def _config(backup_root: str, generations: int) -> WriterConfig:
    """The default configuration with the backup root replaced by the test directory."""
    defaults = WriterConfig()
    values = {
        field_name: getattr(defaults, field_name) for field_name in defaults.__dict__
    }
    values["backup_dir"] = backup_root
    values["backup_generations"] = generations
    return WriterConfig(**values)


def _request() -> protocol.MaintenanceRequest:
    """One parsed maintenance request for the backup kind, which takes no argument."""
    return protocol.parse_maintenance_request(
        {"kind": protocol.KIND_BACKUP, "arguments": {}}
    )


def _event(event_seq: int) -> AuditEvent:
    """A stored row for the copy to carry."""
    return AuditEvent(
        event_id=f"{event_seq:08d}",
        event_type="maintenance_op",
        occurred_at=NOW,
        service="agent",
        stream_id="st",
        event_seq=event_seq,
        source="test",
        actor_type="service",
        actor_id_hash=PLACEHOLDER_HASH,
        outcome="ok",
        details_json={"op": "query"},
    )


@pytest.fixture
def granted(tmp_path: Path) -> Iterator[Granted]:
    """The runtime store, the granted maintenance connection, and the backup root."""
    path = str(tmp_path / DB)
    runtime = store_mod.AuditStore(path)
    maintenance = MaintenanceStore(path)
    root = tmp_path / "backups"
    try:
        yield runtime, maintenance, root
    finally:
        maintenance.close()
        runtime.close()


def _run(
    granted: Granted,
    run_id: str = RUN_ID,
    generations: int = 10,
    recorder: Callable[[AuditEvent], str] | None = None,
) -> mod.BackupResult:
    """One verified run, with the recorder that observes the root at append time."""
    _, maintenance, root = granted
    return mod.run_backup(
        maintenance,
        append=recorder or _recorder(root),
        config=_config(str(root), generations),
        request=_request(),
        run_id=run_id,
    )


class TestVerificationBeforeAcceptance:
    def test_a_verified_copy_is_the_only_thing_that_enters_the_root(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        assert result.path == str(root / f"{RUN_ID}{mod.GENERATION_SUFFIX}")
        assert Path(result.path).is_file()
        assert (root / f"{RUN_ID}{mod.MANIFEST_SUFFIX}").is_file()
        assert result.manifest["row_count"] == 1

    def test_a_copy_that_fails_chain_verification_is_refused_before_acceptance(
        self, granted: Granted
    ) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        # Tampered through a plain connection, because the granted connection refuses the write:
        # the copy carries the tampered row, and the walk reports the finding before acceptance.
        plain = sqlite3.connect(str(runtime.identity.path), isolation_level=None)
        plain.execute(
            "UPDATE audit_events SET record_hash = ? WHERE event_id = ?",
            (PLACEHOLDER_HASH, "00000001"),
        )
        plain.close()
        with pytest.raises(mod.BackupError, match="chain verification refused"):
            _run(granted, recorder=_recorder(root))
        assert not root.exists()
        assert EMITTED == []

    def test_a_refused_run_never_stages_inside_the_root(self, granted: Granted) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        # The staging root is the system temporary directory, which is never the configured root,
        # so a refused verification cannot leave anything behind inside the root.
        staging = Path(tempfile.mkdtemp(prefix=mod.STAGING_PREFIX))
        assert staging != root
        staged = staging / f"{RUN_ID}{mod.GENERATION_SUFFIX}"
        other = StoreIdentity(
            path=str(root),
            store_uuid="another-store",
            generation=maintenance.identity.generation,
            user_version=maintenance.identity.user_version,
            schema_fingerprint=maintenance.identity.schema_fingerprint,
            marker_name="",
        )
        copy = mod.open_granted(staged)
        try:
            # `backup()` issues no authorizer callback, so the copy is produced through the
            # denying connection (probe of 2026-12-08, `sqlite3` 3.53.4).
            maintenance.connection.backup(copy)
            with pytest.raises(mod.BackupError, match="does not match the live store"):
                mod.verify_copy(copy, maintenance.connection, other)
            assert not root.exists()
            assert EMITTED == []
        finally:
            copy.close()
            shutil.rmtree(staging, ignore_errors=True)

    def test_a_refused_run_leaves_nothing_behind(self, granted: Granted) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        before = set(Path(tempfile.gettempdir()).glob(f"{mod.STAGING_PREFIX}*"))
        plain = sqlite3.connect(str(runtime.identity.path), isolation_level=None)
        plain.execute(
            "UPDATE audit_events SET record_hash = ? WHERE event_id = ?",
            (PLACEHOLDER_HASH, "00000001"),
        )
        plain.close()
        with pytest.raises(mod.BackupError, match="chain verification refused"):
            _run(granted, recorder=_recorder(root))
        # The staging root is the system temporary directory, which is never the configured root,
        # and the run removes its own staging directory at the end (owner decision of 2026-12-08),
        # so a refused verification leaves nothing anywhere: no generation, no manifest, no record.
        assert set(Path(tempfile.gettempdir()).glob(f"{mod.STAGING_PREFIX}*")) == before
        assert not root.exists()
        assert EMITTED == []

    def test_verification_is_three_ordered_steps_on_the_copy(
        self, granted: Granted
    ) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        copy = mod.open_granted(Path(result.path))
        try:
            assert mod.copy_identity(copy) == (
                maintenance.identity.store_uuid,
                maintenance.identity.generation,
                maintenance.identity.user_version,
                maintenance.identity.schema_fingerprint,
            )
            assert mod.stream_heads(copy) == mod.stream_heads(maintenance.connection)
            mod.verify_copy(copy, maintenance.connection, maintenance.identity)
        finally:
            copy.close()


class TestIdentityComparison:
    def test_the_marker_rule_refuses_a_generation_while_the_row_comparison_passes(
        self, granted: Granted
    ) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        generation = Path(result.path)
        # The marker belongs to the live store's parent directory, so a generation under the
        # backup root cannot satisfy the marker rule; the row comparison is the authority there.
        plain = sqlite3.connect(str(generation))
        try:
            with pytest.raises(AuditStoreIdentityError, match="legacy_or_unverified"):
                verify_identity(plain, str(generation))
        finally:
            plain.close()
        copy = mod.open_granted(generation)
        try:
            mod.verify_copy(copy, maintenance.connection, maintenance.identity)
        finally:
            copy.close()

    def test_the_copy_connection_carries_the_denying_authorizer(
        self, granted: Granted
    ) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        copy = mod.open_granted(Path(result.path))
        try:
            assert copy.execute(
                "SELECT store_uuid FROM store_meta WHERE id = 1"
            ).fetchone() == (maintenance.identity.store_uuid,)
            with pytest.raises(sqlite3.DatabaseError, match="not authorized"):
                copy.execute("UPDATE store_meta SET generation = 9 WHERE id = 1")
        finally:
            copy.close()

    def test_no_identity_stamp_and_no_marker_are_written_for_a_generation(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        assert sorted(entry.name for entry in root.iterdir()) == sorted(
            [f"{RUN_ID}{mod.GENERATION_SUFFIX}", f"{RUN_ID}{mod.MANIFEST_SUFFIX}"]
        )
        assert Path(result.path).name == f"{RUN_ID}{mod.GENERATION_SUFFIX}"
        assert not any("marker" in entry.name for entry in root.iterdir())


class TestManifest:
    def test_the_manifest_fields_are_the_pinned_set(self) -> None:
        assert mod.MANIFEST_FIELDS == {
            "backup_id",
            "store_uuid",
            "generation",
            "user_version",
            "schema_fingerprint",
            "row_count",
            "verified_at",
            "source_store_path_hash",
        }

    def test_the_manifest_describes_the_verified_generation(
        self, granted: Granted
    ) -> None:
        runtime, maintenance, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        manifest = mod.read_manifest(root / f"{RUN_ID}{mod.MANIFEST_SUFFIX}")
        assert manifest is not None
        assert manifest == result.manifest
        assert set(manifest) == mod.MANIFEST_FIELDS
        assert manifest["backup_id"] == RUN_ID
        assert manifest["store_uuid"] == maintenance.identity.store_uuid
        assert manifest["generation"] == maintenance.identity.generation
        assert manifest["user_version"] == maintenance.identity.user_version
        assert manifest["schema_fingerprint"] == maintenance.identity.schema_fingerprint
        assert manifest["row_count"] == 1
        assert (
            manifest["source_store_path_hash"]
            == hashlib.sha256(str(runtime.identity.path).encode("utf-8")).hexdigest()
        )
        # The manifest carries no raw path, only the hashed source path.
        assert str(root) not in dumps(manifest)

    def test_the_manifest_exists_only_after_verification_and_before_the_record(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        assert MANIFEST_AT_APPEND == [dumps(result.manifest)]
        assert root.stat().st_mode & 0o777 == mod.DIRECTORY_MODE == 0o700
        assert Path(result.path).stat().st_mode & 0o777 == mod.FILE_MODE == 0o600
        assert (
            root / f"{RUN_ID}{mod.MANIFEST_SUFFIX}"
        ).stat().st_mode & 0o777 == mod.FILE_MODE

    def test_a_name_outside_the_root_is_refused(self, granted: Granted) -> None:
        _, _, root = granted
        with pytest.raises(mod.BackupError, match="outside the configured root"):
            mod.generation_path(root, "../escape", mod.GENERATION_SUFFIX)

    def test_an_empty_run_id_cannot_name_a_generation(self, granted: Granted) -> None:
        _, maintenance, root = granted
        with pytest.raises(mod.BackupError, match="cannot name a generation"):
            mod.run_backup(
                maintenance,
                append=_recorder(root),
                config=_config(str(root), 10),
                request=_request(),
                run_id="",
            )
        assert not root.exists()
        assert EMITTED == []

    def test_a_kind_other_than_backup_is_refused(self, granted: Granted) -> None:
        _, maintenance, root = granted
        request = protocol.parse_maintenance_request(
            {"kind": protocol.KIND_VERIFY, "arguments": {}}
        )
        with pytest.raises(mod.BackupError, match="not the backup kind"):
            mod.run_backup(
                maintenance,
                append=_recorder(root),
                config=_config(str(root), 10),
                request=request,
                run_id=RUN_ID,
            )
        assert not root.exists()
        assert EMITTED == []


class TestRetention:
    def test_retention_removes_the_oldest_generations_beyond_the_count(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        runs = [_run(granted, run_id=f"run-{n}", generations=2) for n in (1, 2, 3)]
        # The same-second `verified_at` values tie, so retention orders by (verified_at,
        # backup_id) and drops the first.
        assert runs[2].removed == ["run-1"]
        assert sorted(entry.name for entry in root.iterdir()) == sorted(
            [
                f"run-2{mod.GENERATION_SUFFIX}",
                f"run-2{mod.MANIFEST_SUFFIX}",
                f"run-3{mod.GENERATION_SUFFIX}",
                f"run-3{mod.MANIFEST_SUFFIX}",
            ]
        )

    def test_retention_never_removes_a_generation_whose_manifest_is_unreadable(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        _run(granted, run_id="run-1", generations=1)
        # The first manifest is made unreadable after acceptance: it stays and is not counted, so
        # the later runs remove the second generation, not the first.
        (root / f"run-1{mod.MANIFEST_SUFFIX}").write_text("not json", encoding="utf-8")
        second = _run(granted, run_id="run-2", generations=1)
        assert second.removed == []
        third = _run(granted, run_id="run-3", generations=1)
        assert third.removed == ["run-2"]
        assert mod.read_manifest(root / f"run-1{mod.MANIFEST_SUFFIX}") is None
        assert sorted(entry.name for entry in root.iterdir()) == sorted(
            [
                f"run-1{mod.GENERATION_SUFFIX}",
                f"run-1{mod.MANIFEST_SUFFIX}",
                f"run-3{mod.GENERATION_SUFFIX}",
                f"run-3{mod.MANIFEST_SUFFIX}",
            ]
        )

    def test_a_generation_without_a_manifest_is_never_removed_by_retention(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        result = _run(granted, run_id="run-1", generations=1)
        (root / f"run-1{mod.MANIFEST_SUFFIX}").unlink()
        fourth = _run(granted, run_id="run-4", generations=1)
        assert fourth.removed == []
        assert Path(result.path).is_file()


class TestRecord:
    def test_the_record_names_the_accepted_generation_as_a_hash(
        self, granted: Granted
    ) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        event = EMITTED[0]
        assert event.event_type == "maintenance_op"
        assert event.details_json == {
            "op": "backup",
            "backup_id": RUN_ID,
            "rows_returned": "1",
            "path_hash": hashlib.sha256(result.path.encode("utf-8")).hexdigest(),
            "format": "",
            "truncated": "",
        }
        # An absolute path cannot enter `details_json`: the record carries its hash.
        assert str(root) not in str(event.details_json)

    def test_the_record_is_appended_after_acceptance(self, granted: Granted) -> None:
        runtime, _, root = granted
        runtime.append(_event(1))
        result = _run(granted, recorder=_recorder(root))
        assert Path(result.path).is_file()
        assert MANIFEST_AT_APPEND == [dumps(result.manifest)]
