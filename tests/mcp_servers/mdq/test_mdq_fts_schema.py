"""tests/mcp_servers/mdq/test_mdq_fts_schema.py

Readiness compares the stored FTS5 definition and the trigger SQL, not names (REQ-001, AC-1, AC-2).

Each case applies the canonical statements to a test database and replaces one statement with the
drifted variant, so the refusal can only be the definition difference the name-only comparison accepted.
Readiness is asserted through `check_health()`, the published contract. The differing object is named
through the comparison contract's message, because the health body carries a dependency key and a reason
code and cannot carry the object name (REQ-003).
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from types import MappingProxyType
from typing import Any, cast

import pytest
from mcp_servers.mdq.health_check import check_health
from mcp_servers.mdq.startup_config import StartupConfig
from shared.mcp_health_contract import (
    HEALTH_REASON_SERVER_UNAVAILABLE,
    parse_health_body,
)
from shared.mdq_schema import MDQ_CANONICAL_DDL, MDQ_CREATE_STATEMENTS
from shared.schema_fingerprint import assert_matches

pytestmark = pytest.mark.contract

DB_NAME = "mdq_fts_schema_test.sqlite"

# Each drifted variant is a constant so a failure shows which statement drifted. The canonical
# statements come from the shared module, not from a copy, so the fixtures apply the same text the
# identity is computed from.
PLAIN_TABLE_FTS = """
CREATE TABLE IF NOT EXISTS chunks_fts (
    rowid INTEGER PRIMARY KEY,
    normalized_content TEXT,
    source_path TEXT,
    heading TEXT,
    heading_path TEXT,
    content_hash TEXT,
    content TEXT,
    chunks_fts TEXT
)
"""

TOKENIZER_DRIFT = """
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    normalized_content,
    source_path,
    heading,
    heading_path,
    content_hash,
    content,
    tokenize='porter'
)
"""

COLUMN_ORDER_DRIFT = """
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    source_path,
    normalized_content,
    heading,
    heading_path,
    content_hash,
    content
)
"""

COLUMN_COUNT_DRIFT = """
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    normalized_content,
    source_path,
    heading,
    heading_path,
    content_hash,
    content,
    extra_column
)
"""

OPTION_DRIFT = """
CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
    normalized_content,
    source_path,
    heading,
    heading_path,
    content_hash,
    content,
    content=chunks
)
"""

# The trigger keeps the canonical name and changes only the body: the case a name-only comparison
# cannot detect.
NOOP_INSERT_TRIGGER = """
CREATE TRIGGER IF NOT EXISTS chunks_ai AFTER INSERT ON chunks
BEGIN
    SELECT 1;
END
"""


def _statements(marker: str, drifted: str) -> tuple[str, ...]:
    """The canonical statements with the statement defined by `marker` replaced by `drifted`.

    The replacement is by definition marker rather than by position, so a case cannot land on the wrong
    statement if the canonical tuple is reordered.
    """
    replaced = [
        drifted if marker in statement else statement
        for statement in MDQ_CREATE_STATEMENTS
    ]
    if drifted not in replaced:
        raise AssertionError(f"no canonical statement defines {marker!r}")
    return tuple(replaced)


def _store(tmp_path: Path, statements: tuple[str, ...]) -> str:
    """Apply the statements to a test database and return its path.

    `check_health()` opens its own connection from `startup.db_path` and requires the file to be present,
    so readiness cannot be reached through an in-memory connection: the store is the fixture's own file
    under `tmp_path`.
    """
    path = str(tmp_path / DB_NAME)
    conn = sqlite3.connect(path)
    try:
        for statement in statements:
            conn.execute(statement)
        conn.commit()
    finally:
        conn.close()
    return path


def _health_body(tmp_path: Path, db_path: str) -> dict[str, Any]:
    """The readiness body for the store at `db_path`, read through `check_health()`."""
    startup = StartupConfig(
        values=MappingProxyType({"allowed_dirs": [str(tmp_path)]}),
        db_path=db_path,
        auth_token="test-token",
    )
    return cast("dict[str, Any]", json.loads(cast("bytes", check_health(startup).body)))


def _probe(tmp_path: Path, marker: str, drifted: str) -> tuple[dict[str, Any], str]:
    """The readiness body for the drifted store and the message that names the differing object.

    Raises AssertionError when the comparison accepts the drifted definition, which is the name-only
    behavior this file pins as refused.
    """
    path = _store(tmp_path, _statements(marker, drifted))
    body = _health_body(tmp_path, path)

    conn = sqlite3.connect(path)
    try:
        assert_matches(conn, MDQ_CANONICAL_DDL, label="mdq.sqlite")
    except RuntimeError as error:
        return body, str(error)
    finally:
        conn.close()
    raise AssertionError(f"the comparison accepted the drift for {marker!r}")


class TestDefinitionDriftRefusesReadiness:
    """AC-1: readiness cannot pass on a shape the name-only comparison accepted (REQ-001)."""

    def test_canonical_apply_is_the_control_that_passes(self, tmp_path: Path) -> None:
        """The same fixture without a drift is ready, so each refusal is the drift alone."""
        body = _health_body(tmp_path, _store(tmp_path, MDQ_CREATE_STATEMENTS))
        assert parse_health_body(body).ready is True
        assert body["dependencies"] == {}

    def test_plain_table_named_chunks_fts_is_refused(self, tmp_path: Path) -> None:
        """The name matches the canonical entry while the shape is a plain table (AC-1)."""
        body, message = _probe(tmp_path, "EXISTS chunks_fts", PLAIN_TABLE_FTS)
        assert parse_health_body(body).ready is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert message.startswith("mdq.sqlite.chunks_fts:")

    def test_tokenizer_drift_is_refused(self, tmp_path: Path) -> None:
        """A tokenizer option is part of the definition text, not part of the name."""
        body, message = _probe(tmp_path, "EXISTS chunks_fts", TOKENIZER_DRIFT)
        assert parse_health_body(body).ready is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert message.startswith("mdq.sqlite.chunks_fts:")

    def test_column_order_drift_is_refused(self, tmp_path: Path) -> None:
        """The same columns in a different order are a different definition."""
        body, message = _probe(tmp_path, "EXISTS chunks_fts", COLUMN_ORDER_DRIFT)
        assert parse_health_body(body).ready is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert message.startswith("mdq.sqlite.chunks_fts:")

    def test_column_count_drift_is_refused(self, tmp_path: Path) -> None:
        """An extra column is a different definition even though the table name matches."""
        body, message = _probe(tmp_path, "EXISTS chunks_fts", COLUMN_COUNT_DRIFT)
        assert parse_health_body(body).ready is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert message.startswith("mdq.sqlite.chunks_fts:")

    def test_option_drift_is_refused(self, tmp_path: Path) -> None:
        """An external-content declaration is a definition option, not a name difference."""
        body, message = _probe(tmp_path, "EXISTS chunks_fts", OPTION_DRIFT)
        assert parse_health_body(body).ready is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert message.startswith("mdq.sqlite.chunks_fts:")

    def test_noop_trigger_body_is_refused(self, tmp_path: Path) -> None:
        """The trigger names stay and only the body differs, the case names cannot show (AC-2)."""
        body, message = _probe(tmp_path, "EXISTS chunks_ai", NOOP_INSERT_TRIGGER)
        assert parse_health_body(body).ready is False
        assert body["dependencies"]["db_schema"] == HEALTH_REASON_SERVER_UNAVAILABLE
        assert message.startswith("mdq.sqlite.chunks:")
