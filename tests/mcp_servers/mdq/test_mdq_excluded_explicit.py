"""`exclude_globs` binds explicitly given paths and is judged from the allowed root.

The lifetime of an indexed row must not depend on which path a later request names.

Contract: `docs/22_mcp/mcp_04_04_mdq.md` (index scan semantics);
`issues/done/20261226-011101_mdqglob001_refresh-deletes-excluded-explicit.md`.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from mcp_servers.mdq.mdq_models import (
    IndexPathsRequest,
    RefreshIndexRequest,
)
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq.test_mdq_scan_semantics import _service

pytestmark = pytest.mark.contract

EXCLUDED_LINE = "Excluded by exclude_globs, not indexed: drafts/d.md"


@pytest.fixture()
def service(tmp_path: Path) -> MdqService:
    (tmp_path / "drafts").mkdir()
    (tmp_path / "drafts" / "d.md").write_text("# D\n\nDraft")
    (tmp_path / "keep.md").write_text("# K\n\nKeep")
    return cast("MdqService", _service(tmp_path, exclude_globs=["drafts/**"]))


def _indexed(service: MdqService) -> set[str]:
    conn = service._get_db_connection()
    try:
        rows = conn.execute("SELECT source_path FROM documents").fetchall()
    finally:
        conn.close()
    return {Path(str(row[0])).name for row in rows}


@pytest.mark.parametrize("dry_run", [False, True])
async def test_index_paths_refuses_and_reports_excluded_file(
    service: MdqService, tmp_path: Path, dry_run: bool
) -> None:
    text, _ = await service.index_paths(
        IndexPathsRequest(paths=[str(tmp_path / "drafts" / "d.md")], dry_run=dry_run)
    )

    assert EXCLUDED_LINE in text
    assert _indexed(service) == set()


@pytest.mark.parametrize(
    ("force", "dry_run"), [(False, False), (True, False), (False, True)]
)
async def test_refresh_refuses_and_reports_excluded_file(
    service: MdqService, tmp_path: Path, force: bool, dry_run: bool
) -> None:
    text, _ = await service.refresh_index(
        RefreshIndexRequest(
            paths=[str(tmp_path / "drafts" / "d.md")], force=force, dry_run=dry_run
        )
    )

    assert EXCLUDED_LINE in text
    assert _indexed(service) == set()


@pytest.mark.parametrize("named", ["drafts", "."])
async def test_scan_exclusion_does_not_depend_on_named_directory(
    service: MdqService, tmp_path: Path, named: str
) -> None:
    await service.index_paths(IndexPathsRequest(paths=[str(tmp_path / named)]))

    assert "d.md" not in _indexed(service)


async def test_symlink_name_does_not_bring_in_excluded_target(
    service: MdqService, tmp_path: Path
) -> None:
    (tmp_path / "alias.md").symlink_to(tmp_path / "drafts" / "d.md")

    await service.index_paths(IndexPathsRequest(paths=[str(tmp_path)]))

    assert _indexed(service) == {"keep.md"}


async def test_refresh_purges_rows_after_an_exclusion_is_added(
    service: MdqService, tmp_path: Path
) -> None:
    service.exclude_globs = []
    await service.index_paths(IndexPathsRequest(paths=[str(tmp_path)]))
    assert _indexed(service) == {"d.md", "keep.md"}

    service.exclude_globs = ["drafts/**"]
    await service.refresh_index(RefreshIndexRequest(paths=[str(tmp_path / "drafts")]))

    assert _indexed(service) == {"keep.md"}
