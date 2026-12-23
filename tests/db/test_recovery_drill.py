"""tests/db/test_recovery_drill.py — Recovery drill harness tests (all three domains).

Exercises scripts/db/recovery_drill.py against sandboxed file-based fixtures for
rag, session, and workflow (row 11 drill tooling, REQ-007): artifact
emission, measurement fields, per-domain verification, live-database immutability,
the all-domain sweep, and the audited-failure path. No production DB or archive
paths are opened; every fixture lives under tmp_path.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from unittest.mock import patch

import pytest
from db.config import DbConfig
from db.models import RagConsistencyReport
from db.recovery import _REQUIRED_TABLE_BY_DOMAIN
from db.recovery_drill import DOMAINS, run_drill
from db.schema_sql import (
    build_rag_schema_sql,
    build_session_schema_sql,
    build_workflow_schema_sql,
)

from tests.agent._config_test_defaults import MIN_MAINTENANCE_CONFIG

# Per-domain fixtures. rag/session/workflow canonical DDL ships vec0 virtual
# tables that require the external sqlite-vec extension. The drill's fingerprint
# gate (REQ-003/REQ-004) compares virtual tables by name only (UNK-01), so when
# the extension is unavailable the fixtures derive from the production DDL SSOT
# (`build_rag_schema_sql` / `build_session_schema_sql` / `build_workflow_schema_sql`)
# with each vec0 statement replaced by a plain-table stand-in of the same name:
# the shape gate and the fail-closed logical layer both see a structurally
# canonical copy, and the healthy sweep stays green without the extension. When
# the extension loads, the canonical DDL is used verbatim.
""  #: Concrete embedding dimension for fixtures. Must match get_embedding_dims()
#: (Qwen3, 1024) so the rag dimension probe passes on a populated fixture.
EMBED_DIMS = 1024

_VEC0_PLAIN_SUBSTITUTES: dict[str, str] = {
    "chunks_vec": "CREATE TABLE chunks_vec (chunk_id INTEGER PRIMARY KEY, embedding BLOB)",
    # Canonical Vector stand-in. The shape gate compares a vec0 table by name only, so the
    # stand-in keeps the DDL's name and a plain BLOB column is enough for the fixture.
    "episodic_events_vec": (
        "CREATE TABLE episodic_events_vec (event_id TEXT PRIMARY KEY, embedding BLOB)"
    ),
}

_VEC0_STMT_RE = re.compile(
    r"CREATE VIRTUAL TABLE IF NOT EXISTS (\w+) USING vec0\(.*?\n    \)",
    re.DOTALL,
)


def _fallback_from_canonical(ddl: str) -> str:
    """Canonical DDL with each vec0 virtual table replaced by a plain-table
    stand-in. The fingerprint compares virtual tables by name only (UNK-01), so
    the stand-ins satisfy the shape gate without the sqlite-vec extension."""

    def sub(m: re.Match[str]) -> str:
        name = m.group(1)
        if name not in _VEC0_PLAIN_SUBSTITUTES:
            raise AssertionError(f"no plain stand-in defined for vec0 table {name!r}")
        return _VEC0_PLAIN_SUBSTITUTES[name]

    return _VEC0_STMT_RE.sub(sub, ddl)


_RAG_DDL = _fallback_from_canonical(build_rag_schema_sql(EMBED_DIMS))

_SESSION_FALLBACK_DDL = _fallback_from_canonical(build_session_schema_sql(EMBED_DIMS))


def _has_vec_extension() -> bool:
    """True when the sqlite-vec extension loads in this environment."""
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE VIRTUAL TABLE t USING vec0(a INTEGER)")
        return True
    except sqlite3.Error:
        return False
    finally:
        conn.close()


#: Whether this environment can create vec0 virtual tables. Drives whether the
#: rag/session fixtures use the production DDL SSOT or the plain-table fallback.
_VEC_AVAILABLE = _has_vec_extension()


def _build_rag(path: Path, *, prod: bool = False) -> None:
    conn = _connect(path)
    try:
        if prod:
            conn.executescript(build_rag_schema_sql(EMBED_DIMS))
        else:
            conn.executescript(_RAG_DDL)
        conn.commit()
    finally:
        conn.close()


def _build_session(path: Path, *, prod: bool = False) -> None:
    conn = _connect(path)
    try:
        if prod:
            conn.executescript(build_session_schema_sql(EMBED_DIMS))
        else:
            conn.executescript(_SESSION_FALLBACK_DDL)
        conn.commit()
    finally:
        conn.close()


# Canonical workflow DDL (the fingerprint gate compares the restored
# copy against exactly this text).
_WORKFLOW_TABLES_DDL = build_workflow_schema_sql()

# Extra legacy tables (fingerprint-drift fixtures): seeded only in drift-fixture
# cases; the current schema creates neither, so they fail the shape gate.
_SCHEMA_MIGRATIONS_MARKER_DDL = """CREATE TABLE schema_migrations (
    id TEXT PRIMARY KEY,
    applied_at TEXT,
    from_version INTEGER,
    to_version INTEGER
)"""

_WORKFLOW_VERSION_MARKER_DDL = """CREATE TABLE workflow_schema_version (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL,
    applied_at TEXT NOT NULL
)"""

_COMMON_ARTIFACT_KEYS = {
    "domain",
    "archive_path",
    "archive_ts",
    "drill_ts",
    "drill_start_ts",
    "archive_ts_epoch",
    "restore_start_ts",
    "restore_end_ts",
    "rto_seconds",
    "backup_duration_seconds",
    "rpo_seconds",
    "integrity",
    "verification",
    "policy",
    "error",
}


# ── Fixtures ────────────────────────────────────────────────────────────────


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(str(path))


def _ddl_table_names(ddl: str) -> set[str]:
    """Table names a DDL text declares, virtual tables included."""
    return {
        match.group(1)
        for match in re.finditer(r"CREATE (?:VIRTUAL )?TABLE IF NOT EXISTS (\w+)", ddl)
    }


def _fixture_table_names(path: Path) -> set[str]:
    """Table names a built fixture declares."""
    conn = _connect(path)
    try:
        return {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    finally:
        conn.close()


def _build_workflow(path: Path, *, marker: str | None = None) -> None:
    conn = _connect(path)
    try:
        conn.executescript(_WORKFLOW_TABLES_DDL)
        if marker == "schema_migrations":
            conn.executescript(_SCHEMA_MIGRATIONS_MARKER_DDL)
        elif marker == "workflow_schema_version":
            conn.executescript(_WORKFLOW_VERSION_MARKER_DDL)
        conn.commit()
    finally:
        conn.close()


@pytest.fixture()
def _domain_dbs(tmp_path: Path) -> dict[str, Path]:
    """Build the three healthy domain DBs under tmp_path; return {domain: path}."""
    paths = {domain: tmp_path / f"{domain}.sqlite" for domain in DOMAINS}
    _build_rag(paths["rag"], prod=_VEC_AVAILABLE)
    _build_session(paths["session"], prod=_VEC_AVAILABLE)
    _build_workflow(paths["workflow"])
    return paths


def _config(paths: dict[str, Path]) -> DbConfig:
    return DbConfig(
        rag_db_path=str(paths["rag"]),
        session_db_path=str(paths["session"]),
        workflow_db_path=str(paths["workflow"]),
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_artifacts(drill_dir: Path) -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(drill_dir.glob("*.json"))]


def _write_cli_config(config_dir: Path, paths: dict[str, Path]) -> None:
    """Write a sandboxed agent.toml pointing every DB path inside *config_dir*."""
    (config_dir / "agent.toml").write_text(
        f'rag_db_path = "{config_dir / "rag.sqlite"}"\n'
        f'session_db_path = "{config_dir / "session.sqlite"}"\n'
        f'workflow_db_path = "{paths["workflow"]}"\n'
        f'sqlite_vec_so = "{config_dir / "vec0.so"}"\n'
        "sqlite_timeout = 30\n"
        "sqlite_busy_timeout_ms = 30000\n",
        encoding="utf-8",
    )


def _run_cli(config_dir: Path, *args: str) -> subprocess.CompletedProcess:
    """Run the recovery drill CLI as a subprocess with a sandboxed env."""
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    env = {
        **os.environ,
        "PYTHONPATH": str(scripts),
        "LLMAGENT_CONFIG_DIR": str(config_dir),
    }
    return subprocess.run(  # nosec B603 — fixed argv list, no shell
        [sys.executable, "-m", "db.recovery_drill", *args],
        cwd=str(scripts),
        env=env,
        capture_output=True,
        text=True,
    )


# ── Healthy sweep ────────────────────────────────────────────────────────────


def test_all_domains_drill_passes_and_live_dbs_untouched(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    paths = _domain_dbs
    before = {domain: _sha256(path) for domain, path in paths.items()}
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    ok = run_drill(cfg, MIN_MAINTENANCE_CONFIG, "all", str(archive), str(drill))
    assert ok is True
    after = {domain: _sha256(path) for domain, path in paths.items()}
    assert before == after  # the harness never rewrites a live database
    # The `_restored` working copy is unlinked after the artifact persists;
    # only the JSON artifacts survive in the drill directory.
    assert list(drill.glob("*_restored*")) == []
    assert _load_artifacts(drill)


def test_same_second_repeat_drills_produce_distinct_artifacts(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    """Two drills of one domain forced into the same second must coexist:
    distinct archive, artifact JSON, and no leftover `_restored` copy."""
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    fixed_ts = "20261116_000000"
    with (
        patch("db.recovery_drill.format_timestamp", return_value=fixed_ts),
        patch("db.rotation.format_timestamp", return_value=fixed_ts),
    ):
        assert (
            run_drill(cfg, MIN_MAINTENANCE_CONFIG, "workflow", str(archive), str(drill))
            is True
        )
        assert (
            run_drill(cfg, MIN_MAINTENANCE_CONFIG, "workflow", str(archive), str(drill))
            is True
        )

    names = sorted(p.name for p in drill.glob("*.json"))
    assert len(names) == 2 and len(set(names)) == 2  # no overwrite of the first run
    assert f"workflow_{fixed_ts}.json" in names
    assert f"workflow_{fixed_ts}_2.json" in names
    assert _load_artifacts(drill)
    assert list(drill.glob("*_restored*")) == []  # both working copies unlinked
    archives = sorted(p.name for p in archive.glob(f"workflow_{fixed_ts}*"))
    assert len(archives) == 2  # the two recovery points coexist as well


def test_each_domain_artifact_carries_schema_fields(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    run_drill(cfg, MIN_MAINTENANCE_CONFIG, "all", str(archive), str(drill))

    artifacts = {art["domain"]: art for art in _load_artifacts(drill)}
    assert [art["domain"] for art in _load_artifacts(drill)] == sorted(DOMAINS)
    assert set(artifacts) == set(DOMAINS)
    for domain, art in artifacts.items():
        assert _COMMON_ARTIFACT_KEYS <= set(art)
        assert art["domain"] == domain
        assert (
            art["policy"] == "recreate"
        )  # current-schema-only: no migrate policy (compatrm001)
        assert art["integrity"] is True
        assert art["backup_duration_seconds"] >= 0
        assert art["rto_seconds"] > 0  # monotonic clock measured a restore
        assert (
            art["rpo_seconds"] >= 0
        )  # recovery-point age, non-negative by construction
        # Epoch anchors are monotonic: drill start -> archive -> restore start.
        assert art["restore_start_ts"] >= art["archive_ts_epoch"]
        assert art["archive_ts_epoch"] >= art["drill_start_ts"]
        # rto_seconds is the rounded restore span; the raw span matches within rounding.
        assert (
            abs(art["rto_seconds"] - (art["restore_end_ts"] - art["restore_start_ts"]))
            <= 1e-3
        )
        assert art["archive_path"] is not None
        assert art["archive_ts"] is not None
        assert art["drill_ts"] is not None
        assert "ledger" not in art  # no ledger fields after the cutover


def test_verify_per_domain_reports_expected_verdicts(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    run_drill(cfg, MIN_MAINTENANCE_CONFIG, "all", str(archive), str(drill))
    artifacts = {art["domain"]: art for art in _load_artifacts(drill)}
    assert artifacts["rag"]["verification"] == {
        "integrity": True,
        "required_table_rag": True,
        "rag_consistency": True,
        "schema_matches": True,
    }
    assert artifacts["session"]["verification"] == {
        "integrity": True,
        "required_table_session": True,
        "session_consistent": True,
        "schema_matches": True,
    }
    assert artifacts["workflow"]["verification"] == {
        "integrity": True,
        "tasks_table": True,
        "schema_matches": True,
    }
    assert "eventbus" not in artifacts


# ── Canonical session shape ────────────────────────────────────────────────────


def test_session_fixture_covers_the_names_the_identity_check_requires(
    tmp_path: Path,
) -> None:
    """The session fixture is the shape the session DDL declares, and every table the
    domain-identity check requires for the session domain is one of those names, so the fixture
    covers the canonical shape without this file naming a table of its own."""
    path = tmp_path / "session.sqlite"
    _build_session(path)
    declared = _ddl_table_names(build_session_schema_sql(EMBED_DIMS))
    assert declared <= _fixture_table_names(path)
    assert set(_REQUIRED_TABLE_BY_DOMAIN["session"]) <= declared


@pytest.mark.parametrize("required_table", _REQUIRED_TABLE_BY_DOMAIN["session"])
def test_session_backup_missing_a_required_table_is_refused_before_activation(
    tmp_path: Path, required_table: str
) -> None:
    """A session backup whose sqlite_master lacks one of the names the domain-identity check
    requires is refused at the archive verification stage, before any copy is put in place, and
    the domain artifact is still written."""
    paths = {domain: tmp_path / f"{domain}.sqlite" for domain in DOMAINS}
    _build_rag(paths["rag"])
    _build_session(paths["session"])
    _build_workflow(paths["workflow"])
    conn = _connect(paths["session"])
    try:
        conn.execute("DROP TABLE " + required_table)
        conn.commit()
    finally:
        conn.close()
    before = _sha256(paths["session"])
    drill_dir = tmp_path / "drills"
    ok = run_drill(
        _config(paths),
        MIN_MAINTENANCE_CONFIG,
        "session",
        str(tmp_path / "archive"),
        str(drill_dir),
    )
    assert ok is False
    (art,) = _load_artifacts(drill_dir)
    assert art["verification"] == {"archive_failed": False}
    assert f"missing required table '{required_table}'" in (art["error"] or "")
    assert _sha256(paths["session"]) == before  # live DB untouched


# ── Rag fail-closed logical layer (ragverify001 AC-004/AC-005) ──────────────


def test_rag_verified_fixture_passes_drill(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    """A fully verified rag database drills with rag_consistency True (healthy path)."""
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    assert (
        run_drill(cfg, MIN_MAINTENANCE_CONFIG, "rag", str(archive), str(drill)) is True
    )
    (art,) = _load_artifacts(drill)
    assert art["verification"]["rag_consistency"] is True


@pytest.mark.parametrize(
    "unverified_fields",
    [
        {"fk_unverified": True},
        {"embedding_unverified": True},
        {"schema_unverified": True},
        {"schema_mismatch": True},
        {"unverified_url_probes": ("chunk_url_counts",)},
    ],
    ids=[
        "fk_unverified",
        "embedding_unverified",
        "schema_unverified",
        "schema_mismatch",
        "url_probe_unverified",
    ],
)
def test_rag_unverified_probe_fails_drill(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
    unverified_fields: dict[str, object],
) -> None:
    """An unverified or drifted probe records rag_consistency False and fails the domain.

    Report injection (not fixture breakage): the drill must fail on the report
    contract alone, mirroring a probe error or unavailable sqlite-vec.
    """
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    unverified = RagConsistencyReport(
        chunks=1,
        fts=1,
        vec=1,
        orphan_vec_count=0,
        fts_gap=0,
        fts_orphan_count=0,
        read_smoke_test_ok=True,
        **unverified_fields,  # type: ignore[arg-type] — kwargs are RagConsistencyReport fields
    )
    with (
        patch(
            "db.recovery_verification.check_rag_consistency", return_value=unverified
        ),
    ):
        assert (
            run_drill(cfg, MIN_MAINTENANCE_CONFIG, "rag", str(archive), str(drill))
            is False
        )
    (art,) = _load_artifacts(drill)
    assert art["verification"]["rag_consistency"] is False


def test_rag_broken_fts_fixture_fails_drill(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    """A real rag fixture with core tables present but a broken FTS relationship
    must surface as rag_consistency False: the drill does not report a clean pass
    for an unusable restored copy."""
    paths = _domain_dbs
    conn = _connect(paths["rag"])
    try:
        conn.execute(
            "INSERT INTO documents (url, lang, fetched_at) "
            "VALUES ('https://example.com/1', 'ja', '2026-01-01T00:00:00Z')"
        )
        cur = conn.execute(
            "INSERT INTO chunks (doc_id, chunk_index, content) "
            "VALUES (1, 0, 'broken fts row')"
        )
        chunk_id = cur.lastrowid
        conn.execute(
            "INSERT INTO chunks_vec (chunk_id, embedding) VALUES (?, ?)",
            (chunk_id, bytes(1024 * 4)),
        )
        # Simulate a broken trigger: remove the FTS entry without touching chunks.
        conn.execute(
            "INSERT INTO chunks_fts (chunks_fts, rowid, content) VALUES ('delete', ?, ?)",
            (chunk_id, "broken fts row"),
        )
        conn.commit()
    finally:
        conn.close()

    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    assert (
        run_drill(cfg, MIN_MAINTENANCE_CONFIG, "rag", str(archive), str(drill)) is False
    )
    (art,) = _load_artifacts(drill)
    assert art["verification"]["rag_consistency"] is False
    # The core table is present: the failure is the consistency layer, not identity.
    assert art["verification"]["required_table_rag"] is True


# ── Negative fixtures: one per damage class (AC-002) ─────────────────────────
# Each starts from a healthy, seeded fixture and deletes exactly one element, so a
# failing drill is provably caused by the damage and not the fixture. The damage is
# detectable through row-count / referential mismatches, which hold whether or not
# the sqlite-vec extension is present (the vec tables are exercised via their row
# counts here); a loadable copy is what gates these tests.
_EMBED_1024 = bytes(1024 * 4)  # float32 embedding, matches get_embedding_dims()


def _seed_healthy_rag(path: Path) -> int:
    """Insert one document/chunk/vector into an already-built rag fixture.

    Returns the new chunk_id. The fts5 trigger populates chunks_fts, so the seeded
    copy is consistent (chunks == vec == fts == 1).
    """
    conn = _connect(path)
    try:
        doc = conn.execute(
            "INSERT INTO documents (url, lang, fetched_at) "
            "VALUES ('https://example.com/a', 'ja', '2026-01-01T00:00:00Z')"
        ).lastrowid
        cur = conn.execute(
            "INSERT INTO chunks (doc_id, chunk_index, content, normalized_content) "
            "VALUES (?, 0, ?, ?)",
            (doc, "sample rag content", "sample rag content"),
        )
        chunk_id = cur.lastrowid
        assert chunk_id is not None
        conn.execute(
            "INSERT INTO chunks_vec (chunk_id, embedding) VALUES (?, ?)",
            (chunk_id, _EMBED_1024),
        )
        conn.commit()
    finally:
        conn.close()
    return chunk_id


def _seed_healthy_session(path: Path) -> None:
    """Insert one session/message into an already-built session fixture."""
    conn = _connect(path)
    try:
        sid = conn.execute(
            "INSERT INTO sessions (created_at) VALUES ('2026-01-01T00:00:00Z')"
        ).lastrowid
        conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at) "
            "VALUES (?, 'user', 'hi', '2026-01-01T00:00:00Z')",
            (sid,),
        )
        conn.commit()
    finally:
        conn.close()


def _drill_one(
    domain: str, paths: dict[str, Path], tmp_path: Path
) -> tuple[bool, dict]:
    """Drill a single domain and return (passed, artifact)."""
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    ok = run_drill(cfg, MIN_MAINTENANCE_CONFIG, domain, str(archive), str(drill))
    (art,) = _load_artifacts(drill)
    return ok, art


def test_rag_fts_gap_fails_drill_with_integrity_ok(_domain_dbs, tmp_path):
    """A chunk with no FTS entry (fts_gap) fails the rag drill while integrity holds."""
    chunk_id = _seed_healthy_rag(_domain_dbs["rag"])
    conn = _connect(_domain_dbs["rag"])
    try:
        # Remove the FTS entry for the chunk without touching the chunk row.
        conn.execute(
            "INSERT INTO chunks_fts (chunks_fts, rowid, content) "
            "VALUES ('delete', ?, ?)",
            (chunk_id, "sample rag content"),
        )
        conn.commit()
    finally:
        conn.close()
    ok, art = _drill_one("rag", _domain_dbs, tmp_path)
    assert ok is False
    assert art["integrity"] is True
    assert art["verification"]["rag_consistency"] is False
    assert art["verification"]["required_table_rag"] is True


def test_rag_missing_vec_fails_drill_with_integrity_ok(_domain_dbs, tmp_path):
    """A chunk with no vector row (vec < chunks) fails the rag drill; integrity holds."""
    _seed_healthy_rag(_domain_dbs["rag"])
    conn = _connect(_domain_dbs["rag"])
    try:
        conn.execute("DELETE FROM chunks_vec WHERE chunk_id = 1")
        conn.commit()
    finally:
        conn.close()
    ok, art = _drill_one("rag", _domain_dbs, tmp_path)
    assert ok is False
    assert art["integrity"] is True
    assert art["verification"]["rag_consistency"] is False


def test_session_orphaned_message_fails_drill_with_integrity_ok(_domain_dbs, tmp_path):
    """A message referencing a deleted session fails the session drill; integrity holds."""
    _seed_healthy_session(_domain_dbs["session"])
    conn = _connect(_domain_dbs["session"])
    try:
        conn.execute("DELETE FROM sessions")
        conn.commit()
    finally:
        conn.close()
    ok, art = _drill_one("session", _domain_dbs, tmp_path)
    assert ok is False
    assert art["integrity"] is True
    assert art["verification"]["session_consistent"] is False


def test_session_orphaned_relation_fails_drill_with_integrity_ok(_domain_dbs, tmp_path):
    """A canonical relation referencing a deleted event fails the session drill; integrity holds.

    The retired memory link group is the same shape: an orphan row that does not resolve to its
    parent is a finding, so the case keeps the finding-by-orphan pattern on the canonical group.
    """
    _seed_healthy_session(_domain_dbs["session"])
    conn = _connect(_domain_dbs["session"])
    try:
        conn.execute(
            "INSERT INTO episodic_events (event_id, event_type, content) "
            "VALUES ('e1', 'failure', 'the cache lookup failed')"
        )
        conn.execute(
            "INSERT INTO episodic_relations (source_event_id, target_event_id, relation_type) "
            "VALUES ('e1', 'e1', 'duplicate_of')"
        )
        conn.execute("DELETE FROM episodic_events WHERE event_id = 'e1'")
        conn.commit()
    finally:
        conn.close()
    ok, art = _drill_one("session", _domain_dbs, tmp_path)
    assert ok is False
    assert art["integrity"] is True
    assert art["verification"]["session_consistent"] is False


# ── Audited failure ──────────────────────────────────────────────────────────


def test_extra_legacy_table_is_a_fingerprint_finding(tmp_path: Path) -> None:
    # A domain database carrying an extra legacy marker table fails the restored
    # copy's fingerprint against the canonical schema (REQ-003/REQ-004): the
    # drill fails with the archive-and-recreate refusal, yet still writes an
    # artifact for every domain and leaves the live DB untouched.
    paths = {domain: tmp_path / f"{domain}.sqlite" for domain in DOMAINS}
    _build_rag(paths["rag"])
    _build_session(paths["session"])
    _build_workflow(paths["workflow"], marker="schema_migrations")
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    before_wf = _sha256(paths["workflow"])
    ok = run_drill(cfg, MIN_MAINTENANCE_CONFIG, "all", str(archive), str(drill))
    assert ok is False
    artifacts = {art["domain"]: art for art in _load_artifacts(drill)}
    assert set(artifacts) == set(DOMAINS)  # every artifact still written
    assert artifacts["workflow"]["verification"].get("schema_matches") is False
    assert "unexpected table 'schema_migrations'" in (
        artifacts["workflow"]["error"] or ""
    )
    assert all(
        art["verification"].get("schema_matches") is True
        for domain, art in artifacts.items()
        if domain != "workflow"
    )
    assert archive.exists()  # used the drill archive dir, not /opt/llm
    assert _sha256(paths["workflow"]) == before_wf  # live DB untouched


# ── CLI (subprocess) ─────────────────────────────────────────────────────────


def test_cli_exits_zero_on_success(
    _domain_dbs: dict[str, Path], tmp_path: Path
) -> None:
    paths = _domain_dbs
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    _write_cli_config(config_dir, paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    result = _run_cli(
        config_dir,
        "--domain",
        "workflow",
        "--archive-dir",
        str(archive),
        "--drill-dir",
        str(drill),
    )
    assert result.returncode == 0, result.stderr
    assert _load_artifacts(drill)  # the CLI process wrote its own artifact


def test_cli_exits_nonzero_on_failure(tmp_path: Path) -> None:
    paths = {domain: tmp_path / f"{domain}.sqlite" for domain in DOMAINS}
    _build_rag(paths["rag"])
    _build_session(paths["session"])
    _build_workflow(paths["workflow"], marker="workflow_schema_version")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    _write_cli_config(config_dir, paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    result = _run_cli(
        config_dir,
        "--domain",
        "workflow",
        "--archive-dir",
        str(archive),
        "--drill-dir",
        str(drill),
    )
    assert result.returncode == 1, result.stderr
    artifacts = _load_artifacts(drill)
    assert artifacts and artifacts[0]["verification"].get("schema_matches") is False
    assert "workflow_schema_version" in (artifacts[0]["error"] or "")


# ── Archive-stage failure continuation (dbreview009 AC-1) ────────────────────


def _patched_archiver(failing_domain: str, exc: Exception):
    """side_effect factory: raise only for *failing_domain*, delegate otherwise."""
    from db.rotation import archive_db_file as real_archiver

    def fake(live_path, archive_dir, *, target, maintenance):
        if target == failing_domain:
            raise exc
        return real_archiver(
            live_path, archive_dir, target=target, maintenance=maintenance
        )

    return fake


@pytest.mark.parametrize(
    ("failing_domain", "exc"),
    [
        (
            "rag",
            RuntimeError("archive verification failed for x: integrity check ..."),
        ),
        ("session", sqlite3.Error("disk I/O error")),
    ],
    ids=["runtime-error", "sqlite-error"],
)
def test_archive_stage_failure_persists_artifact_and_continues(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
    failing_domain: str,
    exc: Exception,
) -> None:
    """AC-1: an archive-stage RuntimeError/sqlite3.Error records the failing
    domain's artifact, keeps drilling the other domains, and fails the run."""
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    with (
        patch(
            "db.recovery_drill.archive_db_file",
            side_effect=_patched_archiver(failing_domain, exc),
        ),
    ):
        ok = run_drill(cfg, MIN_MAINTENANCE_CONFIG, "all", str(archive), str(drill))
    assert ok is False

    artifacts = {art["domain"]: art for art in _load_artifacts(drill)}
    assert set(artifacts) == set(DOMAINS)  # every domain persisted

    failed = artifacts[failing_domain]
    assert failed["verification"] == {"archive_failed": False}
    assert failed["error"] == str(exc)
    assert failed["integrity"] is None  # never reached the restore stage
    assert failed["archive_path"] is None

    for domain, art in artifacts.items():
        if domain == failing_domain:
            continue
        assert art["integrity"] is True  # the other domains drill normally
        assert art["verification"].get("schema_matches") is True


# ── RTO clock ordering (dbreview009 AC-2) ────────────────────────────────────


def test_restore_clock_starts_before_the_copy(
    _domain_dbs: dict[str, Path], tmp_path: Path
) -> None:
    """AC-2: restore_start_ts precedes the copy2 completion, so rto_seconds
    covers copy + verification. Deterministic: no sleeps, only a recorder."""
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    real_copy2 = shutil.copy2
    copy_end: float | None = None

    def recorder(src, dst):
        nonlocal copy_end
        real_copy2(src, dst)
        copy_end = time.time()

    with (
        patch("db.recovery_drill.shutil.copy2", side_effect=recorder),
    ):
        assert (
            run_drill(cfg, MIN_MAINTENANCE_CONFIG, "rag", str(archive), str(drill))
            is True
        )
    (art,) = _load_artifacts(drill)
    assert copy_end is not None
    assert art["restore_start_ts"] <= copy_end
    assert art["rto_seconds"] >= 0


# ── Status line via logger (dbreview009 AC-4) ────────────────────────────────


def test_status_line_is_logged_once_per_domain(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """AC-4: run_drill emits one INFO status line per drilled domain naming
    the domain and its PASS verdict (no print())."""
    paths = _domain_dbs
    cfg = _config(paths)
    archive = tmp_path / "archive"
    drill = tmp_path / "drills"
    with (
        caplog.at_level(logging.INFO, logger="db.recovery_drill"),
    ):
        assert (
            run_drill(cfg, MIN_MAINTENANCE_CONFIG, "all", str(archive), str(drill))
            is True
        )
    status_lines = [
        rec.getMessage()
        for rec in caplog.records
        if "[drill]" in rec.getMessage() and rec.levelno == logging.INFO
    ]
    assert len(status_lines) == len(DOMAINS)
    for domain in DOMAINS:
        assert any(f"{domain}: PASS" in line for line in status_lines)


# ── Vector-disabled schema mode (ADR-008 DD-09, DD-24) ───────────────────────


def _rebuild_session_disabled(path: Path) -> None:
    """Replace the session fixture with a database built from the disabled DDL."""
    path.unlink()
    conn = _connect(path)
    try:
        conn.executescript(build_session_schema_sql(EMBED_DIMS, vector_enabled=False))
        conn.commit()
    finally:
        conn.close()


def test_drill_passes_for_a_vector_disabled_session_database(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    import dataclasses

    paths = _domain_dbs
    _rebuild_session_disabled(paths["session"])
    cfg = dataclasses.replace(_config(paths), session_vector_enabled=False)
    drill = tmp_path / "drills"
    ok = run_drill(
        cfg, MIN_MAINTENANCE_CONFIG, "session", str(tmp_path / "archive"), str(drill)
    )
    assert ok is True
    artifact = _load_artifacts(drill)[0]
    assert artifact["verification"]["schema_matches"] is True


def test_drill_reports_a_schema_mismatch_for_the_other_mode(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    paths = _domain_dbs
    _rebuild_session_disabled(paths["session"])
    cfg = _config(paths)  # the default (enabled) mode against a disabled database
    drill = tmp_path / "drills"
    ok = run_drill(
        cfg, MIN_MAINTENANCE_CONFIG, "session", str(tmp_path / "archive"), str(drill)
    )
    assert ok is False
    artifact = _load_artifacts(drill)[0]
    assert artifact["verification"]["schema_matches"] is False


def test_verification_error_keeps_the_artifact_shape(
    _domain_dbs: dict[str, Path],
    tmp_path: Path,
) -> None:
    drill = tmp_path / "drills"
    with patch(
        "db.recovery_drill.run_integrity_check", side_effect=sqlite3.Error("boom")
    ):
        ok = run_drill(
            _config(_domain_dbs),
            MIN_MAINTENANCE_CONFIG,
            "rag",
            str(tmp_path / "archive"),
            str(drill),
        )
    assert ok is False
    (art,) = _load_artifacts(drill)
    assert art["verification"] == {
        "integrity": False,
        "restore_error": False,
        "schema_matches": True,
    }
