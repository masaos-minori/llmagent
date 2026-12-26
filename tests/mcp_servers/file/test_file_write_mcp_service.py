"""
tests/test_file_write_mcp_service.py
Unit tests for WriteFileService dry_run paths (write_file, move_file).
"""

from __future__ import annotations

import dataclasses
from collections.abc import Iterator
from pathlib import Path
from typing import cast

import pytest
from audit_store.client import AuditUnavailableError
from mcp_servers import dispatch
from mcp_servers.file.common import FileAuthorizationError, FileValidationError
from mcp_servers.file.write_models import (
    CreateDirectoryRequest,
    EditFileRequest,
    EditOperation,
    MoveFileRequest,
    WriteFileRequest,
)
from mcp_servers.file.write_service import WriteFileService
from shared.write_outcome import APPLIED_AUDIT_FAILED

from tests.conftest import AuditClientFixture, build_audit_fixture


@pytest.fixture(autouse=True)
def audit() -> Iterator[AuditClientFixture]:
    """The shared audit-client fixture bound to this server's call boundary, built with the
    server key as its `service` (Plan row 24, REQ-001). The retired logger capture is the
    recorded event list, so an assertion reads the contract event through the fixture.
    """
    fixture = build_audit_fixture(service="file_write")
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
def service(tmp_path: Path) -> WriteFileService:
    return WriteFileService(
        allowed_dirs=[tmp_path],
        max_write_bytes=1024 * 1024,
    )


# ── write_file dry_run ────────────────────────────────────────────────────────


class TestWriteFileDryRun:
    def test_dry_run_new_file_does_not_create_file(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new.txt"
        req = WriteFileRequest(path=str(target), content="hello", dry_run=True)
        result = service.write_file(req)
        assert not target.exists()
        assert result.applied is False
        assert result.diff == ""

    def test_dry_run_new_file_returns_correct_size(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new.txt"
        req = WriteFileRequest(path=str(target), content="hello", dry_run=True)
        result = service.write_file(req)
        assert result.size == len(b"hello")

    def test_dry_run_existing_file_returns_diff(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "existing.txt"
        target.write_text("old content", encoding="utf-8")
        req = WriteFileRequest(path=str(target), content="new content", dry_run=True)
        result = service.write_file(req)
        assert not result.applied
        assert "old content" in result.diff or "new content" in result.diff

    def test_dry_run_existing_file_unchanged_no_diff(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "same.txt"
        target.write_text("same", encoding="utf-8")
        req = WriteFileRequest(path=str(target), content="same", dry_run=True)
        result = service.write_file(req)
        assert not result.applied
        assert result.diff == ""

    def test_dry_run_permission_error_raises_auth_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """PermissionError when reading existing file for dry-run diff must raise FileAuthorizationError."""
        from pathlib import Path as _Path

        from mcp_servers.file.common import FileAuthorizationError

        target = tmp_path / "locked.txt"
        target.write_text("old", encoding="utf-8")

        original_read = _Path.read_text

        def _fail_read(self: _Path, **kwargs: object) -> str:
            if self.name == "locked.txt":
                raise PermissionError("no access")
            return original_read(self, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(_Path, "read_text", _fail_read)
        req = WriteFileRequest(path=str(target), content="new", dry_run=True)
        with pytest.raises(FileAuthorizationError):
            service.write_file(req)

    def test_dry_run_false_writes_file(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "written.txt"
        req = WriteFileRequest(path=str(target), content="written", dry_run=False)
        result = service.write_file(req)
        assert result.applied is True
        assert target.read_text(encoding="utf-8") == "written"


# ── edit_file dry_run (existing implementation) ───────────────────────────────


class TestEditFileDryRun:
    def test_dry_run_returns_diff_without_writing(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "f.txt"
        target.write_text("foo bar", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="foo", new_text="baz")],
            dry_run=True,
        )
        result = service.edit_file(req)
        assert result.applied is False
        assert target.read_text(encoding="utf-8") == "foo bar"
        assert "foo" in result.diff or "baz" in result.diff


# ── move_file dry_run ─────────────────────────────────────────────────────────


class TestMoveFileDryRun:
    def test_dry_run_existing_source_no_dest(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        src = tmp_path / "src.txt"
        src.write_text("x", encoding="utf-8")
        dest = tmp_path / "dest.txt"
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=True)
        result = service.move_file(req)
        assert result.dry_run_info != ""
        assert "exists" in result.dry_run_info
        assert "free" in result.dry_run_info
        assert src.exists()

    def test_dry_run_missing_source(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        src = tmp_path / "missing.txt"
        dest = tmp_path / "dest.txt"
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=True)
        result = service.move_file(req)
        assert "not found" in result.dry_run_info

    def test_dry_run_dest_conflict(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        src = tmp_path / "src.txt"
        src.write_text("x", encoding="utf-8")
        dest = tmp_path / "dest.txt"
        dest.write_text("y", encoding="utf-8")
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=True)
        result = service.move_file(req)
        assert "conflict" in result.dry_run_info

    def test_dry_run_false_moves_file(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        src = tmp_path / "src.txt"
        src.write_text("move me", encoding="utf-8")
        dest = tmp_path / "dest.txt"
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=False)
        result = service.move_file(req)
        assert result.dry_run_info == ""
        assert not src.exists()
        assert dest.read_text(encoding="utf-8") == "move me"

    def test_dry_run_false_missing_source_raises(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        src = tmp_path / "ghost.txt"
        dest = tmp_path / "dest.txt"
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=False)
        with pytest.raises(FileNotFoundError):
            service.move_file(req)


class TestMoveFilePostcondition:
    """REQ-004: move_file verifies dest exists and source is gone after the move."""

    def test_move_file_missing_destination_raises(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """If shutil.move does not actually relocate the file, the postcondition must fail."""
        import os as _os

        src = tmp_path / "src.txt"
        src.write_text("payload", encoding="utf-8")
        dest = tmp_path / "dest.txt"
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=False)

        def _noop_move(_src: str, _dst: str) -> None:
            # Simulate a move that reports success but leaves files untouched.
            return None

        monkeypatch.setattr(_os, "replace", _noop_move)
        monkeypatch.setattr("shutil.move", _noop_move)
        with pytest.raises(FileValidationError):
            service.move_file(req)


class TestEditFileByteLimit:
    """REQ-005: edit_file rejects content whose UTF-8 length exceeds max_write_bytes."""

    def test_edit_file_over_limit_raises(self, tmp_path: Path) -> None:
        service = WriteFileService(
            allowed_dirs=[tmp_path],
            max_write_bytes=16,
        )
        target = tmp_path / "big.txt"
        target.write_text("short", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="short", new_text="short" + "x" * 32)],
        )
        with pytest.raises(FileValidationError):
            service.edit_file(req)

    def test_edit_file_within_limit_succeeds(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "ok.txt"
        target.write_text("base", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="base", new_text="basemore")],
        )
        result = service.edit_file(req)
        assert result.applied is True
        assert target.read_text(encoding="utf-8") == "basemore"


# ── async fmt_* handlers ──────────────────────────────────────────────────────


# ── create_directory dry_run ──────────────────────────────────────────────────


class TestCreateDirectoryDryRun:
    def test_dry_run_nonexistent_path_returns_would_create(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new_dir"
        req = CreateDirectoryRequest(path=str(target), dry_run=True)
        result = service.create_directory(req)
        assert not target.exists()
        assert "would create" in result.dry_run_info

    def test_dry_run_existing_path_returns_exists(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "existing_dir"
        target.mkdir()
        req = CreateDirectoryRequest(path=str(target), dry_run=True)
        result = service.create_directory(req)
        assert target.exists()
        assert "exists" in result.dry_run_info

    def test_dry_run_created_flag_is_false(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new_dir"
        req = CreateDirectoryRequest(path=str(target), dry_run=True)
        result = service.create_directory(req)
        assert result.created is False

    def test_dry_run_false_creates_directory(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new_dir"
        req = CreateDirectoryRequest(path=str(target), dry_run=False)
        result = service.create_directory(req)
        assert target.exists()
        assert result.created is True
        assert result.dry_run_info == ""


class TestFmtHandlersDryRun:
    @pytest.mark.asyncio
    async def test_fmt_write_file_dry_run_new_file(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new.txt"
        result, outcome = cast(
            "tuple[str, str]",
            await service.fmt_write_file(
                {"path": str(target), "content": "hi", "dry_run": True}
            ),
        )
        assert "Dry-run" in result
        assert "[new file]" in result
        # A dry-run writes nothing, so no outcome is classified.
        assert outcome == ""

    @pytest.mark.asyncio
    async def test_fmt_write_file_dry_run_existing_file(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "existing.txt"
        target.write_text("old", encoding="utf-8")
        result, outcome = cast(
            "tuple[str, str]",
            await service.fmt_write_file(
                {"path": str(target), "content": "new", "dry_run": True}
            ),
        )
        assert "Dry-run" in result
        assert "[new file]" not in result
        assert outcome == ""

    @pytest.mark.asyncio
    async def test_fmt_move_file_dry_run(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        src = tmp_path / "s.txt"
        src.write_text("x", encoding="utf-8")
        dest = tmp_path / "d.txt"
        result, outcome = cast(
            "tuple[str, str]",
            await service.fmt_move_file(
                {"source": str(src), "destination": str(dest), "dry_run": True}
            ),
        )
        assert "Dry-run" in result
        assert outcome == ""

    @pytest.mark.asyncio
    async def test_fmt_create_directory_dry_run_nonexistent(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new_dir"
        result, outcome = cast(
            "tuple[str, str]",
            await service.fmt_create_directory({"path": str(target), "dry_run": True}),
        )
        assert "Dry-run" in result
        assert "would create" in result
        assert outcome == ""

    @pytest.mark.asyncio
    async def test_fmt_create_directory_dry_run_existing(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "existing_dir"
        target.mkdir()
        result, outcome = cast(
            "tuple[str, str]",
            await service.fmt_create_directory({"path": str(target), "dry_run": True}),
        )
        assert "Dry-run" in result
        assert "exists" in result
        assert outcome == ""

    @pytest.mark.asyncio
    async def test_fmt_create_directory_no_dry_run(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "new_dir"
        result, outcome = cast(
            "tuple[str, str]", await service.fmt_create_directory({"path": str(target)})
        )
        assert "created" in result
        assert "Dry-run" not in result
        assert outcome == ""


# ── path allowlist security ───────────────────────────────────────────────────


class TestPathAllowlist:
    def test_write_outside_allowed_dir_raises_403(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        req = WriteFileRequest(path="/etc/passwd", content="x", dry_run=True)
        with pytest.raises(FileAuthorizationError):
            service.write_file(req)

    def test_write_inside_allowed_dir_succeeds(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "safe.txt"
        req = WriteFileRequest(path=str(target), content="ok", dry_run=True)
        result = service.write_file(req)
        assert result.applied is False
        assert result.path == str(target)
        assert not target.exists()


class TestWriteServiceErrorPaths:
    def test_content_exceeds_limit_raises_validation_error(
        self, tmp_path: Path
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        svc = WriteFileService(allowed_dirs=[tmp_path], max_write_bytes=10)
        req = WriteFileRequest(path=str(tmp_path / "out.txt"), content="x" * 100)
        with pytest.raises(FileValidationError, match="write limit"):
            svc.write_file(req)

    def test_dry_run_non_utf8_existing_file_raises_validation_error(
        self, tmp_path: Path
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        svc = WriteFileService(allowed_dirs=[tmp_path], max_write_bytes=1024 * 1024)
        target = tmp_path / "binary.bin"
        target.write_bytes(b"\xff\xfe bad bytes that cannot be decoded as utf-8")
        req = WriteFileRequest(path=str(target), content="new content", dry_run=True)
        with pytest.raises(FileValidationError, match="UTF-8"):
            svc.write_file(req)

    def test_write_file_atomic_creates_correct_content(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "atomic.txt"
        req = WriteFileRequest(path=str(target), content="atomic content")
        result = service.write_file(req)
        assert result.applied is True
        assert target.read_text(encoding="utf-8") == "atomic content"
        tmp = target.parent / f".tmp_{target.name}"
        assert not tmp.exists()

    def test_write_file_permission_error_raises_auth_error_and_cleans_tmp(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """PermissionError during os.replace must raise FileAuthorizationError and remove the tmp file."""
        import os as _os

        target = tmp_path / "perm.txt"
        req = WriteFileRequest(path=str(target), content="x")

        def _fail_replace(_src: str, _dst: str) -> None:
            raise PermissionError("no access")

        monkeypatch.setattr(_os, "replace", _fail_replace)
        with pytest.raises(FileAuthorizationError):
            service.write_file(req)
        tmp = target.parent / f".tmp_{target.name}"
        assert not tmp.exists()
        assert not target.exists()

    def test_write_file_os_error_raises_validation_error_and_cleans_tmp(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A generic OSError during os.replace must raise FileValidationError and remove the tmp file."""
        import os as _os

        from mcp_servers.file.common import FileValidationError

        target = tmp_path / "oserr.txt"
        req = WriteFileRequest(path=str(target), content="x")

        def _fail_replace(_src: str, _dst: str) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(_os, "replace", _fail_replace)
        with pytest.raises(FileValidationError, match="disk full"):
            service.write_file(req)
        tmp = target.parent / f".tmp_{target.name}"
        assert not tmp.exists()


class TestEditFileErrorPaths:
    def test_edit_replacement_not_found_raises_validation_error(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        target = tmp_path / "f.txt"
        target.write_text("foo bar", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="missing", new_text="x")],
        )
        with pytest.raises(FileValidationError, match="replacement target not found"):
            service.edit_file(req)

    def test_edit_non_utf8_file_raises_validation_error(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        target = tmp_path / "binary.bin"
        target.write_bytes(b"\xff\xfe bad bytes")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="a", new_text="b")],
        )
        with pytest.raises(FileValidationError, match="cannot be decoded as UTF-8"):
            service.edit_file(req)

    def test_edit_permission_error_on_read_raises_auth_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from pathlib import Path as _Path

        target = tmp_path / "locked.txt"
        target.write_text("old", encoding="utf-8")
        original_read = _Path.read_text

        def _fail_read(self: _Path, **kwargs: object) -> str:
            if self.name == "locked.txt":
                raise PermissionError("no access")
            return original_read(self, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(_Path, "read_text", _fail_read)
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="old", new_text="new")],
        )
        with pytest.raises(FileAuthorizationError):
            service.edit_file(req)

    def test_edit_dry_run_false_writes_file_to_disk(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        """Non-dry-run edit_file must apply the change and report applied=True."""
        target = tmp_path / "apply.txt"
        target.write_text("foo bar", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="foo", new_text="baz")],
            dry_run=False,
        )
        result = service.edit_file(req)
        assert result.applied is True
        assert target.read_text(encoding="utf-8") == "baz bar"

    def test_edit_write_permission_error_raises_auth_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import os as _os

        target = tmp_path / "readonly.txt"
        target.write_text("foo", encoding="utf-8")
        original_replace = _os.replace

        def _fail_replace(_src: str, _dst: str) -> None:
            if _dst.endswith("readonly.txt"):
                raise PermissionError("read-only filesystem")
            return original_replace(_src, _dst)

        monkeypatch.setattr(_os, "replace", _fail_replace)
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="foo", new_text="bar")],
            dry_run=False,
        )
        with pytest.raises(FileAuthorizationError):
            service.edit_file(req)


class TestCreateDirectoryErrorPaths:
    def test_permission_error_raises_auth_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from pathlib import Path as _Path

        from mcp_servers.file.write_models import CreateDirectoryRequest

        target = tmp_path / "new_dir"

        def _fail_mkdir(self: _Path, **_kwargs: object) -> None:
            raise PermissionError("no access")

        monkeypatch.setattr(_Path, "mkdir", _fail_mkdir)
        req = CreateDirectoryRequest(path=str(target), dry_run=False)
        with pytest.raises(FileAuthorizationError):
            service.create_directory(req)

    def test_os_error_raises_validation_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from pathlib import Path as _Path

        from mcp_servers.file.common import FileValidationError
        from mcp_servers.file.write_models import CreateDirectoryRequest

        target = tmp_path / "new_dir"

        def _fail_mkdir(self: _Path, **_kwargs: object) -> None:
            raise OSError("disk full")

        monkeypatch.setattr(_Path, "mkdir", _fail_mkdir)
        req = CreateDirectoryRequest(path=str(target), dry_run=False)
        with pytest.raises(FileValidationError, match="disk full"):
            service.create_directory(req)


class TestMoveFileErrorPaths:
    def test_permission_error_raises_auth_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import shutil as _shutil

        src = tmp_path / "src.txt"
        src.write_text("x", encoding="utf-8")
        dest = tmp_path / "dest.txt"

        def _fail_move(_src: str, _dst: str) -> None:
            raise PermissionError("no access")

        monkeypatch.setattr(_shutil, "move", _fail_move)
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=False)
        with pytest.raises(FileAuthorizationError):
            service.move_file(req)

    def test_os_error_raises_validation_error(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import shutil as _shutil

        from mcp_servers.file.common import FileValidationError

        src = tmp_path / "src.txt"
        src.write_text("x", encoding="utf-8")
        dest = tmp_path / "dest.txt"

        def _fail_move(_src: str, _dst: str) -> None:
            raise OSError("cross-device link")

        monkeypatch.setattr(_shutil, "move", _fail_move)
        req = MoveFileRequest(source=str(src), destination=str(dest), dry_run=False)
        with pytest.raises(FileValidationError, match="cross-device link"):
            service.move_file(req)


class TestCleanupTmp:
    def test_cleanup_tmp_swallows_oserror(self, tmp_path: Path) -> None:
        """_cleanup_tmp must not propagate OSError raised by unlink (e.g. tmp is a directory)."""
        tmp_dir = tmp_path / "tmp_as_dir"
        tmp_dir.mkdir()
        WriteFileService._cleanup_tmp(tmp_dir)  # IsADirectoryError is swallowed
        assert tmp_dir.exists()

    def test_cleanup_tmp_missing_file_is_noop(self, tmp_path: Path) -> None:
        WriteFileService._cleanup_tmp(tmp_path / "does_not_exist.tmp")


class TestFmtEditFileHandler:
    @pytest.mark.asyncio
    async def test_fmt_edit_file_applies_and_formats(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "f.txt"
        target.write_text("foo bar", encoding="utf-8")
        result, outcome = cast(
            "tuple[str, str]",
            await service.fmt_edit_file(
                {
                    "path": str(target),
                    "edits": [{"old_text": "foo", "new_text": "baz"}],
                    "dry_run": False,
                }
            ),
        )
        assert target.read_text(encoding="utf-8") == "baz bar"
        assert isinstance(result, str)
        assert outcome == ""


class TestBuildService:
    def test_build_service_warns_when_allowed_dirs_empty(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        from mcp_servers.file.write_models import FileWriteConfig
        from mcp_servers.file.write_service import build_service

        cfg = FileWriteConfig(max_write_bytes=1024, allowed_dirs=[])
        with caplog.at_level("WARNING"):
            svc = build_service(cfg)
        assert svc._allowed_dirs == []
        assert any("ALLOWED_DIRS is empty" in r.message for r in caplog.records)


# ── empty-edit rejection at the model boundary (REQ-007) ──────────────────────


class TestEmptyEditRejection:
    """Empty edit lists and empty old_text are rejected at the model boundary."""

    def test_empty_edit_list_rejected(self) -> None:
        with pytest.raises(ValueError, match="edits must not be empty"):
            EditFileRequest(path="/tmp/f.txt", edits=[])

    def test_empty_old_text_rejected(self) -> None:
        with pytest.raises(ValueError, match="old_text must not be empty"):
            EditOperation(old_text="", new_text="x")


# ── edit_file byte limit and atomic path (REQ-005) ────────────────────────────


class TestEditFileByteLimitAndAtomicPath:
    def test_edit_over_byte_limit_rejected_and_file_unchanged(
        self, tmp_path: Path
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        svc = WriteFileService(allowed_dirs=[tmp_path], max_write_bytes=8)
        target = tmp_path / "limited.txt"
        target.write_text("abc", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="abc", new_text="x" * 20)],
            dry_run=False,
        )

        with pytest.raises(FileValidationError, match="write limit"):
            svc.edit_file(req)
        assert target.read_text(encoding="utf-8") == "abc"

    def test_edit_routes_through_atomic_write_and_leaves_no_tmp_file(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """edit_file must use the same atomic path as write_file (REQ-005)."""
        real = WriteFileService._atomic_write
        calls: list[tuple[Path, str]] = []

        def _recording_write(target: Path, content: str) -> int:
            calls.append((target, content))
            return real(target, content)

        monkeypatch.setattr(
            WriteFileService, "_atomic_write", staticmethod(_recording_write)
        )
        target = tmp_path / "atomic_edit.txt"
        target.write_text("before", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="before", new_text="after")],
            dry_run=False,
        )

        result = service.edit_file(req)
        assert result.applied is True
        assert len(calls) == 1
        assert target.read_text(encoding="utf-8") == "after"
        leftovers = [p for p in tmp_path.iterdir() if p.name.startswith(".tmp_")]
        assert leftovers == []


# ── post-write verification (REQ-004) ─────────────────────────────────────────


def _short_write(target: Path, content: str) -> int:
    """Stand in for a write that silently produces one byte less than requested."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content[:-1], encoding="utf-8")
    return len(content) - 1


class TestPostWriteVerification:
    def test_write_file_short_write_rejected(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        monkeypatch.setattr(
            WriteFileService, "_atomic_write", staticmethod(_short_write)
        )
        target = tmp_path / "short_write.txt"
        req = WriteFileRequest(path=str(target), content="0123456789")

        with pytest.raises(FileValidationError, match="post-write verification failed"):
            service.write_file(req)
        assert target.read_text(encoding="utf-8") == "012345678"

    def test_edit_file_short_write_rejected(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file.common import FileValidationError

        monkeypatch.setattr(
            WriteFileService, "_atomic_write", staticmethod(_short_write)
        )
        target = tmp_path / "short_edit.txt"
        target.write_text("abc", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="abc", new_text="abcdef")],
            dry_run=False,
        )

        with pytest.raises(FileValidationError, match="post-write verification failed"):
            service.edit_file(req)
        assert target.read_text(encoding="utf-8") == "abcde"


# ── post-move verification (REQ-004) ──────────────────────────────────────────


class TestPostMoveVerification:
    def test_move_noop_rejected_by_missing_destination(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file import write_service
        from mcp_servers.file.common import FileValidationError

        src = tmp_path / "move_src.txt"
        src.write_text("payload", encoding="utf-8")
        dest = tmp_path / "moved" / "move_dest.txt"
        monkeypatch.setattr(write_service.shutil, "move", lambda *args: None)

        with pytest.raises(FileValidationError, match="post-move verification failed"):
            service.move_file(MoveFileRequest(source=str(src), destination=str(dest)))
        assert src.exists()
        assert not dest.exists()

    def test_move_that_copies_instead_of_moving_rejected_by_surviving_source(
        self, service: WriteFileService, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        import shutil

        from mcp_servers.file import write_service
        from mcp_servers.file.common import FileValidationError

        src = tmp_path / "copy_src.txt"
        src.write_text("payload", encoding="utf-8")
        dest = tmp_path / "copied" / "copy_dest.txt"
        monkeypatch.setattr(write_service.shutil, "move", shutil.copy2)

        with pytest.raises(FileValidationError, match="post-move verification failed"):
            service.move_file(MoveFileRequest(source=str(src), destination=str(dest)))
        assert src.exists()
        assert dest.exists()


# ── audit log (REQ-004: before/after target state + approval correlation) ─────


class TestWriteFileAuditLog:
    """A successful mutating write emits a dedicated audit record carrying the
    before/after target state and an approval-correlation user field. The record
    carries path+existence+size only — never file contents."""

    def _svc(self, tmp_path: Path) -> WriteFileService:
        return WriteFileService(
            allowed_dirs=[tmp_path],
            max_write_bytes=1024 * 1024,
        )

    def test_successful_write_emits_audit_record_with_before_after_and_user(
        self, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        svc = self._svc(tmp_path)
        target = tmp_path / "audited.txt"
        req = WriteFileRequest(path=str(target), content="hello", dry_run=False)
        result = svc.write_file(req)
        assert result.applied is True
        record = records(audit)[0]
        assert record["tool_name"] == "write_file"
        # `before`/`after` are the condition fields; `user` stays a details key.
        assert cast("dict[str, str]", record["details_json"])["user"] == "llm-agent"
        # New file: before-state absent, after-state exists with the byte size.
        assert cast("dict[str, str]", record["details_json"])["pre_condition"].endswith(
            "absent"
        )
        assert cast("dict[str, str]", record["details_json"])[
            "post_condition"
        ].endswith("exists,size=5")

    def test_edit_emits_audit_record(
        self, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        svc = self._svc(tmp_path)
        target = tmp_path / "edited.txt"
        target.write_text("foo bar", encoding="utf-8")
        req = EditFileRequest(
            path=str(target),
            edits=[EditOperation(old_text="foo", new_text="baz")],
        )
        result = svc.edit_file(req)
        assert result.applied is True
        record = records(audit)[0]
        assert record["tool_name"] == "edit_file"
        assert cast("dict[str, str]", record["details_json"])["user"] == "llm-agent"
        assert cast("dict[str, str]", record["details_json"])["pre_condition"] != ""
        assert cast("dict[str, str]", record["details_json"])["post_condition"] != ""

    def test_refused_append_is_reported_and_the_write_stays_applied(
        self,
        tmp_path: Path,
        caplog: pytest.LogCaptureFixture,
        audit: AuditClientFixture,
    ) -> None:
        """Approved best-effort policy (REQ-005, REQ-011): a refused append is counted and reported,
        never propagated, so an applied write stays applied and never becomes a retryable failure.
        The write path itself stays functional, and a refused append writes no record."""
        from mcp_servers import audit as audit_module

        svc = self._svc(tmp_path)
        target = tmp_path / "written.txt"
        req = WriteFileRequest(path=str(target), content="hello", dry_run=False)
        before = audit_module.audit_failure_count()
        audit.writer.set_append_error(AuditUnavailableError("writer unavailable"))
        result = svc.write_file(req)
        assert result.applied is True
        assert target.read_text(encoding="utf-8") == "hello"
        assert not records(audit)
        # The classified outcome is carried on the DTO, not only on the display text.
        assert result.write_outcome == APPLIED_AUDIT_FAILED
        assert audit_module.audit_failure_count() == before + 1
        assert "audit failure counted" in caplog.text


class TestRejectedWriteNoSuccessAudit:
    """A write rejected by the path allowlist must raise the expected error and
    must not emit a success audit record (the guard fires before auditing)."""

    def test_write_outside_allowed_dir_rejected_without_audit(
        self, tmp_path: Path, audit: AuditClientFixture
    ) -> None:
        svc = WriteFileService(
            allowed_dirs=[tmp_path],
            max_write_bytes=1024 * 1024,
        )
        req = WriteFileRequest(path="/etc/passwd", content="x", dry_run=False)
        with pytest.raises(FileAuthorizationError):
            svc.write_file(req)
        assert not records(audit)


# ── atomic write temp file ────────────────────────────────────────────────────


class TestAtomicWriteTempFile:
    def test_planted_tmp_symlink_is_not_followed(
        self, service: WriteFileService, tmp_path: Path, tmp_path_factory
    ) -> None:
        outside = tmp_path_factory.mktemp("outside") / "secret.txt"
        outside.write_text("untouched")
        (tmp_path / ".tmp_a.txt").symlink_to(outside)
        target = tmp_path / "a.txt"

        service.write_file(WriteFileRequest(path=str(target), content="new"))

        assert outside.read_text() == "untouched"
        assert not target.is_symlink()
        assert target.read_text() == "new"

    def test_new_file_mode_follows_the_umask(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        plain = tmp_path / "plain.txt"
        plain.write_text("x")
        target = tmp_path / "a.txt"

        service.write_file(WriteFileRequest(path=str(target), content="new"))

        assert target.stat().st_mode == plain.stat().st_mode

    def test_failed_replace_leaves_no_temp_file(
        self, service: WriteFileService, tmp_path: Path
    ) -> None:
        target = tmp_path / "a_directory"
        target.mkdir()

        with pytest.raises(FileValidationError):
            service.write_file(WriteFileRequest(path=str(target), content="new"))

        assert [p.name for p in tmp_path.iterdir()] == ["a_directory"]
