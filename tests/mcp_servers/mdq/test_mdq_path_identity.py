#!/usr/bin/env python3
"""Every spelling of a file is stored and looked up as one canonical path.

Source: issues/done/20261226-010724_mdqpath001_store-and-match-canonical.md (REQ-001, REQ-002).
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest
from mcp_servers.mdq.mdq_models import (
    GrepDocsRequest,
    IndexPathsRequest,
    OutlineRequest,
    RefreshIndexRequest,
    SearchDocsRequest,
    StatsRequest,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract

SPELLINGS = ("relative", "dotdot", "symlinked_dir", "symlinked_file")


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    base = (tmp_path / "root").resolve()
    (base / "docs").mkdir(parents=True)
    (base / "other").mkdir()
    (base / "alias").symlink_to(base / "docs", target_is_directory=True)
    (base / "link.md").symlink_to(base / "docs" / "a.md")
    (base / "docs" / "a.md").write_text("# Title\n\nneedle text", encoding="utf-8")
    monkeypatch.chdir(base)
    return base


@pytest.fixture
def service(tmp_path: Path, root: Path) -> MdqService:
    svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
    svc._allowed_dirs = [str(root)]
    return svc


def _spell(root: Path, spelling: str) -> str:
    return {
        "relative": "docs/a.md",
        "dotdot": f"{root}/other/../docs/a.md",
        "symlinked_dir": f"{root}/alias/a.md",
        "symlinked_file": f"{root}/link.md",
    }[spelling]


@pytest.mark.parametrize("spelling", SPELLINGS)
class TestOneCanonicalPath:
    async def test_readers_report_the_indexed_file(
        self, service: MdqService, root: Path, spelling: str
    ) -> None:
        canonical = str(root / "docs" / "a.md")
        await service.index_paths(IndexPathsRequest(paths=[_spell(root, spelling)]))

        stats, _ = await service.stats(StatsRequest())
        assert stats.startswith("Documents: 1,")
        found, _ = await service.search_docs(SearchDocsRequest(query="needle"))
        assert canonical in found
        for path in (canonical, _spell(root, spelling)):
            outline, meta = await service.outline(OutlineRequest(path=path))
            assert "Title" in outline
            assert meta["stale"] is False
            grep, _ = await service.grep_docs(
                GrepDocsRequest(pattern="needle", paths=[path])
            )
            assert canonical in grep

    async def test_reindexing_under_another_spelling_keeps_one_document(
        self, service: MdqService, root: Path, spelling: str
    ) -> None:
        await service.index_paths(IndexPathsRequest(paths=[_spell(root, spelling)]))
        _, metadata = await service.index_paths(
            IndexPathsRequest(paths=[str(root / "docs" / "a.md")])
        )

        assert cast("dict[str, int]", metadata)["failed_count"] == 0
        stats, _ = await service.stats(StatsRequest())
        assert stats.startswith("Documents: 1,")

    @pytest.mark.parametrize(
        "directory",
        [
            lambda root: "docs",
            lambda root: f"{root}/other/../docs",
            lambda root: f"{root}/alias",
        ],
        ids=["relative", "dotdot", "symlinked_dir"],
    )
    async def test_refresh_removes_the_row_of_a_deleted_file(
        self,
        service: MdqService,
        root: Path,
        spelling: str,
        directory: Callable[[Path], str],
    ) -> None:
        await service.index_paths(IndexPathsRequest(paths=[_spell(root, spelling)]))
        (root / "docs" / "a.md").unlink()

        await service.refresh_index(RefreshIndexRequest(paths=[directory(root)]))

        stats, _ = await service.stats(StatsRequest())
        assert stats.startswith("Documents: 0,")
