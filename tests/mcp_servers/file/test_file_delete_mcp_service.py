"""
tests/test_file_delete_mcp_service.py
Unit tests for DeleteFileService dry_run paths (delete_file, delete_directory).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from audit_store.client import AuditUnavailableError
from mcp_servers import dispatch
from mcp_servers.dispatch import _duplicate_cache, _to_call_tool_response, dispatch_tool
from mcp_servers.execution_context import ExecutionContext
from mcp_servers.file.delete_models import (
    DeleteDirectoryRequest,
    DeleteFileRequest,
)
from mcp_servers.file.delete_service import DeleteFileService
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


@pytest.fixture()
def service(tmp_path: Path) -> DeleteFileService:
    return DeleteFileService(
        allowed_dirs=[tmp_path],
        audit_log_path=str(tmp_path / "audit.log"),
    )


# ── delete_file dry_run ───────────────────────────────────────────────────────


class TestDeleteFileDryRun:
    def test_dry_run_does_not_delete_file(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "keep.txt"
        target.write_text("keep", encoding="utf-8")
        req = DeleteFileRequest(path=str(target), dry_run=True)
        result = service.delete_file(req)
        assert target.exists()
        assert result.deleted is False

    def test_dry_run_returns_file_info(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "info.txt"
        target.write_text("data", encoding="utf-8")
        req = DeleteFileRequest(path=str(target), dry_run=True)
        result = service.delete_file(req)
        assert "size=" in result.file_info
        assert "mtime=" in result.file_info

    def test_dry_run_false_deletes_file(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "delete_me.txt"
        target.write_text("bye", encoding="utf-8")
        req = DeleteFileRequest(path=str(target), dry_run=False)
        result = service.delete_file(req)
        assert result.deleted is True
        assert not target.exists()

    def test_dry_run_stat_error_returns_error_info(
        self,
        service: DeleteFileService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """OSError from stat() inside the dry_run block must return descriptive info."""
        import pathlib

        target = tmp_path / "statfail.txt"
        target.write_text("x", encoding="utf-8")

        # Patch Path.stat to fail for this specific file during dry_run.
        # Also bypass _require_file because exists() calls stat() internally,
        # which would make the file appear non-existent before the dry_run block.
        original_stat = pathlib.Path.stat

        def _bad_stat(self: pathlib.Path, **kwargs: object) -> object:
            if str(self) == str(target):
                raise OSError("no stat")
            return original_stat(self)

        monkeypatch.setattr(pathlib.Path, "stat", _bad_stat)
        monkeypatch.setattr(service, "_require_file", lambda *_: None)
        req = DeleteFileRequest(path=str(target), dry_run=True)
        result = service.delete_file(req)
        assert result.deleted is False
        assert "stat error" in result.file_info


# ── delete_directory dry_run ──────────────────────────────────────────────────


class TestDeleteDirectoryDryRun:
    def test_dry_run_does_not_delete_directory(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        d = tmp_path / "mydir"
        d.mkdir()
        (d / "a.txt").write_text("a", encoding="utf-8")
        req = DeleteDirectoryRequest(path=str(d), dry_run=True)
        result = service.delete_directory(req)
        assert d.exists()
        assert result.deleted is False

    def test_dry_run_counts_files_and_sizes(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        d = tmp_path / "counted"
        d.mkdir()
        (d / "a.txt").write_text("aaa", encoding="utf-8")
        (d / "b.txt").write_text("bb", encoding="utf-8")
        req = DeleteDirectoryRequest(path=str(d), dry_run=True)
        result = service.delete_directory(req)
        assert "2 files" in result.dir_info
        assert "5 bytes" in result.dir_info

    def test_dry_run_empty_directory(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        d = tmp_path / "empty"
        d.mkdir()
        req = DeleteDirectoryRequest(path=str(d), dry_run=True)
        result = service.delete_directory(req)
        assert "0 files" in result.dir_info

    def test_dry_run_false_deletes_directory(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        d = tmp_path / "gone"
        d.mkdir()
        req = DeleteDirectoryRequest(path=str(d), recursive=False, dry_run=False)
        result = service.delete_directory(req)
        assert result.deleted is True
        assert not d.exists()

    def test_dry_run_truncation_at_max_files(
        self,
        service: DeleteFileService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        import mcp_servers.file.delete_service as svc_module

        monkeypatch.setattr(svc_module, "_DRY_RUN_MAX_FILES", 2)
        d = tmp_path / "many"
        d.mkdir()
        for i in range(5):
            (d / f"{i}.txt").write_text("x", encoding="utf-8")
        req = DeleteDirectoryRequest(path=str(d), dry_run=True)
        result = service.delete_directory(req)
        # Should show "2+" to indicate truncation
        assert "+" in result.dir_info

    def test_dry_run_file_stat_error_skipped(
        self,
        service: DeleteFileService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """OSError from individual file stat() in walk must be skipped gracefully."""
        from pathlib import Path as _Path

        import mcp_servers.file.delete_service as svc_module

        d = tmp_path / "walkdir"
        d.mkdir()
        (d / "ok.txt").write_text("ok", encoding="utf-8")

        original_stat = _Path.stat

        def _bad_stat(self: _Path, **kwargs: object) -> object:
            if self.name == "ok.txt":
                raise OSError("simulated stat error")
            return original_stat(self)

        monkeypatch.setattr(svc_module.Path, "stat", _bad_stat)
        req = DeleteDirectoryRequest(path=str(d), dry_run=True)
        result = service.delete_directory(req)
        # File with stat error should be skipped; no crash
        assert "files" in result.dir_info


# ── async fmt_* handlers ──────────────────────────────────────────────────────


class TestFmtHandlersDryRun:
    @pytest.mark.asyncio
    async def test_fmt_delete_file_dry_run(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "f.txt"
        target.write_text("data", encoding="utf-8")
        text, outcome = await service.fmt_delete_file(
            {"path": str(target), "dry_run": True}
        )
        assert "Dry-run" in text
        assert str(target) in text
        assert outcome == ""

    @pytest.mark.asyncio
    async def test_fmt_delete_directory_dry_run(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        d = tmp_path / "dir"
        d.mkdir()
        text, outcome = await service.fmt_delete_directory(
            {"path": str(d), "dry_run": True}
        )
        assert "Dry-run" in text
        assert str(d) in text
        assert outcome == ""


# ── write_outcome end to end (filemcp003 AC-1, AC-4) ──────────────────────────


def _refuse_nth_append(
    fixture: AuditClientFixture,
    n: int,
    exc: BaseException,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Make the Writer seam refuse the n-th append with the typed failure state (REQ-005). Every
    other append still records, so the intent record stays and only the completion append fails."""
    real = fixture.writer.append
    state = {"n": 0}

    def append(event):
        state["n"] += 1
        if state["n"] == n:
            raise exc
        return real(event)

    monkeypatch.setattr(fixture.writer, "append", append)


def _ctx(key: str) -> ExecutionContext:
    """The context an applied side-effecting call needs: the key."""
    return ExecutionContext(
        request_id="",
        session_id="",
        idempotency_key=key,
        execution_mode="applied",
    )


class TestResponseWriteOutcomeEndToEnd:
    """Pins the service-to-control-response propagation for both delete tools."""

    @pytest.fixture(autouse=True)
    def _isolated_overlay(self, monkeypatch: pytest.MonkeyPatch):
        """Run on the degraded overlay path with the declared retry policies the
        delete tools carry, so a keyed applied call dispatches."""
        import mcp_servers.dispatch as dispatch_mod

        _duplicate_cache.clear()
        monkeypatch.setattr(dispatch_mod, "_dedup_store", None)
        monkeypatch.setattr(dispatch_mod, "_dedup_config", None)
        monkeypatch.setattr(dispatch_mod, "_dedup_disabled", True)
        monkeypatch.setattr(
            dispatch_mod,
            "_tool_retry_policies",
            {
                "delete_file": "same_logical_call_only",
                "delete_directory": "same_logical_call_only",
            },
        )
        yield
        _duplicate_cache.clear()

    @pytest.mark.asyncio
    async def test_file_audit_failure_reaches_control_response(
        self,
        service: DeleteFileService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        audit: AuditClientFixture,
    ) -> None:
        target = tmp_path / "f.txt"
        target.write_text("data", encoding="utf-8")
        # The intent append succeeds, the completion append is refused.
        _refuse_nth_append(
            audit, 2, AuditUnavailableError("writer unavailable"), monkeypatch
        )
        result = await dispatch_tool(
            service.get_dispatch_table(),
            "delete_file",
            {"path": str(target)},
            _ctx("e2e-file-fail"),
        )
        assert len(audit.events) == 1
        assert not result.is_error
        assert not target.exists()
        assert result.write_outcome == APPLIED_AUDIT_FAILED
        response = _to_call_tool_response(result)
        assert response.write_outcome == APPLIED_AUDIT_FAILED
        assert APPLIED_AUDIT_FAILED in response.result

    @pytest.mark.asyncio
    async def test_directory_audit_failure_reaches_control_response(
        self,
        service: DeleteFileService,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        audit: AuditClientFixture,
    ) -> None:
        d = tmp_path / "dir"
        d.mkdir()
        _refuse_nth_append(
            audit, 2, AuditUnavailableError("writer connection lost"), monkeypatch
        )
        result = await dispatch_tool(
            service.get_dispatch_table(),
            "delete_directory",
            {"path": str(d), "recursive": True},
            _ctx("e2e-dir-fail"),
        )
        assert len(audit.events) == 1
        assert not result.is_error
        assert not d.exists()
        assert result.write_outcome == APPLIED_AUDIT_FAILED
        response = _to_call_tool_response(result)
        assert response.write_outcome == APPLIED_AUDIT_FAILED
        assert APPLIED_AUDIT_FAILED in response.result

    @pytest.mark.asyncio
    async def test_normal_success_shows_empty_default(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "ok.txt"
        target.write_text("data", encoding="utf-8")
        result = await dispatch_tool(
            service.get_dispatch_table(),
            "delete_file",
            {"path": str(target)},
            _ctx("e2e-file-ok"),
        )

        assert not result.is_error
        assert result.write_outcome == ""  # AC-4: no classified outcome
        assert _to_call_tool_response(result).write_outcome == ""

    @pytest.mark.asyncio
    async def test_normal_directory_success_shows_empty_default(
        self, service: DeleteFileService, tmp_path: Path
    ) -> None:
        d = tmp_path / "okdir"
        d.mkdir()
        result = await dispatch_tool(
            service.get_dispatch_table(),
            "delete_directory",
            {"path": str(d), "recursive": True},
            _ctx("e2e-dir-ok"),
        )

        assert not result.is_error
        assert result.write_outcome == ""
        assert _to_call_tool_response(result).write_outcome == ""


# ── path allowlist security ───────────────────────────────────────────────────


class TestPathAllowlist:
    def test_delete_outside_allowed_dir_raises_403(
        self, service: DeleteFileService, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        from mcp_servers.file.common import FileAuthorizationError

        target = tmp_path / "f.txt"
        target.write_text("x")
        req = DeleteFileRequest(path="/etc/shadow", dry_run=True)
        with pytest.raises(FileAuthorizationError):
            service.delete_file(req)

    def test_delete_inside_allowed_dir_succeeds(
        self, service: DeleteFileService, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        target = tmp_path / "f.txt"
        target.write_text("x")
        req = DeleteFileRequest(path=str(target), dry_run=True)
        result = service.delete_file(req)
        assert result is not None


class TestDeleteDirectoryRecursiveSafety:
    def test_recursive_delete_of_allowed_root_raises_auth_error(
        self, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        from mcp_servers.file.common import FileAuthorizationError

        svc = DeleteFileService(
            allowed_dirs=[tmp_path],
            audit_log_path=str(tmp_path / "audit.log"),
        )
        (tmp_path / "subdir").mkdir()
        req = DeleteDirectoryRequest(path=str(tmp_path), recursive=True)
        with pytest.raises(FileAuthorizationError, match="allowed root"):
            svc.delete_directory(req)

    def test_recursive_delete_of_subdir_succeeds(
        self, service: DeleteFileService, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        subdir = tmp_path / "toremove"
        subdir.mkdir()
        (subdir / "file.txt").write_text("data", encoding="utf-8")
        req = DeleteDirectoryRequest(path=str(subdir), recursive=True)
        result = service.delete_directory(req)
        assert result.deleted is True
        assert not subdir.exists()

    def test_non_recursive_root_directory_blocked_by_guard(
        self, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        """REQ-007: the allowed-root guard fires for non-recursive deletes too."""
        from mcp_servers.file.common import FileAuthorizationError

        svc = DeleteFileService(
            allowed_dirs=[tmp_path],
            audit_log_path=str(tmp_path / "audit.log"),
        )
        req = DeleteDirectoryRequest(path=str(tmp_path), recursive=False)
        with pytest.raises(FileAuthorizationError, match="allowed root"):
            svc.delete_directory(req)
        assert tmp_path.exists()
