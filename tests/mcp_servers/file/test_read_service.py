#!/usr/bin/env python3
"""Unit tests for mcp_servers.file.read_service.ReadFileService."""

import base64
import os
import sys
from pathlib import Path

import pytest
from mcp_servers.file.common import FileAuthorizationError, FileValidationError
from mcp_servers.file.read_models import FileEntry, TreeNode
from mcp_servers.file.read_service import ReadFileService
from mcp_servers.file.read_static_helpers import (
    build_tree,
    count_tree_nodes,
    fmt_dir_entries,
    fmt_tree_node,
    has_depth_limit,
    slice_lines,
)


@pytest.fixture()
def service(tmp_path: Path):
    root = tmp_path / "workspace"
    root.mkdir()
    (root / "subdir").mkdir()
    (root / "subdir" / "nested.txt").write_text("nested content", encoding="utf-8")
    (root / "file_a.py").write_text("# Python file\nprint('hello')\n", encoding="utf-8")
    (root / "file_b.log").write_text(
        "INFO line 1\nWARN line 2\nERROR line 3\n", encoding="utf-8"
    )
    (root / "binary.bin").write_bytes(b"\x89PNG\r\n\x1a\n")
    (root / "large.txt").write_text("x" * 2048, encoding="utf-8")

    return ReadFileService(
        allowed_dirs=[root],
        max_read_bytes=1024,
        max_tree_depth=3,
        max_search_results=50,
    ), root


# -- Security wrapper tests --------------------------------------------------


class TestSecurityWrappers:
    def test_resolve_safe_allows_in_allowed_dir(self, service):
        svc, tmp_workspace = service
        result = svc._resolve_safe(str(tmp_workspace / "file_a.py"))
        assert result == tmp_workspace / "file_a.py"

    def test_resolve_safe_rejects_outside_allowed_dirs(self, service):
        svc, _ = service
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe("/etc/passwd")

    def test_resolve_safe_rejects_proc_self_environ(self, service):
        svc, _ = service
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe("/proc/self/environ")

    def test_resolve_safe_rejects_traversal_etc_shadow(self, service):
        svc, tmp_workspace = service
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe(str(tmp_workspace / "../../etc/shadow"))

    def test_resolve_safe_rejects_symlink_outside_allowed(self, tmp_path: Path):
        root = tmp_path / "workspace"
        root.mkdir()
        target = tmp_path / "outside" / "secret.txt"
        target.parent.mkdir()
        target.write_text("secret", encoding="utf-8")
        link = root / "link_to_secret"
        link.symlink_to(target)

        svc = ReadFileService(
            allowed_dirs=[root],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=50,
        )
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe(str(link))

    def test_resolve_safe_allows_symlink_inside_allowed(self, tmp_path: Path):
        root = tmp_path / "workspace"
        root.mkdir()
        inside = root / "inside_link"
        inside.write_text("inside", encoding="utf-8")

        svc = ReadFileService(
            allowed_dirs=[root],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=50,
        )
        result = svc._resolve_safe(str(inside))
        assert result == inside.resolve()

    def test_resolve_safe_rejects_chained_symlink_to_outside(self, tmp_path: Path):
        root = tmp_path / "workspace"
        root.mkdir()
        outside = tmp_path / "secret.txt"
        outside.write_text("secret", encoding="utf-8")

        link_b = root / "link_b"
        link_b.symlink_to(outside)

        link_a = root / "link_a"
        link_a.symlink_to(link_b)

        svc = ReadFileService(
            allowed_dirs=[root],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=50,
        )
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe(str(link_a))

    def test_resolve_safe_rejects_symlink_dir_pointing_outside(self, tmp_path: Path):
        root = tmp_path / "workspace"
        root.mkdir()
        outside_dir = tmp_path / "outside_dir"
        outside_dir.mkdir()
        (outside_dir / "secret.txt").write_text("secret", encoding="utf-8")

        link_dir = root / "link_to_outside_dir"
        link_dir.symlink_to(outside_dir)

        svc = ReadFileService(
            allowed_dirs=[root],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=50,
        )
        with pytest.raises(FileAuthorizationError):
            svc._resolve_safe(str(link_dir / "secret.txt"))

    def test_resolve_safe_allows_chained_symlink_inside_allowed(self, tmp_path: Path):
        root = tmp_path / "workspace"
        root.mkdir()
        real_file = root / "real.txt"
        real_file.write_text("data", encoding="utf-8")

        link_b = root / "link_b"
        link_b.symlink_to(real_file)

        link_a = root / "link_a"
        link_a.symlink_to(link_b)

        svc = ReadFileService(
            allowed_dirs=[root],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=50,
        )
        result = svc._resolve_safe(str(link_a))
        assert result == real_file.resolve()

    def test_require_file_raises_for_directory(self, service):
        svc, tmp_workspace = service
        with pytest.raises(FileValidationError):
            svc._require_file(tmp_workspace, "some_path")

    def test_require_dir_raises_for_file(self, service):
        svc, tmp_workspace = service
        with pytest.raises(FileValidationError):
            svc._require_dir(tmp_workspace / "file_a.py", "some_path")

    def test_check_size_limit_passes_under_limit(self, service):
        svc, tmp_workspace = service
        result = svc._check_size_limit(tmp_workspace / "file_a.py")
        assert result == (tmp_workspace / "file_a.py").stat().st_size

    def test_check_size_limit_raises_over_limit(self, service):
        svc, tmp_workspace = service
        with pytest.raises(FileValidationError):
            svc._check_size_limit(tmp_workspace / "large.txt")


# -- Static helper tests -----------------------------------------------------


class TestStaticHelpers:
    def test_slice_lines_no_args_returns_content(self):
        content = "line1\nline2\nline3\n"
        assert slice_lines(content, None, None) == content

    def test_slice_lines_head_only(self):
        content = "line1\nline2\nline3\nline4\nline5\n"
        assert slice_lines(content, 2, None) == "line1\nline2\n"

    def test_slice_lines_tail_only(self):
        content = "line1\nline2\nline3\nline4\nline5\n"
        assert slice_lines(content, None, 2) == "line4\nline5\n"

    def test_slice_lines_head_overrides_tail(self):
        content = "line1\nline2\nline3\n"
        assert slice_lines(content, 1, 10) == "line1\n"

    def test_fmt_tree_node_file(self):
        node = TreeNode(
            name="test.txt", path="/x/test.txt", type="file", size=100, children=[]
        )
        result = fmt_tree_node(node)
        assert "[FILE] test.txt (100 B)" in result

    def test_fmt_tree_node_dir(self):
        node = TreeNode(name="mydir", path="/x/mydir", type="dir", size=0, children=[])
        result = fmt_tree_node(node)
        assert "[DIR] mydir/" in result

    def test_fmt_tree_node_depth_limit_note(self):
        node = TreeNode(
            name="limited",
            path="/x",
            type="dir",
            size=0,
            children=[],
            depth_limited=True,
        )
        result = fmt_tree_node(node)
        assert "(depth limit reached)" in result

    def test_fmt_dir_entries_empty(self):
        result = fmt_dir_entries([])
        assert result == "(empty directory)"

    def test_fmt_dir_entries_with_files(self):
        entries = [
            FileEntry(name="a.py", path="/x/a.py", type="file", size=50),
            FileEntry(name="b_dir", path="/x/b_dir", type="dir", size=0),
        ]
        result = fmt_dir_entries(entries)
        assert "[2 entries]" in result
        assert "[FILE] a.py (50 B)" in result
        assert "[DIR] b_dir" in result

    def test_has_depth_limit_true(self):
        node = TreeNode(
            name="x", path="/x", type="dir", size=0, children=[], depth_limited=True
        )
        assert has_depth_limit(node) is True

    def test_has_depth_limit_false(self):
        node = TreeNode(
            name="x", path="/x", type="dir", size=0, children=[], depth_limited=False
        )
        assert has_depth_limit(node) is False

    def test_build_tree_single_file(self, service):
        svc, tmp_workspace = service
        node = build_tree(tmp_workspace / "file_a.py", 0, 3)
        assert node.name == "file_a.py"
        assert node.type == "file"
        assert node.children == []

    def test_build_tree_empty_directory(self, service):
        svc, tmp_workspace = service
        empty_dir = tmp_workspace / "empty"
        empty_dir.mkdir()
        node = build_tree(empty_dir, 0, 3)
        assert node.type == "dir"
        assert node.children == []

    def test_build_tree_expands_subdirs_within_depth(self, service):
        svc, tmp_workspace = service
        node = build_tree(tmp_workspace / "subdir", 0, 3)
        assert node.type == "dir"
        names = [c.name for c in node.children]
        assert "nested.txt" in names

    def test_build_tree_respects_max_depth(self, service):
        svc, tmp_workspace = service
        deep = tmp_workspace / "a" / "b" / "c" / "d"
        deep.mkdir(parents=True)
        (deep / "deep_file.txt").write_text("deep", encoding="utf-8")
        node = build_tree(tmp_workspace, 0, 2)

        def _find_depth_limited(n):
            if n.depth_limited:
                return True
            return any(_find_depth_limited(c) for c in n.children)

        assert _find_depth_limited(node) is True

    def test_count_tree_nodes(self, service):
        svc, tmp_workspace = service
        node = build_tree(tmp_workspace, 0, 3)
        count = count_tree_nodes(node)
        assert count >= 4

    def test_build_tree_permission_error_while_expanding_leaves_no_children(
        self, service
    ):
        import os

        svc, tmp_workspace = service
        if os.getuid() == 0:
            pytest.skip("root can list directories regardless of permissions")

        blocked = tmp_workspace / "blocked"
        blocked.mkdir()
        (blocked / "hidden.txt").write_text("secret", encoding="utf-8")
        blocked.chmod(0o000)
        try:
            node = build_tree(blocked, 0, 3)
        finally:
            blocked.chmod(0o755)

        assert node.type == "dir"
        assert node.children == []
        assert node.depth_limited is False

    def test_build_tree_permission_error_at_depth_limit_defaults_false(self, service):
        import os

        svc, tmp_workspace = service
        if os.getuid() == 0:
            pytest.skip("root can list directories regardless of permissions")

        blocked = tmp_workspace / "blocked_at_limit"
        blocked.mkdir()
        (blocked / "hidden.txt").write_text("secret", encoding="utf-8")
        blocked.chmod(0o000)
        try:
            node = build_tree(blocked, 3, 3)
        finally:
            blocked.chmod(0o755)

        assert node.type == "dir"
        assert node.depth_limited is False


# -- list_dir_entries tests --------------------------------------------------


class TestListDirEntries:
    def test_list_dir_returns_entries(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        result = svc.list_dir_entries(
            ListDirectoryRequest(path=str(tmp_workspace)),
            include_dir_sizes=False,
        )
        names = {e.name for e in result.entries}
        assert "file_a.py" in names
        assert "subdir" in names

    def test_list_dir_excludes_dir_sizes(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        result = svc.list_dir_entries(
            ListDirectoryRequest(path=str(tmp_workspace)),
            include_dir_sizes=False,
        )
        dir_entry = next(e for e in result.entries if e.type == "dir")
        assert dir_entry.size == 0

    def test_list_dir_with_sizes_includes_dir_st_size(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        result = svc.list_dir_entries(
            ListDirectoryRequest(path=str(tmp_workspace)),
            include_dir_sizes=True,
        )
        dir_entry = next(e for e in result.entries if e.type == "dir")
        assert dir_entry.size >= 0

    def test_list_dir_path_not_allowed(self, service):
        svc, _ = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        with pytest.raises(FileAuthorizationError):
            svc.list_dir_entries(
                ListDirectoryRequest(path="/etc"),
                include_dir_sizes=False,
            )

    def test_list_dir_path_is_file_raises(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        with pytest.raises(FileValidationError):
            svc.list_dir_entries(
                ListDirectoryRequest(path=str(tmp_workspace / "file_a.py")),
                include_dir_sizes=False,
            )

    def test_list_dir_stat_error_skips_entry(self, service):
        """A child whose stat() raises OSError (e.g. a broken symlink) is
        skipped with a warning log rather than aborting the listing."""
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        broken = tmp_workspace / "broken_link"
        broken.symlink_to(tmp_workspace / "does_not_exist")

        result = svc.list_dir_entries(
            ListDirectoryRequest(path=str(tmp_workspace)),
            include_dir_sizes=True,
        )
        names = {e.name for e in result.entries}
        assert "broken_link" not in names
        assert "file_a.py" in names

    def test_list_dir_permission_error_raises_file_authorization_error(self, service):
        import os

        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ListDirectoryRequest

        if os.getuid() == 0:
            pytest.skip("root can list directories regardless of permissions")

        blocked = tmp_workspace / "blocked_list"
        blocked.mkdir()
        blocked.chmod(0o000)
        try:
            with pytest.raises(FileAuthorizationError):
                svc.list_dir_entries(
                    ListDirectoryRequest(path=str(blocked)),
                    include_dir_sizes=False,
                )
        finally:
            blocked.chmod(0o755)


# -- build_directory_tree tests ----------------------------------------------


class TestBuildDirectoryTree:
    def test_build_tree_root_contains_all_files(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import DirectoryTreeRequest

        result = svc.build_directory_tree(
            DirectoryTreeRequest(path=str(tmp_workspace), depth=3)
        )
        names = {c.name for c in result.root.children}
        assert "file_a.py" in names
        assert "subdir" in names
        assert "binary.bin" in names

    def test_build_tree_depth_one(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import DirectoryTreeRequest

        result = svc.build_directory_tree(
            DirectoryTreeRequest(path=str(tmp_workspace), depth=1)
        )
        for child in result.root.children:
            if child.name == "subdir":
                assert child.children == []

    def test_build_tree_response_has_root(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import DirectoryTreeRequest

        result = svc.build_directory_tree(
            DirectoryTreeRequest(path=str(tmp_workspace), depth=3)
        )
        assert result.root is not None
        assert result.root.type == "dir"


# -- read_text_file tests ----------------------------------------------------


class TestReadTextFile:
    def test_read_text_returns_content(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        result = svc.read_text_file(
            ReadTextFileRequest(path=str(tmp_workspace / "file_a.py"))
        )
        assert "# Python file" in result.content
        assert result.size > 0

    def test_read_text_with_head(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        result = svc.read_text_file(
            ReadTextFileRequest(path=str(tmp_workspace / "file_b.log"), head=1)
        )
        assert "INFO line 1" in result.content
        assert "ERROR line 3" not in result.content

    def test_read_text_with_tail(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        result = svc.read_text_file(
            ReadTextFileRequest(path=str(tmp_workspace / "file_b.log"), tail=1)
        )
        assert "ERROR line 3" in result.content
        assert "INFO line 1" not in result.content

    def test_read_text_unicode_decode_error(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        with pytest.raises(FileValidationError):
            svc.read_text_file(
                ReadTextFileRequest(path=str(tmp_workspace / "binary.bin"))
            )

    def test_read_text_size_limit_exceeded(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        with pytest.raises(FileValidationError):
            svc.read_text_file(
                ReadTextFileRequest(path=str(tmp_workspace / "large.txt"))
            )

    def test_read_text_nonexistent_path(self, service):
        svc, _ = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        with pytest.raises(FileAuthorizationError):
            svc.read_text_file(ReadTextFileRequest(path="/nonexistent/file.txt"))

    def test_read_text_response_fields(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadTextFileRequest

        result = svc.read_text_file(
            ReadTextFileRequest(path=str(tmp_workspace / "file_a.py"))
        )
        assert result.path == str(tmp_workspace / "file_a.py")
        assert isinstance(result.size, int)

    def test_read_text_permission_error_raises_file_authorization_error(self, service):
        import os

        from mcp_servers.file.read_models import ReadTextFileRequest

        svc, tmp_workspace = service
        no_perm = tmp_workspace / "no_perm.txt"
        no_perm.write_text("secret", encoding="utf-8")

        if os.getuid() == 0:
            pytest.skip("root can read files regardless of permissions")

        no_perm.chmod(0o000)
        try:
            with pytest.raises(FileAuthorizationError):
                svc.read_text_file(ReadTextFileRequest(path=str(no_perm)))
        finally:
            no_perm.chmod(0o644)

    def test_read_text_file_not_found_in_allowed_dir_raises_file_not_found_error(
        self, service
    ):
        from mcp_servers.file.read_models import ReadTextFileRequest

        svc, tmp_workspace = service
        with pytest.raises(FileNotFoundError):
            svc.read_text_file(
                ReadTextFileRequest(path=str(tmp_workspace / "ghost.txt"))
            )


# -- read_media_file tests ---------------------------------------------------


class TestReadMediaFile:
    def test_read_media_returns_base64(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMediaFileRequest

        result = svc.read_media_file(
            ReadMediaFileRequest(path=str(tmp_workspace / "binary.bin"))
        )
        decoded = base64.b64decode(result.content_base64)
        assert b"PNG" in decoded

    def test_read_media_mime_type(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMediaFileRequest

        result = svc.read_media_file(
            ReadMediaFileRequest(path=str(tmp_workspace / "binary.bin"))
        )
        assert result.mime_type is not None
        assert len(result.mime_type) > 0

    def test_read_media_size(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMediaFileRequest

        result = svc.read_media_file(
            ReadMediaFileRequest(path=str(tmp_workspace / "binary.bin"))
        )
        assert result.size > 0

    def test_read_media_file_too_large(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMediaFileRequest

        with pytest.raises(FileValidationError):
            svc.read_media_file(
                ReadMediaFileRequest(path=str(tmp_workspace / "large.txt"))
            )

    def test_read_media_file_permission_error_raises_file_authorization_error(
        self, service
    ):
        import os

        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMediaFileRequest

        if os.getuid() == 0:
            pytest.skip("root can read files regardless of permissions")

        blocked = tmp_workspace / "blocked_media.bin"
        blocked.write_bytes(b"\x00\x01\x02")
        blocked.chmod(0o000)
        try:
            with pytest.raises(FileAuthorizationError):
                svc.read_media_file(ReadMediaFileRequest(path=str(blocked)))
        finally:
            blocked.chmod(0o644)

    def test_read_media_file_os_error_raises_file_validation_error(
        self, service, monkeypatch
    ):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMediaFileRequest

        def boom(self: Path) -> bytes:
            raise OSError("simulated device error")

        monkeypatch.setattr(Path, "read_bytes", boom)
        with pytest.raises(FileValidationError):
            svc.read_media_file(
                ReadMediaFileRequest(path=str(tmp_workspace / "binary.bin"))
            )


# -- read_multiple_files tests ------------------------------------------------


class TestReadMultipleFiles:
    def test_read_multiple_success(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMultipleFilesRequest

        result = svc.read_multiple_files(
            ReadMultipleFilesRequest(
                paths=[
                    str(tmp_workspace / "file_a.py"),
                    str(tmp_workspace / "file_b.log"),
                ]
            )
        )
        assert len(result.results) == 2
        assert all(r.content is not None for r in result.results)

    def test_read_multiple_with_errors(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMultipleFilesRequest

        result = svc.read_multiple_files(
            ReadMultipleFilesRequest(
                paths=[
                    str(tmp_workspace / "file_a.py"),
                    "/nonexistent/path.txt",
                ]
            )
        )
        assert len(result.results) == 2
        assert result.results[0].content is not None
        assert result.results[1].error is not None

    def test_read_multiple_missing_path_inside_root(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import ReadMultipleFilesRequest

        result = svc.read_multiple_files(
            ReadMultipleFilesRequest(
                paths=[
                    str(tmp_workspace / "file_a.py"),
                    str(tmp_workspace / "ghost"),
                ]
            )
        )
        assert result.results[0].content is not None
        assert result.results[1].content is None
        assert result.results[1].error is not None

    def test_read_multiple_empty_paths(self, service):
        svc, _ = service
        from mcp_servers.file.read_models import ReadMultipleFilesRequest

        # Empty paths returns empty results (no error raised)
        result = svc.read_multiple_files(ReadMultipleFilesRequest(paths=[]))
        assert len(result.results) == 0

    def test_read_multiple_outside_allowed_dirs(self, service):
        svc, _ = service
        from mcp_servers.file.read_models import ReadMultipleFilesRequest

        result = svc.read_multiple_files(
            ReadMultipleFilesRequest(paths=["/etc/passwd"])
        )
        assert len(result.results) == 1
        assert result.results[0].error is not None


# -- read_single_file tests (direct, error-path characterization) -----------


class TestReadSingleFile:
    def test_read_single_file_size_limit_exceeded(self, service):
        svc, tmp_workspace = service

        result = svc.read_single_file(str(tmp_workspace / "large.txt"))
        assert result.content is None
        assert result.error is not None
        assert "Size limit exceeded" in result.error

    def test_read_single_file_unicode_decode_error(self, service):
        svc, tmp_workspace = service

        result = svc.read_single_file(str(tmp_workspace / "binary.bin"))
        assert result.content is None
        assert result.error == "File cannot be decoded as UTF-8"

    def test_read_single_file_permission_error(self, service):
        import os

        svc, tmp_workspace = service

        if os.getuid() == 0:
            pytest.skip("root can read files regardless of permissions")

        blocked = tmp_workspace / "blocked_single.txt"
        blocked.write_text("secret", encoding="utf-8")
        blocked.chmod(0o000)
        try:
            result = svc.read_single_file(str(blocked))
        finally:
            blocked.chmod(0o644)
        assert result.content is None
        assert result.error is not None

    def test_read_single_file_os_error(self, service, monkeypatch):
        svc, tmp_workspace = service

        def boom(self: Path, encoding: str | None = None) -> str:
            raise OSError("simulated device error")

        monkeypatch.setattr(Path, "read_text", boom)
        result = svc.read_single_file(str(tmp_workspace / "file_a.py"))
        assert result.content is None
        assert result.error == "simulated device error"


# -- search_files tests ------------------------------------------------------


class TestSearchFiles:
    def test_search_files_matches(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import SearchFilesRequest

        result = svc.search_files(
            SearchFilesRequest(path=str(tmp_workspace), pattern="*.py")
        )
        assert len(result.matches) >= 1
        assert any("file_a.py" in m for m in result.matches)

    def test_search_files_no_match(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import SearchFilesRequest

        result = svc.search_files(
            SearchFilesRequest(path=str(tmp_workspace), pattern="*.xyz")
        )
        assert result.matches == []

    def test_search_files_respects_max_results(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import SearchFilesRequest
        from mcp_servers.file.read_service import ReadFileService

        test_svc = ReadFileService(
            allowed_dirs=[tmp_workspace],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=1,
        )
        result = test_svc.search_files(
            SearchFilesRequest(path=str(tmp_workspace), pattern="*")
        )
        assert len(result.matches) <= 1

    def test_search_files_outside_allowed(self, service):
        svc, _ = service
        from mcp_servers.file.read_models import SearchFilesRequest

        with pytest.raises(FileAuthorizationError):
            svc.search_files(SearchFilesRequest(path="/etc", pattern="*"))

    def test_search_files_permission_error_during_traversal_is_swallowed(self, service):
        """A PermissionError raised while rglob-ing a subdirectory is logged
        and swallowed; search continues rather than raising."""
        import os

        svc, tmp_workspace = service
        from mcp_servers.file.read_models import SearchFilesRequest

        if os.getuid() == 0:
            pytest.skip("root can traverse directories regardless of permissions")

        blocked = tmp_workspace / "blocked_search"
        blocked.mkdir()
        (blocked / "inner.py").write_text("x", encoding="utf-8")
        blocked.chmod(0o000)
        try:
            result = svc.search_files(
                SearchFilesRequest(path=str(tmp_workspace), pattern="*.py")
            )
        finally:
            blocked.chmod(0o755)
        # The permission error is caught and logged rather than propagated;
        # the (unordered) traversal must not raise and must never surface
        # the blocked subdirectory's contents.
        assert not any("inner.py" in m for m in result.matches)


# -- grep_files tests --------------------------------------------------------


class TestGrepFiles:
    def test_grep_files_finds_matches(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GrepFilesRequest

        result = svc.grep_files(
            GrepFilesRequest(
                path=str(tmp_workspace),
                pattern="ERROR",
                file_pattern="*.log",
                max_matches=50,
            )
        )
        assert len(result.matches) >= 1
        assert any("ERROR line" in m.line for m in result.matches)

    def test_grep_files_no_match(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GrepFilesRequest

        result = svc.grep_files(
            GrepFilesRequest(
                path=str(tmp_workspace),
                pattern="ZZZNOTFOUND",
                file_pattern="*.log",
                max_matches=50,
            )
        )
        assert result.matches == []
        assert result.truncated is False

    def test_grep_files_invalid_regex(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GrepFilesRequest

        with pytest.raises(FileValidationError):
            svc.grep_files(
                GrepFilesRequest(
                    path=str(tmp_workspace),
                    pattern="[invalid",
                    file_pattern="*",
                    max_matches=50,
                )
            )

    def test_grep_files_truncated(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GrepFilesRequest

        result = svc.grep_files(
            GrepFilesRequest(
                path=str(tmp_workspace),
                pattern=".*",
                file_pattern="*.log",
                max_matches=1,
            )
        )
        assert result.truncated is True

    def test_grep_files_skips_undecodable_file(self, service):
        """A matched file that cannot be decoded as UTF-8 is silently skipped
        (via _read_grep_text returning None) rather than raising."""
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GrepFilesRequest

        result = svc.grep_files(
            GrepFilesRequest(
                path=str(tmp_workspace),
                pattern=".*",
                file_pattern="binary.bin",
                max_matches=50,
            )
        )
        assert result.matches == []
        assert result.truncated is False

    def test_grep_files_permission_error_during_traversal_is_swallowed(self, service):
        import os

        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GrepFilesRequest

        if os.getuid() == 0:
            pytest.skip("root can traverse directories regardless of permissions")

        blocked = tmp_workspace / "blocked_grep"
        blocked.mkdir()
        (blocked / "inner.log").write_text("ERROR secret\n", encoding="utf-8")
        blocked.chmod(0o000)
        try:
            result = svc.grep_files(
                GrepFilesRequest(
                    path=str(tmp_workspace),
                    pattern="ERROR",
                    file_pattern="*.log",
                    max_matches=50,
                )
            )
        finally:
            blocked.chmod(0o755)
        assert not any("inner.log" in m.file for m in result.matches)

    def test_collect_grep_matches_returns_truncated_immediately_at_zero_limit(
        self, service
    ):
        """Direct characterization of the defensive top-of-loop truncation
        check in _collect_grep_matches. Unreachable via the public grep_files
        entry point because GrepFilesRequest.max_matches enforces ge=1."""
        import re

        svc, tmp_workspace = service

        matches, truncated, reason = svc._collect_grep_matches(
            tmp_workspace, re.compile(".*"), "*.log", 0
        )
        assert matches == []
        assert truncated is True
        assert reason is None


# -- get_file_info tests -----------------------------------------------------


class TestGetFileInfo:
    def test_get_file_info_returns_metadata(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GetFileInfoRequest

        result = svc.get_file_info(
            GetFileInfoRequest(path=str(tmp_workspace / "file_a.py"))
        )
        assert result.info.name == "file_a.py"
        assert result.info.type == "file"
        assert result.info.size > 0
        assert result.info.permissions is not None

    def test_get_file_info_directory(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GetFileInfoRequest

        result = svc.get_file_info(
            GetFileInfoRequest(path=str(tmp_workspace / "subdir"))
        )
        assert result.info.type == "dir"

    def test_get_file_info_not_found(self, service):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GetFileInfoRequest

        with pytest.raises(FileNotFoundError):
            svc.get_file_info(
                GetFileInfoRequest(path=str(tmp_workspace / "nonexistent.txt"))
            )

    def test_get_file_info_path_outside_allowed(self, service):
        svc, _ = service
        from mcp_servers.file.read_models import GetFileInfoRequest

        with pytest.raises(FileAuthorizationError):
            svc.get_file_info(GetFileInfoRequest(path="/etc/passwd"))

    def test_get_file_info_os_error_raises_file_validation_error(
        self, service, monkeypatch
    ):
        svc, tmp_workspace = service
        from mcp_servers.file.read_models import GetFileInfoRequest

        real_stat = Path.stat

        # Fail only on get_file_info's explicit target.stat() call. Any stat()
        # reached via Path.exists() must pass through so the pre-existence
        # check still runs; its implementation varies across Python versions,
        # so discriminate by caller identity rather than call count (brittle
        # when the number of intervening stat() calls changes).
        def boom(self: Path, *, follow_symlinks: bool = True):
            caller = sys._getframe(1).f_code.co_name
            if caller != "exists":
                raise OSError("simulated stat failure")
            return real_stat(self, follow_symlinks=follow_symlinks)

        monkeypatch.setattr(Path, "stat", boom)
        with pytest.raises(FileValidationError):
            svc.get_file_info(GetFileInfoRequest(path=str(tmp_workspace / "file_a.py")))


# -- Async formatter tests ---------------------------------------------------


class TestAsyncFormatters:
    @pytest.fixture()
    def svc_with_tmp(self, tmp_path: Path):
        root = tmp_path / "workspace"
        root.mkdir()
        (root / "test.txt").write_text("hello world\nline2\n", encoding="utf-8")
        return ReadFileService(
            allowed_dirs=[root],
            max_read_bytes=1024,
            max_tree_depth=3,
            max_search_results=50,
        ), root

    @pytest.mark.asyncio
    async def test_fmt_read_text_file(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root / "test.txt")}
        result = await svc.fmt_read_text_file(args)
        assert "hello world" in result

    @pytest.mark.asyncio
    async def test_fmt_list_directory(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root)}
        result = await svc.fmt_list_directory(args)
        assert "test.txt" in result

    @pytest.mark.asyncio
    async def test_fmt_list_directory_with_sizes(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root)}
        result = await svc.fmt_list_directory_with_sizes(args)
        assert "test.txt" in result

    @pytest.mark.asyncio
    async def test_fmt_search_files(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root), "pattern": "*.txt"}
        result = await svc.fmt_search_files(args)
        assert "test.txt" in result

    @pytest.mark.asyncio
    async def test_fmt_grep_files(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {
            "path": str(root),
            "pattern": "hello",
            "file_pattern": "*.txt",
            "max_matches": 50,
        }
        result = await svc.fmt_grep_files(args)
        assert "hello" in result

    @pytest.mark.asyncio
    async def test_fmt_grep_files_no_matches(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {
            "path": str(root),
            "pattern": "ZZZNOTFOUND",
            "file_pattern": "*.txt",
            "max_matches": 50,
        }
        result = await svc.fmt_grep_files(args)
        assert result == "No matches found."

    @pytest.mark.asyncio
    async def test_fmt_grep_files_truncated(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {
            "path": str(root),
            "pattern": ".*",
            "file_pattern": "*.txt",
            "max_matches": 1,
        }
        result = await svc.fmt_grep_files(args)
        assert result.endswith("\n... (truncated)")

    @pytest.mark.asyncio
    async def test_fmt_get_file_info(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root / "test.txt")}
        result = await svc.fmt_get_file_info(args)
        assert "test.txt" in result
        assert "size:" in result

    @pytest.mark.asyncio
    async def test_fmt_read_multiple_files(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"paths": [str(root / "test.txt")]}
        result = await svc.fmt_read_multiple_files(args)
        assert "test.txt" in result

    @pytest.mark.asyncio
    async def test_fmt_directory_tree(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root), "depth": 3}
        result = await svc.fmt_directory_tree(args)
        assert "[Tree:" in result
        assert "nodes" in result

    @pytest.mark.asyncio
    async def test_fmt_read_media_file(self, svc_with_tmp):
        svc, root = svc_with_tmp
        args = {"path": str(root / "test.txt")}
        result = await svc.fmt_read_media_file(args)
        assert "base64:" in result


# -- Dispatch table tests ----------------------------------------------------


class TestDispatchTable:
    def test_get_dispatch_table_has_all_keys(self, service):
        svc, _ = service
        table = svc.get_dispatch_table()
        expected = {
            "list_directory",
            "list_directory_with_sizes",
            "directory_tree",
            "read_text_file",
            "read_media_file",
            "read_multiple_files",
            "search_files",
            "grep_files",
            "get_file_info",
        }
        assert set(table.keys()) == expected

    def test_dispatch_table_values_are_callable(self, service):
        svc, _ = service
        table = svc.get_dispatch_table()
        for key, handler in table.items():
            assert callable(handler)


# -- Error-path tests (domain exceptions) ------------------------------------


class TestErrorPaths:
    def test_check_size_limit_raises_file_validation_error(
        self, tmp_path: Path
    ) -> None:
        from mcp_servers.file.common import FileValidationError, check_size_limit

        f = tmp_path / "big.txt"
        f.write_text("x" * 200, encoding="utf-8")
        with pytest.raises(FileValidationError, match="exceeds"):
            check_size_limit(f, max_bytes=10)

    def test_grep_files_invalid_regex_raises_file_validation_error(
        self, service
    ) -> None:
        from mcp_servers.file.common import FileValidationError
        from mcp_servers.file.read_models import GrepFilesRequest

        svc, root = service
        req = GrepFilesRequest(path=str(root), pattern="[invalid(regex")
        with pytest.raises(FileValidationError, match="Invalid regular expression"):
            svc.grep_files(req)

    def test_read_service_max_tree_depth_property(self, service) -> None:
        svc, _ = service
        assert svc.max_tree_depth == 3


# -- build_service factory ---------------------------------------------------


class TestBuildService:
    def test_build_service_empty_allowed_dirs_warns(
        self, caplog: pytest.LogCaptureFixture
    ) -> None:
        import logging

        from mcp_servers.file.read_models import FileReadConfig
        from mcp_servers.file.read_service import build_service

        cfg = FileReadConfig(allowed_dirs=[])
        with caplog.at_level(logging.WARNING):
            svc = build_service(cfg)
        assert "ALLOWED_DIRS is empty" in caplog.text
        assert svc._allowed_dirs == []

    def test_build_service_with_allowed_dirs(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import FileReadConfig
        from mcp_servers.file.read_service import build_service

        cfg = FileReadConfig(
            allowed_dirs=[str(tmp_path)],
            max_read_bytes=512000,
            max_depth=4,
            max_files_per_batch=25,
        )
        svc = build_service(cfg)
        assert svc._allowed_dirs == [Path(str(tmp_path))]
        assert svc.max_read_bytes == 512000
        assert svc.max_tree_depth == 4
        assert svc._max_search_results == 25


# -- Traversal symlink exclusion (REQ-002) ------------------------------------


def _limited_service(root: Path, **limits: int | float):
    """ReadFileService built from FileReadConfig.from_dict with lowered limits."""
    from mcp_servers.file.read_models import FileReadConfig
    from mcp_servers.file.read_service import build_service

    cfg = FileReadConfig.from_dict(
        {
            "allowed_dirs": [str(root)],
            "max_read_bytes": 1024,
            "max_tree_depth": 3,
            "max_search_results": 50,
            **limits,
        }
    )
    return build_service(cfg)


class TestTraversalSymlinkExclusion:
    """Enumeration skips symlink entries before any stat() call (REQ-002). The
    authorization symlink cases stay in TestSecurityWrappers; these cover
    traversal-enumeration behavior."""

    def _setup(self, tmp_path: Path) -> tuple[Path, Path]:
        root = tmp_path / "workspace"
        root.mkdir()
        external = tmp_path / "external"
        external.mkdir()
        (external / "secret.txt").write_text("needle", encoding="utf-8")
        return root, external

    def test_search_skips_symlink_to_external_file(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        root, external = self._setup(tmp_path)
        (root / "link.txt").symlink_to(external / "secret.txt")
        svc = _limited_service(root)
        result = svc.search_files(SearchFilesRequest(path=str(root), pattern="*.txt"))
        assert result.matches == []
        assert result.truncation_reason is None

    def test_search_skips_symlink_to_external_directory(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        root, external = self._setup(tmp_path)
        (root / "linkdir").symlink_to(external)
        svc = _limited_service(root)
        result = svc.search_files(SearchFilesRequest(path=str(root), pattern="*.txt"))
        assert result.matches == []
        assert result.truncation_reason is None

    def test_search_skips_chained_symlink_to_outside(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        root, external = self._setup(tmp_path)
        chain = tmp_path / "chain.txt"
        chain.symlink_to(external / "secret.txt")
        (root / "link.txt").symlink_to(chain)
        svc = _limited_service(root)
        result = svc.search_files(SearchFilesRequest(path=str(root), pattern="*.txt"))
        assert result.matches == []
        assert result.truncation_reason is None

    def test_search_completes_with_self_referential_symlink_loop(
        self, tmp_path: Path
    ) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        root, _ = self._setup(tmp_path)
        (root / "loop").symlink_to(root)
        svc = _limited_service(root)
        result = svc.search_files(SearchFilesRequest(path=str(root), pattern="*"))
        assert result.matches == []
        assert result.truncation_reason is None

    def test_search_skips_broken_symlink_without_raising(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        root, _ = self._setup(tmp_path)
        (root / "broken.txt").symlink_to(tmp_path / "missing.txt")
        svc = _limited_service(root)
        result = svc.search_files(SearchFilesRequest(path=str(root), pattern="*.txt"))
        assert result.matches == []
        assert result.truncation_reason is None

    def test_grep_skips_symlinked_file(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import GrepFilesRequest

        root, external = self._setup(tmp_path)
        (root / "link.txt").symlink_to(external / "secret.txt")
        svc = _limited_service(root)
        result = svc.grep_files(GrepFilesRequest(path=str(root), pattern="needle"))
        assert result.matches == []
        assert result.truncation_reason is None

    def test_tree_skips_symlink_entries(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import DirectoryTreeRequest

        root, external = self._setup(tmp_path)
        (root / "link.txt").symlink_to(external / "secret.txt")
        (root / "real.txt").write_text("x", encoding="utf-8")
        svc = _limited_service(root)
        result = svc.build_directory_tree(DirectoryTreeRequest(path=str(root), depth=3))
        assert [child.name for child in result.root.children] == ["real.txt"]
        assert result.truncation_reason is None


# -- Traversal limits with structured truncation reason (REQ-003) -------------


class TestTraversalLimits:
    """Each limit stop reports its structured reason; deadline cases use a fixed
    small deadline with a pre-created tree, never time-based sleeps."""

    def test_search_scanned_file_limit(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        for i in range(6):
            (tmp_path / f"f{i}.txt").write_text("x", encoding="utf-8")
        svc = _limited_service(tmp_path, max_scanned_files=3)
        result = svc.search_files(
            SearchFilesRequest(path=str(tmp_path), pattern="*.txt")
        )
        assert result.truncation_reason == "scanned_file_limit"
        assert len(result.matches) <= 3

    def test_search_byte_limit(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        for i in range(3):
            (tmp_path / f"f{i}.txt").write_bytes(b"x" * 100)
        svc = _limited_service(tmp_path, max_total_scan_bytes=250)
        result = svc.search_files(
            SearchFilesRequest(path=str(tmp_path), pattern="*.txt")
        )
        assert result.truncation_reason == "byte_limit"

    def test_search_deadline(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        for i in range(3):
            (tmp_path / f"f{i}.txt").write_text("x", encoding="utf-8")
        svc = _limited_service(tmp_path, traversal_deadline_sec=0.0)
        result = svc.search_files(
            SearchFilesRequest(path=str(tmp_path), pattern="*.txt")
        )
        assert result.truncation_reason == "deadline"

    def test_tree_node_limit(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import DirectoryTreeRequest
        from mcp_servers.file.read_static_helpers import count_tree_nodes

        for i in range(10):
            (tmp_path / f"f{i}.txt").write_text("x", encoding="utf-8")
        svc = _limited_service(tmp_path, max_tree_nodes=5)
        result = svc.build_directory_tree(
            DirectoryTreeRequest(path=str(tmp_path), depth=3)
        )
        assert result.truncation_reason == "node_limit"
        assert count_tree_nodes(result.root) == 5

    def test_grep_scanned_file_limit(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import GrepFilesRequest

        for i in range(6):
            (tmp_path / f"f{i}.txt").write_text("needle\n", encoding="utf-8")
        svc = _limited_service(tmp_path, max_scanned_files=3)
        result = svc.grep_files(GrepFilesRequest(path=str(tmp_path), pattern="needle"))
        assert result.truncation_reason == "scanned_file_limit"
        assert result.truncated is False

    def test_grep_byte_limit(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import GrepFilesRequest

        for i in range(3):
            (tmp_path / f"f{i}.txt").write_text("needle" + "x" * 94, encoding="utf-8")
        svc = _limited_service(tmp_path, max_total_scan_bytes=250)
        result = svc.grep_files(GrepFilesRequest(path=str(tmp_path), pattern="needle"))
        assert result.truncation_reason == "byte_limit"

    def test_grep_deadline(self, tmp_path: Path) -> None:
        from mcp_servers.file.read_models import GrepFilesRequest

        for i in range(3):
            (tmp_path / f"f{i}.txt").write_text("needle\n", encoding="utf-8")
        svc = _limited_service(tmp_path, traversal_deadline_sec=0.0)
        result = svc.grep_files(GrepFilesRequest(path=str(tmp_path), pattern="needle"))
        assert result.truncation_reason == "deadline"
        assert result.truncated is False


# -- Traversal stat race (OSError during enumeration) -------------------------


# The scan loops whose try-wrapped size stat() the race tests below target
# (`scripts/mcp_servers/file/read_business.py`: `search_files`,
# `_collect_grep_matches`).
_SCAN_SIZE_CHECKS = frozenset({"search_files", "_collect_grep_matches"})


class TestTraversalStatRace:
    """The enumeration guards the size check with try/except OSError: a file that
    disappears between the type check and stat() is skipped, not raised. The
    symlink cases in TestTraversalSymlinkExclusion skip entries before any stat,
    so these tests patch Path.stat to reach the except branch."""

    def _raise_on_stat_for(self, monkeypatch: pytest.MonkeyPatch, target: Path) -> None:
        """Raise on the size stat() of `target`, never on the type check.

        `Path.is_file()` reaches stat() through a path that varies across Python
        versions (3.14 hands it to `os.stat`, so no `Path.stat` call is counted at
        all), so the injection discriminates by caller identity rather than call
        count, the same rule as the `get_file_info` race test above: only the
        stat() inside the scan loop's try block sees the file as vanished.
        """

        real_stat = Path.stat

        def _fail(self: Path, follow_symlinks: bool = True) -> os.stat_result:
            caller = sys._getframe(1).f_code.co_name
            if self == target and follow_symlinks and caller in _SCAN_SIZE_CHECKS:
                raise OSError("simulated vanished file")
            return real_stat(self, follow_symlinks=follow_symlinks)

        monkeypatch.setattr(Path, "stat", _fail)

    def test_search_skips_file_that_vanishes_before_stat(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file.read_models import SearchFilesRequest

        (tmp_path / "f.txt").write_text("x", encoding="utf-8")
        self._raise_on_stat_for(monkeypatch, tmp_path / "f.txt")
        svc = _limited_service(tmp_path)
        result = svc.search_files(
            SearchFilesRequest(path=str(tmp_path), pattern="*.txt")
        )
        assert result.matches == []
        assert result.truncation_reason is None

    def test_grep_skips_file_that_vanishes_before_stat(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from mcp_servers.file.read_models import GrepFilesRequest

        (tmp_path / "f.txt").write_text("needle\n", encoding="utf-8")
        self._raise_on_stat_for(monkeypatch, tmp_path / "f.txt")
        svc = _limited_service(tmp_path)
        result = svc.grep_files(GrepFilesRequest(path=str(tmp_path), pattern="needle"))
        assert result.matches == []
        assert result.truncation_reason is None
