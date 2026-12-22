"""Integration tests: RagRepository.vector_search <-> the real sqlite-vec vec0 extension.

The mock-based unit tests cannot see that vec0 rejects a JOIN with an outer LIMIT, so
these cases run the repository SQL against a temp rag.sqlite built from the canonical DDL.
They skip when the extension file is absent (CI has no extension installed).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from pathlib import Path

import pytest
from db.helper import SQLiteHelper
from db.schema_sql import build_rag_schema_sql
from rag.repository import RagRepository
from rag.utils import floats_to_blob

from tests.integration.conftest import _VEC_SO

pytestmark = pytest.mark.skipif(
    not Path(_VEC_SO).exists(), reason="sqlite-vec extension not installed"
)

_DIMS = 4
_ORIGIN = [0.0, 0.0, 0.0, 0.0]
# chunk_id -> embedding; distance to the origin grows with the id
_CHUNKS = {1: [1.0, 0.0, 0.0, 0.0], 2: [2.0, 0.0, 0.0, 0.0], 3: [3.0, 0.0, 0.0, 0.0]}
_ORPHAN_ID = 99


def _build_db(db_path: Path, *, with_orphan: bool) -> None:
    conn = sqlite3.connect(str(db_path))
    conn.enable_load_extension(True)
    conn.load_extension(_VEC_SO)
    conn.enable_load_extension(False)
    conn.executescript(build_rag_schema_sql(_DIMS))
    conn.execute(
        "INSERT INTO documents (doc_id, url, title, lang, fetched_at)"
        " VALUES (1, 'http://u', 't', 'en', '2026-12-22T00:00:00')"
    )
    for chunk_id, embedding in _CHUNKS.items():
        conn.execute(
            "INSERT INTO chunks (chunk_id, doc_id, chunk_index, content)"
            " VALUES (?, 1, ?, ?)",
            (chunk_id, chunk_id, f"content {chunk_id}"),
        )
        conn.execute(
            "INSERT INTO chunks_vec (chunk_id, embedding) VALUES (?, ?)",
            (chunk_id, floats_to_blob(embedding)),
        )
    if with_orphan:
        # A vec row with no chunks row, and nearer to the query than every real chunk.
        conn.execute(
            "INSERT INTO chunks_vec (chunk_id, embedding) VALUES (?, ?)",
            (_ORPHAN_ID, floats_to_blob([0.1, 0.0, 0.0, 0.0])),
        )
    conn.commit()
    conn.close()


def _repository(db_path: Path) -> Iterator[RagRepository]:
    with SQLiteHelper("rag", db_path=str(db_path), sqlite_vec_so=_VEC_SO).open(
        row_factory=True
    ) as db:
        yield RagRepository(db)


@pytest.fixture
def repo(tmp_path: Path) -> Iterator[RagRepository]:
    db_path = tmp_path / "rag.sqlite"
    _build_db(db_path, with_orphan=False)
    yield from _repository(db_path)


@pytest.fixture
def repo_with_orphan(tmp_path: Path) -> Iterator[RagRepository]:
    db_path = tmp_path / "rag_orphan.sqlite"
    _build_db(db_path, with_orphan=True)
    yield from _repository(db_path)


def test_vector_search_returns_hits_nearest_first(repo: RagRepository) -> None:
    hits = repo.vector_search(_ORIGIN, top_k=10)

    assert [h.chunk_id for h in hits] == [1, 2, 3]
    assert hits[0].content == "content 1"
    assert hits[0].url == "http://u"
    distances = [h.distance for h in hits]
    assert all(d is not None for d in distances)
    assert distances == sorted(d for d in distances if d is not None)


def test_vector_search_limits_to_top_k(repo: RagRepository) -> None:
    hits = repo.vector_search(_ORIGIN, top_k=2)

    assert [h.chunk_id for h in hits] == [1, 2]


def test_orphan_vec_row_shortens_the_result_without_error(
    repo_with_orphan: RagRepository,
) -> None:
    # The orphan is the nearest row, so the bound k=3 spends one slot on it and the
    # join drops it: two real hits, no error.
    hits = repo_with_orphan.vector_search(_ORIGIN, top_k=3)

    assert [h.chunk_id for h in hits] == [1, 2]
    assert _ORPHAN_ID not in [h.chunk_id for h in hits]


def test_top_k_above_the_vec0_maximum_does_not_raise(repo: RagRepository) -> None:
    hits = repo.vector_search(_ORIGIN, top_k=5000)

    assert [h.chunk_id for h in hits] == [1, 2, 3]
