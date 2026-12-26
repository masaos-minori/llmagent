"""Japanese memory search: segmentation, save-then-search, fallback, and rebuild.

Requirement source:
`issues/done/20261224-211814_ltm002_japanese-memory-text-search.md`.
"""

from __future__ import annotations

import dataclasses
import logging
import threading
from pathlib import Path
from unittest.mock import patch

import pytest
from agent.memory import fts_text, write_ops
from agent.memory.enums import EventType
from agent.memory.fts_text import query_terms
from agent.memory.models import EpisodicEvent
from agent.memory.retriever import FtsRetriever
from db.config import DbConfig
from db.create_schema import create_session_schema
from db.helper import SQLiteHelper

from tests.agent._config_test_defaults import MIN_DB_CONFIG

pytestmark = pytest.mark.contract

_CONTENT = "DB接続が切れた原因を調べた。server は正常でした。"


@pytest.fixture
def db_config(tmp_path: Path) -> DbConfig:
    cfg: DbConfig = dataclasses.replace(
        MIN_DB_CONFIG,
        session_db_path=str(tmp_path / "session.sqlite"),
        session_vector_enabled=False,
    )
    create_session_schema(cfg)
    return cfg


def _save(cfg: DbConfig, content: str = _CONTENT, event_id: str = "e1") -> None:
    write_ops.save_event(
        EpisodicEvent(
            event_id=event_id,
            event_type=EventType.FAILURE,
            content=content,
            summary=content[:100],
        ),
        db_config=cfg,
    )


def _found(cfg: DbConfig, query: str) -> list[str]:
    return [
        hit.event.content for hit in FtsRetriever(db_config=cfg).search(query, limit=5)
    ]


@pytest.mark.parametrize(
    "query", ["接続", "原因", "DB接続", "調べる", "server", "ｻｰﾊﾞｰ server"]
)
def test_words_inside_a_japanese_sentence_are_found(
    db_config: DbConfig, query: str
) -> None:
    _save(db_config)

    assert _found(db_config, query) == [_CONTENT]


@pytest.mark.parametrize("query", ["の", "していました", "続が"])
def test_particles_and_fragments_find_nothing(db_config: DbConfig, query: str) -> None:
    _save(db_config)

    assert _found(db_config, query) == []


def test_stored_content_is_unchanged(db_config: DbConfig) -> None:
    _save(db_config)

    with SQLiteHelper("session", db_config=db_config).open() as db:
        rows = db.fetchall("SELECT content FROM episodic_events")

    assert rows[0][0] == _CONTENT


def test_tokenizer_failure_falls_back_to_the_raw_text(
    db_config: DbConfig, caplog: pytest.LogCaptureFixture
) -> None:
    with (
        patch.object(fts_text, "_morphemes", side_effect=RuntimeError("no dictionary")),
        caplog.at_level(logging.WARNING),
    ):
        _save(db_config, "接続エラー")
        assert _found(db_config, "接続エラー") == ["接続エラー"]

    assert "segmentation failed" in caplog.text


def test_text_over_the_tokenizer_limit_is_indexed(db_config: DbConfig) -> None:
    content = "接続の確認。" * 10000
    _save(db_config, content)

    assert len(_found(db_config, "接続")) == 1  # the DTO bounds the stored content


def _index_unsegmented(cfg: DbConfig) -> None:
    with patch.object(write_ops, "index_text", side_effect=lambda text: text):
        _save(cfg)


def test_rebuild_segments_old_rows_and_is_repeatable(db_config: DbConfig) -> None:
    _index_unsegmented(db_config)
    assert _found(db_config, "接続") == []

    for _ in range(2):
        result = write_ops.rebuild_fts_index(db_config, stop=threading.Event())
        assert (result.events, result.fts_rows, result.verified) == (1, 1, True)

    assert _found(db_config, "接続") == [_CONTENT]


def test_stopped_rebuild_keeps_the_previous_index(db_config: DbConfig) -> None:
    _index_unsegmented(db_config)
    stop = threading.Event()
    stop.set()

    result = write_ops.rebuild_fts_index(db_config, stop=stop)

    assert result.interrupted
    assert not result.verified
    assert _found(db_config, "server") == [_CONTENT]


def test_stop_words_are_not_search_terms() -> None:
    assert query_terms("what is the state of it") == ["state"]
    assert query_terms("The WAL checkpoint for SQLite") == [
        "WAL",
        "checkpoint",
        "SQLite",
    ]
    assert query_terms("what can we do about this") == []
