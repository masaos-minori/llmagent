"""tests/mcp_servers/mdq/test_mdq_index_state_consistency.py

Key identity from the state side: filenames that share a prefix or carry `LIKE` wildcard
characters resolve to one exact `index_state` key, so a delete for one file cannot remove another
file's state row (REQ-003). The other half is the forced-then-incremental sequence: forced mode
records the same canonical key incremental mode compares, so the next run reports no change
(REQ-004, AC-2).

Assertions read `index_state` rows by exact key, so they do not depend on the delete statement
form. `tests/mcp_servers/mdq/test_index_delete.py` covers the same boundary from the delete side.
The wildcard cases use names the indexer can index, since only `.md` files reach `index_state`
(`scripts/mcp_servers/mdq/indexer.py` 307).
"""

from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

import pytest
from mcp_servers.mdq.index_delete import delete_file_from_index
from mcp_servers.mdq.index_state import (
    index_state_key_for_path,
    path_from_index_state_key,
)
from mcp_servers.mdq.indexer import refresh_paths
from mcp_servers.mdq.mdq_models import RefreshIndexRequest
from mcp_servers.mdq.mdq_service import MdqService

from tests.mcp_servers.mdq._startup import make_startup

pytestmark = pytest.mark.contract


@pytest.fixture()
def service(tmp_path: Path) -> MdqService:
    """MdqService with a private database, jailed to tmp_path."""
    svc = MdqService(make_startup(str(tmp_path / "mdq.sqlite")))
    svc._allowed_dirs = [str(tmp_path)]
    return svc


def _state_rows(service: MdqService) -> dict[str, str]:
    """Every `index_state` row on a separate connection, keyed by the exact stored key."""
    conn = sqlite3.connect(service.db_path)
    try:
        return {
            str(row[0]): str(row[1])
            for row in conn.execute("SELECT key, value FROM index_state")
        }
    finally:
        conn.close()


def _key(path: Path) -> str:
    """The canonical key the indexer builds for one path."""
    return f"mtime:{str(path)}"


def _delete_state(service: MdqService, path: Path) -> None:
    """Run the delete helper and commit, which is the caller-owned transaction shape."""
    conn = service._get_db_connection()
    try:
        delete_file_from_index(service, conn, path)
        conn.commit()
    finally:
        conn.close()


class TestSharedPrefixKeysStayIndependent:
    """REQ-003: one file's delete removes only its own key. A statement that treated the key as a
    pattern would sweep the row for a filename that is a wildcard match or a literal prefix."""

    def test_literal_prefix_file_keeps_its_own_key(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        first = tmp_path / "ab.md"
        longer = tmp_path / "abc.md"
        first.write_text("# A\n\nOne")
        longer.write_text("# B\n\nTwo")

        asyncio.run(refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))
        rows = _state_rows(service)
        assert set(rows) == {_key(first), _key(longer)}

        _delete_state(service, first)

        assert _state_rows(service) == {_key(longer): rows[_key(longer)]}

    def test_percent_in_a_key_is_data_not_a_wildcard(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """A key containing `%` must remove only its own row, not one the same string would match as a
        pattern under `LIKE`."""
        wildcard_key = tmp_path / "a%.md"
        other = tmp_path / "aZ.md"
        wildcard_key.write_text("# A\n\nOne")
        other.write_text("# B\n\nTwo")

        asyncio.run(refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))
        rows = _state_rows(service)

        _delete_state(service, wildcard_key)

        assert _state_rows(service) == {_key(other): rows[_key(other)]}

    def test_underscore_in_a_key_is_data_not_a_wildcard(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        """`_` is `LIKE`'s single-character wildcard, so a key with `_` must not reach a row whose
        filename differs by one character."""
        wildcard_key = tmp_path / "a_b.md"
        other = tmp_path / "axb.md"
        wildcard_key.write_text("# A\n\nOne")
        other.write_text("# B\n\nTwo")

        asyncio.run(refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)])))
        rows = _state_rows(service)

        _delete_state(service, wildcard_key)

        assert _state_rows(service) == {_key(other): rows[_key(other)]}


class TestForcedRefreshLeavesIncrementalState:
    """REQ-004, AC-2: forced refresh records the canonical key for each file it indexes, so the
    next incremental run reads the same key and reports no change."""

    def test_forced_then_incremental_reports_no_change(
        self, service: MdqService, tmp_path: Path
    ) -> None:
        (tmp_path / "a.md").write_text("# A\n\nOne")
        (tmp_path / "b.md").write_text("# B\n\nTwo")

        forced = asyncio.run(
            refresh_paths(
                service, RefreshIndexRequest(paths=[str(tmp_path)], force=True)
            )
        )
        assert (forced["committed_file_count"], forced["failed_file_count"]) == (2, 0)

        rows = _state_rows(service)
        assert set(rows) == {_key(tmp_path / "a.md"), _key(tmp_path / "b.md")}

        incremental = asyncio.run(
            refresh_paths(service, RefreshIndexRequest(paths=[str(tmp_path)]))
        )
        assert (
            incremental["committed_file_count"],
            incremental["unchanged_file_count"],
        ) == (0, 2)
        assert _state_rows(service) == rows


class TestKeyConstructorAndParserPair:
    def test_construct_then_parse_round_trips_and_a_non_file_key_is_none(
        self, tmp_path: Path
    ) -> None:
        path = tmp_path / "note.md"
        assert path_from_index_state_key(index_state_key_for_path(path)) == str(path)
        assert path_from_index_state_key("other:key") is None
