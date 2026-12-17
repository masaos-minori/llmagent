"""tests/test_file_common.py
Unit tests for mcp_servers.file.common — shared security helpers for file-read/write/delete MCP servers.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from mcp_servers.file.common import (
    FileAuthorizationError,
    FileValidationError,
    _build_health_deps,
    _health,
    _on_auth_error,
    _on_not_found,
    _on_validation_error,
    availability_flags,
    check_size_limit,
    format_permissions,
    require_dir,
    require_file,
    resolve_safe,
    setup_exception_handlers,
)

_DUMMY_REQUEST = Request({"type": "http", "method": "GET", "path": "/", "headers": []})


class TestResolveSafe:
    def test_resolves_path_inside_allowed_dir(self, tmp_path: Path) -> None:
        sub = tmp_path / "sub"
        sub.mkdir()
        target = sub / "file.txt"
        target.write_text("x", encoding="utf-8")
        result = resolve_safe(str(target), [tmp_path])
        assert result == target

    def test_resolves_symlink_inside_allowed_dir(self, tmp_path: Path) -> None:
        real = tmp_path / "real"
        real.write_text("x", encoding="utf-8")
        link = tmp_path / "link"
        link.symlink_to(real)
        result = resolve_safe(str(link), [tmp_path])
        assert result == real

    def test_outside_allowed_dir_raises_403(self, tmp_path: Path) -> None:
        other = Path("/tmp/other_dir_xyz")
        with pytest.raises(FileAuthorizationError):
            resolve_safe(str(other), [tmp_path])

    def test_parent_of_allowed_dir_raises_403(self, tmp_path: Path) -> None:
        parent = tmp_path.parent
        with pytest.raises(FileAuthorizationError):
            resolve_safe(str(parent), [tmp_path])

    def test_symlink_escaping_allowed_dir_raises_403(self, tmp_path: Path) -> None:
        outside = tmp_path / "outside"
        outside.mkdir()
        secret = outside / "secret.txt"
        secret.write_text("secret", encoding="utf-8")
        workspace = tmp_path / "workspace"
        workspace.mkdir()
        link = workspace / "escape_link"
        link.symlink_to(outside)
        with pytest.raises(FileAuthorizationError):
            resolve_safe(str(link / "secret.txt"), [workspace])

    def test_multiple_allowed_dirs_first_match(self, tmp_path: Path) -> None:
        a = tmp_path / "a"
        b = tmp_path / "b"
        a.mkdir()
        b.mkdir()
        target = a / "file.txt"
        target.write_text("x", encoding="utf-8")
        result = resolve_safe(str(target), [b, a])
        assert result == target

    def test_multiple_allowed_dirs_second_match(self, tmp_path: Path) -> None:
        a = tmp_path / "a"
        b = tmp_path / "b"
        a.mkdir()
        b.mkdir()
        target = b / "file.txt"
        target.write_text("x", encoding="utf-8")
        result = resolve_safe(str(target), [a, b])
        assert result == target

    def test_empty_allowed_dirs_raises_403(self, tmp_path: Path) -> None:
        with pytest.raises(FileAuthorizationError):
            resolve_safe(str(tmp_path / "x"), [])

    def test_resolve_oserror_raises_validation_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def raise_oserror(self: Path) -> Path:
            raise OSError("simulated resolve failure")

        monkeypatch.setattr(Path, "resolve", raise_oserror)
        with pytest.raises(FileValidationError):
            resolve_safe(str(tmp_path / "x"), [tmp_path])


class TestRequireFile:
    def test_existing_file_passes(self, tmp_path: Path) -> None:
        target = tmp_path / "f.txt"
        target.write_text("x", encoding="utf-8")
        require_file(target, str(target))

    def test_nonexistent_file_raises_404(self, tmp_path: Path) -> None:
        target = tmp_path / "missing.txt"
        with pytest.raises(FileNotFoundError):
            require_file(target, str(target))

    def test_directory_raises_400(self, tmp_path: Path) -> None:
        sub = tmp_path / "subdir"
        sub.mkdir()
        with pytest.raises(FileValidationError):
            require_file(sub, str(sub))


class TestRequireDir:
    def test_existing_directory_passes(self, tmp_path: Path) -> None:
        sub = tmp_path / "subdir"
        sub.mkdir()
        require_dir(sub, str(sub))

    def test_nonexistent_directory_raises_404(self, tmp_path: Path) -> None:
        target = tmp_path / "missing_dir"
        with pytest.raises(FileNotFoundError):
            require_dir(target, str(target))

    def test_file_raises_400(self, tmp_path: Path) -> None:
        target = tmp_path / "file.txt"
        target.write_text("x", encoding="utf-8")
        with pytest.raises(FileValidationError):
            require_dir(target, str(target))


class TestCheckSizeLimit:
    def test_under_limit_returns_size(self, tmp_path: Path) -> None:
        target = tmp_path / "small.txt"
        target.write_text("hello", encoding="utf-8")
        result = check_size_limit(target, 1024)
        assert result == 5

    def test_exact_limit_returns_size(self, tmp_path: Path) -> None:
        target = tmp_path / "exact.txt"
        target.write_text("hello", encoding="utf-8")
        result = check_size_limit(target, 5)
        assert result == 5

    def test_over_limit_raises_file_validation_error(self, tmp_path: Path) -> None:
        target = tmp_path / "big.txt"
        target.write_text("hello world", encoding="utf-8")
        with pytest.raises(FileValidationError):
            check_size_limit(target, 5)

    def test_error_message_contains_sizes(self, tmp_path: Path) -> None:
        target = tmp_path / "big.txt"
        target.write_text("hello world", encoding="utf-8")
        with pytest.raises(FileValidationError) as exc_info:
            check_size_limit(target, 5)
        assert "11" in str(exc_info.value)

    def test_stat_oserror_raises_validation_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def raise_oserror(self: Path) -> object:
            raise OSError("simulated stat failure")

        monkeypatch.setattr(Path, "stat", raise_oserror)
        with pytest.raises(FileValidationError):
            check_size_limit(tmp_path / "missing.txt", 1024)


class TestBuildHealthDeps:
    def test_configured_dir_exists_returns_empty(self, tmp_path: Path) -> None:
        assert _build_health_deps([str(tmp_path)]) == {}

    def test_configured_dir_missing_reports_filesystem_dep(
        self, tmp_path: Path
    ) -> None:
        missing = tmp_path / "does_not_exist"
        deps = _build_health_deps([str(missing)])
        assert "filesystem" in deps

    def test_configured_dir_is_a_file_reports_filesystem_dep(
        self, tmp_path: Path
    ) -> None:
        target = tmp_path / "not_a_dir.txt"
        target.write_text("x", encoding="utf-8")
        deps = _build_health_deps([str(target)])
        assert "filesystem" in deps

    def test_empty_allowed_dirs_returns_empty(self) -> None:
        assert _build_health_deps([]) == {}


class TestFormatPermissions:
    def test_regular_file_returns_9_char_string(self) -> None:
        result = format_permissions(0o100644)
        assert len(result) == 9
        assert result == "rw-r--r--"

    def test_directory_returns_9_char_string(self) -> None:
        result = format_permissions(0o040755)
        assert len(result) == 9
        assert result == "rwxr-xr-x"

    def test_executable_returns_correct_mode(self) -> None:
        result = format_permissions(0o100755)
        assert result == "rwxr-xr-x"

    def test_setuid_file(self) -> None:
        result = format_permissions(0o406755)
        assert len(result) == 9
        assert "s" in result.lower()

    def test_all_bits_set(self) -> None:
        result = format_permissions(0o100777)
        assert result == "rwxrwxrwx"

    def test_no_permissions(self) -> None:
        result = format_permissions(0o100000)
        assert result == "---------"


class TestAvailabilityFlags:
    def test_nonempty_allowed_dirs_returns_enabled(self) -> None:
        enabled, reason = availability_flags(["/some/dir"])
        assert enabled is True
        assert reason == ""

    def test_empty_allowed_dirs_returns_disabled(self) -> None:
        enabled, reason = availability_flags([])
        assert enabled is False
        assert reason == "allowed_dirs is empty"


class TestExceptionHandlers:
    @pytest.mark.asyncio
    async def test_on_auth_error_returns_403(self) -> None:
        response = await _on_auth_error(
            _DUMMY_REQUEST, FileAuthorizationError("denied")
        )
        assert response.status_code == 403
        assert b"denied" in response.body

    @pytest.mark.asyncio
    async def test_on_not_found_returns_404(self) -> None:
        response = await _on_not_found(_DUMMY_REQUEST, FileNotFoundError("missing"))
        assert response.status_code == 404
        assert b"missing" in response.body

    @pytest.mark.asyncio
    async def test_on_validation_error_returns_422(self) -> None:
        response = await _on_validation_error(
            _DUMMY_REQUEST, FileValidationError("bad input")
        )
        assert response.status_code == 422
        assert b"bad input" in response.body


class TestSetupExceptionHandlers:
    def test_auth_error_maps_to_403(self) -> None:
        app = FastAPI()
        setup_exception_handlers(app)

        @app.get("/auth-error")
        async def _raise_auth_error() -> None:
            raise FileAuthorizationError("denied")

        response = TestClient(app, raise_server_exceptions=False).get("/auth-error")
        assert response.status_code == 403
        assert b"denied" in response.content

    def test_not_found_maps_to_404(self) -> None:
        app = FastAPI()
        setup_exception_handlers(app)

        @app.get("/not-found")
        async def _raise_not_found() -> None:
            raise FileNotFoundError("missing")

        response = TestClient(app, raise_server_exceptions=False).get("/not-found")
        assert response.status_code == 404
        assert b"missing" in response.content

    def test_validation_error_maps_to_422(self) -> None:
        app = FastAPI()
        setup_exception_handlers(app)

        @app.get("/validation-error")
        async def _raise_validation_error() -> None:
            raise FileValidationError("bad input")

        response = TestClient(app, raise_server_exceptions=False).get(
            "/validation-error"
        )
        assert response.status_code == 422
        assert b"bad input" in response.content


class TestHealth:
    @pytest.mark.asyncio
    async def test_all_dirs_present_returns_200(self, tmp_path: Path) -> None:
        response = await _health([str(tmp_path)])
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_missing_dir_returns_503(self, tmp_path: Path) -> None:
        missing = tmp_path / "does_not_exist"
        response = await _health([str(missing)])
        assert response.status_code == 503

    @pytest.mark.asyncio
    async def test_empty_allowed_dirs_returns_200(self) -> None:
        response = await _health([])
        assert response.status_code == 200
