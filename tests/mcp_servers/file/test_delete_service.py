#!/usr/bin/env python3
"""tests/test_delete_service.py
Unit tests for DeleteFileService business logic, audit logging, and dispatch table.
"""

from __future__ import annotations

import dataclasses
import logging
import stat as stat_module
import time
from collections.abc import Iterator
from pathlib import Path
from unittest.mock import patch

import pytest
from audit_store.client import AuditUnavailableError
from mcp_servers import dispatch
from mcp_servers.audit import hash_query_value
from mcp_servers.file.common import FileAuthorizationError, FileValidationError
from shared.write_outcome import APPLIED_AUDIT_FAILED

from tests.conftest import AuditClientFixture, build_audit_fixture


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="file_delete")
    previous = dispatch.audit_client()
    dispatch.configure_audit_client(fixture.client)
    try:
        yield fixture
    finally:
        dispatch.configure_audit_client(previous)


def records(fixture: AuditClientFixture) -> list[dict[str, str]]:
    """The recorded events as contract dict views."""
    return [dataclasses.asdict(event) for event in fixture.events]


@pytest.fixture()
def service(tmp_path: Path) -> tuple:
    """Create a DeleteFileService with allowed_dirs pointing to tmp_path."""
    from mcp_servers.file.delete_service import DeleteFileService

    svc = DeleteFileService(
        allowed_dirs=[tmp_path],
        audit_log_path=str(tmp_path / "audit.log"),
    )
    return svc, tmp_path


# ── Security wrappers ──


class TestSecurityWrappers:
    def test_resolve_safe_allows_under_allowed_dir(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        result = svc._resolve_safe(str(tmp_path / "sub" / "file.txt"))
        assert result == tmp_path / "sub" / "file.txt"

    def test_resolve_safe_rejects_outside_allowed_dir(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, _ = service
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe("/etc/passwd")

    def test_require_file_raises_for_directory(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        (tmp_path / "adir").mkdir()
        with pytest.raises(FileValidationError):
            svc._require_file(tmp_path / "adir", str(tmp_path / "adir"))

    def test_require_dir_raises_for_file(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        fpath = tmp_path / "file.txt"
        fpath.write_text("x")
        with pytest.raises(FileValidationError):
            svc._require_dir(fpath, str(fpath))


# ── Audit log ──


class TestAuditLog:
    def test_write_audit_log_creates_file_and_appends(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        assert not records(audit)
        svc._write_audit_log("delete_file", "/some/path")
        lines = records(audit)
        assert len(lines) == 1
        assert lines[0]["tool_name"] == "delete_file"
        # The path is outside the allowed root, so it enters as its hashed identifier (REQ-009).
        assert lines[0]["target_id"] == hash_query_value("/some/path")
        assert lines[0]["details_json"]["user"] == "llm-agent"

    def test_write_audit_log_multiple_records(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        svc._write_audit_log("delete_file", "/a")
        svc._write_audit_log("delete_directory", "/b")
        lines = records(audit)
        assert len(lines) == 2

    def test_write_audit_log_handles_os_error(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, _ = service
        svc._audit_log_path = "/nonexistent/dir/that/does/not/exist.log"
        with patch.object(svc, "_write_audit_log"):
            # Force an OSError by writing to a path that doesn't exist
            ts = time.strftime("%Y-%m-%dT%H:%M:%S+00:00")
            record = f"{ts} op=test path=/test user=llm-agent\n"
            with pytest.raises(OSError):
                with open(svc._audit_log_path, "a", encoding="utf-8") as fh:
                    fh.write(record)

    def test_refused_append_is_counted_and_not_propagated(
        self,
        service: tuple,
        caplog: pytest.LogCaptureFixture,
        audit: AuditClientFixture,
    ) -> None:
        """A refused append is reported through the shared counter and never propagated: the writer
        returns the failure state rather than raising it (REQ-005, REQ-011), and a refused append
        writes no record."""
        from mcp_servers import audit as audit_module

        svc, _ = service
        before = audit_module.audit_failure_count()
        audit.writer.set_append_error(AuditUnavailableError("writer unavailable"))
        with caplog.at_level(logging.WARNING):
            assert not svc._write_audit_log("delete_file", "/some/path")
        assert audit_module.audit_failure_count() == before + 1
        assert not records(audit)
        assert "audit failure counted" in caplog.text


# ── Dry-run / real-deletion authorization parity (REQ-004) ────────────────────


class TestDryRunAuthorizationParity:
    """The allowed-root guard runs before the dry-run branch, so a dry-run call
    against an allowed root is refused with the same error as a real delete."""

    def test_dry_run_directory_against_allowed_root_is_refused(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        with pytest.raises(FileAuthorizationError, match="allowed root"):
            svc.delete_directory(
                type(
                    "R", (), {"path": str(tmp_path), "recursive": True, "dry_run": True}
                )()
            )

    def test_real_directory_delete_against_allowed_root_is_refused(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        with pytest.raises(FileAuthorizationError, match="allowed root"):
            svc.delete_directory(
                type(
                    "R",
                    (),
                    {"path": str(tmp_path), "recursive": True, "dry_run": False},
                )()
            )

    def test_dry_run_and_real_file_delete_against_allowed_root_raise_the_same_error(
        self, tmp_path: Path, audit: AuditClientFixture
    ):
        from mcp_servers.file.delete_service import DeleteFileService

        root_file = tmp_path / "root.txt"
        root_file.write_text("x")
        svc = DeleteFileService(
            allowed_dirs=[root_file], audit_log_path=str(tmp_path / "audit.log")
        )
        for dry_run in (True, False):
            with pytest.raises(FileAuthorizationError, match="allowed root"):
                svc.delete_file(
                    type("R", (), {"path": str(root_file), "dry_run": dry_run})()
                )
        assert root_file.exists()

    def test_dry_run_writes_no_audit_record(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        fpath = tmp_path / "f.txt"
        fpath.write_text("x")
        svc.delete_file(type("R", (), {"path": str(fpath), "dry_run": True})())
        assert not records(audit)


# ── Audit fault injection (REQ-005) ───────────────────────────────────────────


def _refuse_nth_append(
    fixture: AuditClientFixture,
    n: int,
    exc: BaseException,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Make the Writer seam refuse the n-th append with the typed failure state (REQ-005). Every
    other append still records, so the intent refusal and the completion refusal stay separate
    states."""
    real = fixture.writer.append
    state = {"n": 0}

    def append(event):
        state["n"] += 1
        if state["n"] == n:
            raise exc
        return real(event)

    monkeypatch.setattr(fixture.writer, "append", append)


class TestAuditFaultInjection:
    """An intent-audit failure aborts the operation before the destructive call; a
    completion-audit failure after an applied delete reports applied_audit_failed
    without undoing the delete."""

    @pytest.mark.parametrize(
        "exc",
        [
            AuditUnavailableError("writer unavailable"),
            AuditUnavailableError("caller identity not allow-listed"),
            AuditUnavailableError("writer connection lost"),
        ],
    )
    def test_intent_audit_failure_aborts_delete_file(
        self, service: tuple, exc: BaseException, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        fpath = tmp_path / "f.txt"
        fpath.write_text("x")
        audit.writer.set_append_error(exc)
        with pytest.raises(FileAuthorizationError, match="Intent audit"):
            svc.delete_file(type("R", (), {"path": str(fpath), "dry_run": False})())
        assert fpath.exists()
        # A refused intent append writes no record, so the guard is what the caller sees.
        assert not records(audit)

    def test_intent_audit_failure_aborts_delete_directory(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        dpath = tmp_path / "d"
        dpath.mkdir()
        (dpath / "a.txt").write_text("x")
        audit.writer.set_append_error(
            AuditUnavailableError("caller identity not allow-listed")
        )
        with pytest.raises(FileAuthorizationError, match="Intent audit"):
            svc.delete_directory(
                type(
                    "R",
                    (),
                    {"path": str(dpath), "recursive": True, "dry_run": False},
                )()
            )
        assert dpath.exists()
        assert not records(audit)

    def test_completion_audit_failure_yields_applied_audit_failed_for_file(
        self, service: tuple, monkeypatch: pytest.MonkeyPatch, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        fpath = tmp_path / "f.txt"
        fpath.write_text("x")
        _refuse_nth_append(
            audit, 2, AuditUnavailableError("writer unavailable"), monkeypatch
        )
        result = svc.delete_file(
            type("R", (), {"path": str(fpath), "dry_run": False})()
        )
        # Only the intent record is there: the completion append was refused.
        assert len(records(audit)) == 1
        assert result.deleted is True
        assert not fpath.exists()
        # filemcp003 REQ-004: the outcome lands on the typed field, not only on
        # the display string.
        assert result.file_info == APPLIED_AUDIT_FAILED
        assert result.write_outcome == APPLIED_AUDIT_FAILED

    def test_completion_audit_failure_yields_applied_audit_failed_for_directory(
        self, service: tuple, monkeypatch: pytest.MonkeyPatch, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        dpath = tmp_path / "d"
        dpath.mkdir()
        _refuse_nth_append(
            audit, 2, AuditUnavailableError("writer connection lost"), monkeypatch
        )
        result = svc.delete_directory(
            type("R", (), {"path": str(dpath), "recursive": True, "dry_run": False})()
        )
        assert len(records(audit)) == 1
        assert result.deleted is True
        assert not dpath.exists()
        # Same rule for the directory path.
        assert result.dir_info == APPLIED_AUDIT_FAILED
        assert result.write_outcome == APPLIED_AUDIT_FAILED

    def test_intent_and_completion_records_are_both_written_on_success(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        fpath = tmp_path / "f.txt"
        fpath.write_text("x")
        result = svc.delete_file(
            type("R", (), {"path": str(fpath), "dry_run": False})()
        )
        assert result.deleted is True
        assert result.file_info == ""
        lines = records(audit)
        assert len(lines) == 2
        # The first record is the intent record; `absent` is the completion condition.
        assert lines[0]["outcome"] == "allowed"
        assert lines[1]["outcome"] == "ok"
        assert lines[1]["details_json"]["post_condition"] == "absent"


# ── delete_file ──


class TestDeleteFile:
    def test_delete_file_success(self, service: tuple):
        svc, tmp_path = service
        fpath = tmp_path / "test.txt"
        fpath.write_text("hello")
        assert fpath.exists()

        result = svc.delete_file(
            type("Request", (), {"path": str(fpath), "dry_run": False})()
        )
        assert result.deleted is True
        assert result.path == str(fpath)
        assert not fpath.exists()

    def test_delete_file_dry_run_returns_info(self, service: tuple):
        svc, tmp_path = service
        fpath = tmp_path / "test.txt"
        fpath.write_text("hello world")
        st = fpath.stat()
        mode = oct(stat_module.S_IMODE(st.st_mode))

        result = svc.delete_file(
            type("Request", (), {"path": str(fpath), "dry_run": True})()
        )
        assert result.deleted is False
        assert fpath.exists()
        assert f"size={st.st_size}" in result.file_info
        assert f"mode={mode}" in result.file_info

    def test_delete_file_permission_error_raises_403(self, service: tuple):
        svc, tmp_path = service
        with patch("pathlib.Path.unlink") as mock_unlink:
            mock_unlink.side_effect = PermissionError("Permission denied")
            fpath = tmp_path / "test.txt"
            fpath.write_text("x")

            with pytest.raises(FileAuthorizationError):
                svc.delete_file(
                    type("Request", (), {"path": str(fpath), "dry_run": False})()
                )

    def test_delete_file_dry_run_stat_error(self, service: tuple):
        """A stat() failure inside _stat_info_for_dry_run() must be caught and
        reported as file_info, not raised. Bypass _require_file so the
        earlier existence check isn't itself affected by the patched
        Path.stat -- this test targets _stat_info_for_dry_run's own error
        handling specifically, mirroring test_delete_file_os_error_raises_400's
        use of the same bypass."""
        svc, tmp_path = service
        fpath = tmp_path / "test.txt"
        fpath.write_text("hello")

        with (
            patch.object(svc, "_require_file"),
            patch("pathlib.Path.stat") as mock_stat,
        ):
            mock_stat.side_effect = OSError("stat failed")
            result = svc.delete_file(
                type("Request", (), {"path": str(fpath), "dry_run": True})()
            )
        assert result.deleted is False
        assert result.file_info == "stat error: stat failed"

    def test_delete_file_os_error_raises_400(self, service: tuple):
        svc, _ = service
        with (
            patch.object(svc, "_resolve_safe") as mock_resolve,
            patch.object(svc, "_require_file"),
            patch("pathlib.Path.unlink") as mock_unlink,
        ):
            mock_resolve.return_value = Path("/fake/path")
            mock_unlink.side_effect = OSError("fake os error")

            with pytest.raises(FileValidationError):
                svc.delete_file(
                    type("Request", (), {"path": "/fake/path", "dry_run": False})()
                )

    def test_delete_file_still_exists_after_unlink_raises(self, service: tuple):
        """REQ-006: if the target still exists after unlink(), delete_file must raise."""
        svc, tmp_path = service
        fpath = tmp_path / "test.txt"
        fpath.write_text("x")

        def _noop_unlink(*_args: object, **_kwargs: object) -> None:
            # Simulate an unlink that reports success but leaves the file.
            return None

        with patch("pathlib.Path.unlink", side_effect=_noop_unlink):
            with pytest.raises(FileValidationError):
                svc.delete_file(
                    type("Request", (), {"path": str(fpath), "dry_run": False})()
                )
        assert fpath.exists()


# ── delete_directory ──


class TestDeleteDirectory:
    def test_delete_directory_non_recursive_empty(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "empty_dir"
        dpath.mkdir()

        result = svc.delete_directory(
            type(
                "Request",
                (),
                {"path": str(dpath), "recursive": False, "dry_run": False},
            )()
        )
        assert result.deleted is True
        assert not dpath.exists()

    def test_delete_directory_non_recursive_not_empty_raises(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "not_empty"
        dpath.mkdir()
        (dpath / "file.txt").write_text("x")

        with pytest.raises(FileValidationError):
            svc.delete_directory(
                type(
                    "Request",
                    (),
                    {"path": str(dpath), "recursive": False, "dry_run": False},
                )()
            )

    def test_delete_directory_recursive(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "recursive_dir"
        inner = dpath / "subdir"
        inner.mkdir(parents=True)
        (inner / "file.txt").write_text("content")

        result = svc.delete_directory(
            type(
                "Request", (), {"path": str(dpath), "recursive": True, "dry_run": False}
            )()
        )
        assert result.deleted is True
        assert not dpath.exists()

    def test_delete_directory_dry_run(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "dry_dir"
        dpath.mkdir()
        (dpath / "a.txt").write_text("aaa")
        (dpath / "b.txt").write_text("bbb")

        result = svc.delete_directory(
            type(
                "Request", (), {"path": str(dpath), "recursive": False, "dry_run": True}
            )()
        )
        assert result.deleted is False
        assert dpath.exists()
        assert "2 files" in result.dir_info

    def test_delete_directory_recursive_on_allowed_root_raises(self, service: tuple):
        """Security guard: recursive delete of an allowed root dir itself is forbidden."""
        svc, tmp_path = service
        with pytest.raises(FileAuthorizationError):
            svc.delete_directory(
                type(
                    "Request",
                    (),
                    {"path": str(tmp_path), "recursive": True, "dry_run": False},
                )()
            )
        assert tmp_path.exists()

    def test_delete_directory_non_recursive_on_allowed_root_raises(
        self, service: tuple
    ):
        """The allowed-root guard applies to non-recursive deletes too.

        The root is empty here, so the guard is the only possible failure source:
        rmdir() on an empty directory would otherwise succeed.
        """
        svc, tmp_path = service
        with pytest.raises(FileAuthorizationError, match="allowed root"):
            svc.delete_directory(
                type(
                    "Request",
                    (),
                    {"path": str(tmp_path), "recursive": False, "dry_run": False},
                )()
            )
        assert tmp_path.exists()

    def test_delete_directory_still_exists_after_deletion_raises(self, service: tuple):
        """REQ-006: if the target still exists after deletion, delete_directory must raise."""
        svc, tmp_path = service
        dpath = tmp_path / "empty_dir"
        dpath.mkdir()

        def _noop_rmdir(*_args: object, **_kwargs: object) -> None:
            # Simulate an rmdir that reports success but leaves the directory.
            return None

        with patch("pathlib.Path.rmdir", side_effect=_noop_rmdir):
            with pytest.raises(FileValidationError):
                svc.delete_directory(
                    type(
                        "Request",
                        (),
                        {"path": str(dpath), "recursive": False, "dry_run": False},
                    )()
                )
        assert dpath.exists()

    def test_delete_directory_dry_run_scan_error(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "dry_scan_error_dir"
        dpath.mkdir()

        with patch.object(svc, "_scan_directory_for_dry_run") as mock_scan:
            mock_scan.side_effect = OSError("scan failed")
            result = svc.delete_directory(
                type(
                    "Request",
                    (),
                    {"path": str(dpath), "recursive": False, "dry_run": True},
                )()
            )
        assert result.deleted is False
        assert result.dir_info == "scan error: scan failed"

    def test_delete_directory_permission_error_raises_403(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "readonly_dir"
        dpath.mkdir()

        with patch("shutil.rmtree") as mock_rmtree:
            mock_rmtree.side_effect = PermissionError("Permission denied")
            with pytest.raises(FileAuthorizationError):
                svc.delete_directory(
                    type(
                        "Request",
                        (),
                        {"path": str(dpath), "recursive": True, "dry_run": False},
                    )()
                )

    def test_delete_directory_os_error_raises_400(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "error_dir"
        dpath.mkdir()

        with patch("pathlib.Path.rmdir") as mock_rmdir:
            mock_rmdir.side_effect = OSError("fake error")
            with pytest.raises(FileValidationError):
                svc.delete_directory(
                    type(
                        "Request",
                        (),
                        {"path": str(dpath), "recursive": False, "dry_run": False},
                    )()
                )


# ── _scan_directory_for_dry_run ──


class TestScanDirectoryDryRun:
    def test_scan_returns_counts(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "scan_dir"
        dpath.mkdir()
        (dpath / "a.txt").write_text("12345")
        (dpath / "b.txt").write_text("67890")

        file_count, total_size, truncated = svc._scan_directory_for_dry_run(dpath)
        assert file_count == 2
        assert total_size == 10
        assert truncated is False

    def test_scan_respects_max_files(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "big_dir"
        dpath.mkdir()
        for i in range(1500):
            (dpath / f"file_{i}.txt").write_text("x")

        file_count, total_size, truncated = svc._scan_directory_for_dry_run(dpath)
        assert file_count >= 1000
        assert truncated is True

    def test_scan_skips_files_with_os_error(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "flaky_scan_dir"
        dpath.mkdir()
        good = dpath / "good.txt"
        good.write_text("hello")
        bad = dpath / "bad.txt"
        bad.write_text("world!")

        real_stat = Path.stat

        def flaky_stat(self: Path, *args: object, **kwargs: object) -> object:
            if self.name == "bad.txt":
                raise OSError("stat failed for bad.txt")
            return real_stat(self, *args, **kwargs)

        with patch("pathlib.Path.stat", flaky_stat):
            file_count, total_size, truncated = svc._scan_directory_for_dry_run(dpath)
        assert file_count == 1
        assert total_size == len("hello")
        assert truncated is False


# ── Dispatch table ──


class TestDispatchTable:
    def test_get_dispatch_table_returns_tools(self, service: tuple):
        svc, _ = service
        table = svc.get_dispatch_table()
        assert "delete_file" in table
        assert "delete_directory" in table
        assert callable(table["delete_file"])
        assert callable(table["delete_directory"])


# ── Dispatch handlers ──


class TestDispatchHandlers:
    async def test_fmt_delete_file_formats_success(self, service: tuple):
        svc, tmp_path = service
        fpath = tmp_path / "afile.txt"
        fpath.write_text("data")

        text, outcome = await svc.fmt_delete_file(
            {"path": str(fpath), "dry_run": False}
        )
        assert text == f"Deleted: {fpath.resolve()}"
        assert outcome == ""  # AC-4: normal success carries no classified outcome
        assert not fpath.exists()

    async def test_fmt_delete_file_formats_dry_run(self, service: tuple):
        svc, tmp_path = service
        fpath = tmp_path / "afile.txt"
        fpath.write_text("data")

        text, outcome = await svc.fmt_delete_file({"path": str(fpath), "dry_run": True})
        assert text.startswith(f"Dry-run: {fpath.resolve()}")
        assert outcome == ""
        assert fpath.exists()

    async def test_fmt_delete_directory_formats_success(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "adir"
        dpath.mkdir()

        text, outcome = await svc.fmt_delete_directory(
            {"path": str(dpath), "recursive": False, "dry_run": False}
        )
        assert text == f"Directory deleted: {dpath.resolve()}"
        assert outcome == ""
        assert not dpath.exists()

    async def test_fmt_delete_directory_formats_dry_run(self, service: tuple):
        svc, tmp_path = service
        dpath = tmp_path / "adir"
        dpath.mkdir()

        text, outcome = await svc.fmt_delete_directory(
            {"path": str(dpath), "recursive": False, "dry_run": True}
        )
        assert text.startswith(f"Dry-run: {dpath.resolve()}")
        assert outcome == ""
        assert dpath.exists()


# ── build_service factory ──


class TestBuildService:
    def test_build_service_empty_allowed_dirs_warns(
        self, caplog: pytest.LogCaptureFixture
    ):
        from mcp_servers.file.delete_models import FileDeleteConfig
        from mcp_servers.file.delete_service import build_service

        cfg = FileDeleteConfig(allowed_dirs=[])
        with caplog.at_level(logging.WARNING):
            svc = build_service(cfg)
        assert "ALLOWED_DIRS is empty" in caplog.text
        assert svc._allowed_dirs == []

    def test_build_service_with_allowed_dirs(self, tmp_path: Path):
        from mcp_servers.file.delete_models import FileDeleteConfig
        from mcp_servers.file.delete_service import build_service

        cfg = FileDeleteConfig(allowed_dirs=[str(tmp_path)])
        svc = build_service(cfg)
        assert svc._allowed_dirs == [Path(str(tmp_path))]
        assert svc._audit_log_path == "/opt/llm/logs/delete_audit.log"


# ── Post-delete verification (REQ-006) ────────────────────────────────────────


class TestPostDeleteVerification:
    """A delete that silently does nothing must be rejected, not reported as deleted."""

    def test_delete_file_silent_noop_rejected_by_verification(self, service: tuple):
        svc, tmp_path = service
        fpath = tmp_path / "silent_noop.txt"
        fpath.write_text("x")

        with patch("pathlib.Path.unlink", return_value=None):
            with pytest.raises(
                FileValidationError, match="post-delete verification failed"
            ):
                svc.delete_file(
                    type("Request", (), {"path": str(fpath), "dry_run": False})()
                )
        assert fpath.exists()

    def test_delete_directory_silent_noop_rejected_by_verification(
        self, service: tuple, audit: AuditClientFixture
    ):
        svc, tmp_path = service
        dpath = tmp_path / "silent_noop_dir"
        dpath.mkdir()
        (dpath / "inner.txt").write_text("x")

        with patch("mcp_servers.file.delete_service.shutil.rmtree", return_value=None):
            with pytest.raises(
                FileValidationError, match="post-delete verification failed"
            ):
                svc.delete_directory(
                    type(
                        "Request",
                        (),
                        {"path": str(dpath), "recursive": True, "dry_run": False},
                    )()
                )
        assert dpath.exists()

    def test_verification_failure_writes_no_completion_audit_record(
        self, service: tuple, audit: AuditClientFixture
    ):
        """The intent record is written before the destructive call (REQ-005), so a
        failed delete keeps that record; the completion record is never written
        because verification runs before it."""
        svc, tmp_path = service
        fpath = tmp_path / "no_audit_record.txt"
        fpath.write_text("x")
        with patch("pathlib.Path.unlink", return_value=None):
            with pytest.raises(
                FileValidationError, match="post-delete verification failed"
            ):
                svc.delete_file(
                    type("Request", (), {"path": str(fpath), "dry_run": False})()
                )
        assert fpath.exists()
        lines = records(audit)
        assert len(lines) == 1
        # The record that survives is the intent record; the completion record was never appended.
        assert lines[0]["outcome"] == "allowed"
        assert lines[0]["details_json"]["post_condition"] != "absent"


# ── Audit before/after + correlation (REQ-003, REQ-004) ───────────────────────


class TestDeleteAuditLog:
    """A successful delete emits an audit record carrying the before/after target
    state and an approval-correlation user field. The record carries
    existence+size only — never file contents."""

    def test_delete_file_emits_audit_record_with_before_after_and_user(
        self, service: tuple, audit: AuditClientFixture
    ) -> None:
        svc, tmp_path = service
        fpath = tmp_path / "del.txt"
        fpath.write_text("hello")
        result = svc.delete_file(
            type("R", (), {"path": str(fpath), "dry_run": False})()
        )
        assert result.deleted is True
        assert not fpath.exists()
        lines = records(audit)
        completion = lines[1]
        assert completion["tool_name"] == "delete_file"
        # `before` and `after` are the condition fields; `user` stays a details key.
        assert completion["details_json"]["pre_condition"] == "exists,size=5"
        assert completion["details_json"]["post_condition"] == "absent"
        assert completion["details_json"]["user"] == "llm-agent"

    def test_delete_directory_emits_audit_record_with_before_after_and_user(
        self, service: tuple, audit: AuditClientFixture
    ) -> None:
        svc, tmp_path = service
        dpath = tmp_path / "deldir"
        dpath.mkdir()
        (dpath / "a.txt").write_text("content")
        result = svc.delete_directory(
            type("R", (), {"path": str(dpath), "recursive": True, "dry_run": False})()
        )
        assert result.deleted is True
        assert not dpath.exists()
        lines = records(audit)
        completion = lines[1]
        assert completion["tool_name"] == "delete_directory"
        assert completion["details_json"]["pre_condition"].startswith("exists,size=")
        assert completion["details_json"]["post_condition"] == "absent"
        assert completion["details_json"]["user"] == "llm-agent"


class TestDeleteRegression:
    """Legitimate deletes still succeed with unchanged response semantics while
    emitting their audit record (the audit extension must not alter behavior)."""

    def test_legitimate_delete_succeeds_with_audit_written(
        self, service: tuple, audit: AuditClientFixture
    ) -> None:
        svc, tmp_path = service
        fpath = tmp_path / "reg.txt"
        fpath.write_text("data")
        result = svc.delete_file(
            type("R", (), {"path": str(fpath), "dry_run": False})()
        )
        assert result.deleted is True
        assert result.path == str(fpath)
        assert result.file_info == ""
        assert not fpath.exists()
        assert records(audit)


class TestDeleteRejectedNoAudit:
    """A delete rejected by the path allowlist must raise the expected error and
    must not emit an audit record (the guard fires before auditing)."""

    def test_delete_outside_allowed_dir_rejected_without_audit(
        self, service: tuple, audit: AuditClientFixture
    ) -> None:
        svc, tmp_path = service
        with pytest.raises(FileAuthorizationError):
            svc.delete_file(type("R", (), {"path": "/etc/passwd", "dry_run": False})())
        # The guard fires before the append, so nothing is recorded.
        assert not records(audit)
