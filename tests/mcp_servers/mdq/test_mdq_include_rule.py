"""`include_globs` binds explicitly given paths and is judged from the allowed root.

One `refresh_index` run must never index a file and delete it again.

Contract: `docs/22_mcp/mcp_04_04_mdq.md` (index scan semantics);
`issues/done/20261226-074111_mdqincl001_stop-refresh-index-deleting.md`.
"""

from __future__ import annotations

from pathlib import Path
from typing import cast

import pytest
from mcp_servers.mdq.index_scan import iter_indexable_files
from mcp_servers.mdq.mdq_models import IndexPathsRequest, RefreshIndexRequest
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq.test_mdq_excluded_explicit import _indexed
from tests.mcp_servers.mdq.test_mdq_scan_semantics import _service

pytestmark = pytest.mark.contract


@pytest.fixture()
def service(tmp_path: Path) -> MdqService:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "private.md").write_text("# P\n\nPrivate")
    (tmp_path / "public" / "sub").mkdir(parents=True)
    (tmp_path / "public" / "a.md").write_text("# A\n\nPublic")
    return cast("MdqService", _service(tmp_path, include_globs=["public/*.md"]))


@pytest.mark.parametrize("dry_run", [False, True])
async def test_index_paths_skips_unmatched_explicit_file(
    service: MdqService, tmp_path: Path, dry_run: bool
) -> None:
    await service.index_paths(
        IndexPathsRequest(
            paths=[str(tmp_path / "docs" / "private.md")], dry_run=dry_run
        )
    )

    assert _indexed(service) == set()


@pytest.mark.parametrize("force", [False, True])
async def test_refresh_does_not_index_and_delete_unmatched_explicit_file(
    service: MdqService, tmp_path: Path, force: bool
) -> None:
    text, _ = await service.refresh_index(
        RefreshIndexRequest(paths=[str(tmp_path / "docs" / "private.md")], force=force)
    )

    assert "Indexed: 0" in text
    assert "Deleted from index: 0" in text
    assert _indexed(service) == set()


@pytest.mark.parametrize("named", ["public/a.md", "public", "."])
async def test_matching_file_survives_refresh_of_any_named_path(
    service: MdqService, tmp_path: Path, named: str
) -> None:
    for _ in range(2):
        text, _ = await service.refresh_index(
            RefreshIndexRequest(paths=[str(tmp_path / named)])
        )

        assert "Deleted from index: 0" in text
        assert _indexed(service) == {"a.md"}


def test_scan_below_pattern_prefix_keeps_the_root_relative_rule(
    service: MdqService, tmp_path: Path
) -> None:
    (tmp_path / "public" / "sub" / "b.md").write_text("# B\n\nNested")

    found = iter_indexable_files(service, tmp_path / "public")

    assert found == [(tmp_path / "public" / "a.md").resolve()]
