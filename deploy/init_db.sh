#!/bin/bash
# init_db.sh
# SQLite スキーマを初期化する。deploy.sh 実行後に一度だけ実行すること。
# 既存の DB がある場合は上書きされないため、再初期化には手動で DB ファイルを削除すること。
#
# 使用例:
#   bash deploy/init_db.sh

set -euo pipefail

# Production never installs the dev dependency group and never rewrites uv.lock.
UV_PROD_FLAGS=(--frozen --no-dev)

# Production paths. DEPLOY_SCRIPTS/DEPLOY_DB honor environment overrides so the
# sandboxed integration tests (tests/deploy/test_init_db_eventbus_schema.py) can run the
# real script without touching /opt/llm; production invocations set neither variable.
DEPLOY_SCRIPTS="${DEPLOY_SCRIPTS:-/opt/llm/scripts}"
DEPLOY_DB="${DEPLOY_DB:-/opt/llm/db}"
# Project and working directory of every Python step (`uv run --directory`).
DEPLOY_ROOT="$(realpath -m "${DEPLOY_ROOT:-/opt/llm}")"

echo "=== init_db.sh: DB 初期化開始 ==="

# ── create_schema.py 確認 ─────────────────────────────────────────────────────
if [ ! -f "${DEPLOY_SCRIPTS}/db/create_schema.py" ]; then
    echo "エラー: create_schema.py が見つかりません: ${DEPLOY_SCRIPTS}/db/create_schema.py"
    echo "先に deploy/deploy.sh を実行してください"
    exit 1
fi

# ── ディレクトリ作成 ──────────────────────────────────────────────────────────
mkdir -p "${DEPLOY_DB}"

# ── スキーマ初期化（rag + session + workflow）──────────────────────
echo "--- スキーマ初期化（rag + session + workflow）---"
(PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python "${DEPLOY_SCRIPTS}/db/create_schema.py")

# eventbus.sqlite is owned by the EventBus: this script creates and verifies it
# through eventbus.db_tools (see the EventBus step below the fingerprint gate); its
# path comes from the EventBus configuration file named by EVENTBUS_CONFIG_PATH
# (default /opt/llm/config/eventbus.toml). create_schema.py does not touch it.

# ── テーブル確認 ──────────────────────────────────────────────────────────────
echo "--- テーブル確認 ---"
sqlite3 "${DEPLOY_DB}/rag.sqlite" ".tables"
# 期待値: chunks  chunks_fts  chunks_vec  documents

sqlite3 "${DEPLOY_DB}/session.sqlite" ".tables"
# 期待値: messages  session_diagnostics  sessions  tool_results  episodic_events  episodic_events_fts  episodic_events_vec  episodic_relations
# (episodic_events_vec は session_vector_enabled = true のときのみ存在する)

# ── 指紋ゲート (REQ-003/REQ-004) ──────────────────────────────────────────────
# workflow.sqlite, rag.sqlite, session.sqlite must each match the canonical DDL
# shape exactly (shared.schema_fingerprint). Extra tables — including the legacy
# migration marker tables schema_migrations and workflow_schema_version — missing
# tables, and shape drift are all refused by the exact-match comparison, so the
# former marker-table query and the workflow table-name-only gate are subsumed.
# No migration or re-stamping is supported; the script performs no write, archive,
# or delete itself (fail-closed).
echo "--- 指紋検証 (workflow/rag/session) ---"
if ! (PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true \
    uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python - "${DEPLOY_DB}" <<'PY'
import sqlite3
import sys
from pathlib import Path

from db.config import build_db_config
from db.schema_sql import canonical_ddl
from shared.config_loader import ConfigLoader
from shared.schema_fingerprint import assert_matches

deploy_db = Path(sys.argv[1])
# The session fingerprint target follows the configured vector schema mode.
db_cfg = build_db_config(ConfigLoader().load("agent.toml"))
targets = {
    "workflow.sqlite": canonical_ddl("workflow"),
    "rag.sqlite": canonical_ddl("rag"),
    "session.sqlite": canonical_ddl(
        "session", vector_enabled=db_cfg.session_vector_enabled
    ),
}
failed = False
for name, ddl in sorted(targets.items()):
    path = deploy_db / name
    if not path.is_file():
        print(f"[gate] missing database: {path}", file=sys.stderr)
        failed = True
        continue
    conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        assert_matches(conn, ddl, label=name)
    except RuntimeError as exc:
        print(f"[gate] {exc}", file=sys.stderr)
        failed = True
    finally:
        conn.close()
sys.exit(1 if failed else 0)
PY
); then
    echo "[FATAL] Database schema does not match the current schema (workflow/rag/session)." >&2
    echo "Automatic migration and version stamping are not supported." >&2
    echo "If session.sqlite differs only by the missing index idx_messages_session, do not recreate it." >&2
    echo "Stop the services, run this statement, then re-run deploy/init_db.sh:" >&2
    echo "  sqlite3 ${DEPLOY_DB}/session.sqlite \"CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id, message_id);\"" >&2
    echo "Otherwise:" >&2
    echo "Stop the service, archive the existing database if required, remove or rename it, and create a new database using the current schema:" >&2
    echo "  1. Archive it with the rotation step (rotate_all_dbs)" >&2
    echo "  2. Remove or rename the reported database under ${DEPLOY_DB}" >&2
    echo "  3. Re-run deploy/init_db.sh" >&2
    exit 1
fi
echo "OK: workflow.sqlite, rag.sqlite, session.sqlite match the canonical schema fingerprint"

# ── eventbus.sqlite 作成・検証 (eventbus.db_tools) ──────────────────────────
# ensure creates the database when it is absent or fingerprint-validates a current
# one, and verify adds the integrity check and a read-only fingerprint of the final
# file. Neither migrates or repairs: a failing file is left for the operator.
echo "--- eventbus.sqlite 作成・検証 (eventbus.db_tools) ---"
if ! (PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true \
    uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python -m eventbus.db_tools ensure \
    && PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true \
    uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python -m eventbus.db_tools verify); then
    echo "[FATAL] eventbus.sqlite could not be created or does not match the canonical schema (see the eventbus.db_tools message above)." >&2
    echo "Automatic migration and version stamping are not supported." >&2
    echo "  1. Archive it with: python -m eventbus.db_tools rotate" >&2
    echo "     (on a shape mismatch it writes the archive copy but exits non-zero;" >&2
    echo "      keep the copy after PRAGMA integrity_check on it reports ok)" >&2
    echo "  2. Remove or rename the reported database at the configured db_path" >&2
    echo "  3. Re-run deploy/init_db.sh" >&2
    exit 1
fi
echo "OK: eventbus.sqlite exists and matches the canonical schema fingerprint"

# ── dedup store 初期化 (REQ-005/REQ-011) ─────────────────────────────────────
# The dedup store is created through the shared loader path (shared.mcp_dedup),
# never by raw DDL in this script (ADR-008 schema authority). Opening the store
# runs first-initialization in one sequence: identity row in store_meta,
# PRAGMA user_version (_USER_VERSION), and the .mcp_dedup_installed marker next to the DB
# file. Only `first_initialization` and `healthy` open; a pre-existing store in
# any other start state (legacy_or_unverified / schema_mismatch / lost / replaced)
# aborts the run. This script never mutates, archives, or deletes a database
# (fail-closed): the operator resolves those states manually with the store-API
# resolution procedure documented in docs/41_db/db_08_active_databases.md.
echo "--- dedup store 初期化 ---"
if ! (PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true \
    uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python - <<'PY'
import glob
import sqlite3
import sys
import tomllib
from pathlib import Path

from shared.config_loader import ConfigMissingError, ConfigParseError
from shared.mcp_dedup import DedupStoreError, open_dedup_store
from shared.mcp_dedup_config import load_dedup_section
from shared.mcp_dedup_schema import _INSTALL_MARKER_NAME, _USER_VERSION
from shared.runtime_paths import resolve_config_dir

# Every deployed *_mcp_server.toml must carry a valid [dedup] table; all ten
# sections are fingerprint-identical, so the store is initialized once through
# the first one after the whole set is validated (deployment-wide check).
config_dir = resolve_config_dir()
sections = []
try:
    for path in sorted(glob.glob(str(config_dir / "*_mcp_server.toml"))):
        name = Path(path).name
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        sections.append((name, load_dedup_section(data.get("dedup"), name)))
except (ConfigMissingError, ConfigParseError) as exc:
    print(f"[gate] dedup config validation failed: {exc}", file=sys.stderr)
    sys.exit(1)
if not sections:
    print(f"[gate] no [dedup] table found in any {config_dir}/*_mcp_server.toml", file=sys.stderr)
    sys.exit(1)
print(f"dedup config: validated {len(sections)} server [dedup] table(s)")
try:
    store = open_dedup_store(sections[0][1])
except DedupStoreError as exc:
    print(f"[gate] {exc}", file=sys.stderr)
    print(
        "Automatic migration and version stamping are not supported. Stop the"
        " service, archive the reported store, resolve it with the operator"
        " procedure in docs/41_db/db_08_active_databases.md, then re-run this"
        " script.",
        file=sys.stderr,
    )
    sys.exit(1)
try:
    path = Path(store.db_path)
    print(f"dedup store: state={store.start_state} path={path}")
    problems = []
    if not path.is_file():
        problems.append(f"store file missing: {path}")
    else:
        conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        try:
            user_version = int(conn.execute("PRAGMA user_version").fetchone()[0])
            has_identity = (
                conn.execute("SELECT 1 FROM store_meta LIMIT 1").fetchone() is not None
            )
        finally:
            conn.close()
        if user_version != _USER_VERSION:
            problems.append(
                f"PRAGMA user_version={user_version}, expected {_USER_VERSION}"
            )
        if not has_identity:
            problems.append("store_meta carries no identity row")
    if not (path.parent / _INSTALL_MARKER_NAME).is_file():
        problems.append(f"installation marker missing: {path.parent / _INSTALL_MARKER_NAME}")
    for problem in problems:
        print(f"[gate] dedup store verification failed: {problem}", file=sys.stderr)
    if problems:
        sys.exit(1)
    print(
        f"OK: dedup store verified (identity row, PRAGMA user_version={_USER_VERSION},"
        f" marker {_INSTALL_MARKER_NAME})"
    )
finally:
    store.close()
PY
); then
    echo "[FATAL] dedup store initialization failed (see the [gate] line above)." >&2
    echo "A pre-existing store in an unsafe start state must be resolved by the operator:" >&2
    echo "  docs/41_db/db_08_active_databases.md (archive-and-recreate, generation rollover)" >&2
    exit 1
fi

# ── Recovery drill hook (REQ-007) ────────────────────────────────────────────
# Default OFF. Only run the read-only drill when an operator opts in with
# RUN_RECOVERY_DRILL=1 (drill cadence is undecided until UNK-01 is resolved).
# Resolve the configured archive dir so the artifact path is accurate.
ARCHIVE_DIR="$(
  PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python - <<'PY' 2>/dev/null
from db.maintenance import DbMaintenanceConfig
from db.rotation import resolve_archive_dir
from shared.config_loader import ConfigLoader

# Entry boundary: this shell step owns config/agent.toml, so it loads it here and passes the
# typed configuration down; db/ functions receive typed objects and read no config file.
cfg = ConfigLoader().load("agent.toml")
print(resolve_archive_dir(DbMaintenanceConfig.from_mapping(cfg)))
PY
)"
[ -z "${ARCHIVE_DIR}" ] && ARCHIVE_DIR="/opt/llm/db/archive"
DRILLS_DIR="${ARCHIVE_DIR}/drills"

if [ "${RUN_RECOVERY_DRILL:-0}" = "1" ]; then
  echo "--- recovery drill (RUN_RECOVERY_DRILL=1) ---"
  if (PYTHONPATH="${DEPLOY_SCRIPTS}" UV_SYSTEM_CERTS=true uv run --directory "${DEPLOY_ROOT}" "${UV_PROD_FLAGS[@]}" python "${DEPLOY_SCRIPTS}/db/recovery_drill.py" --domain all); then
    echo "OK: recovery drill passed for all domains; artifacts in ${DRILLS_DIR}"
  else
    echo "[FATAL] recovery drill reported failures; artifacts in ${DRILLS_DIR}" >&2
    exit 1
  fi
else
  echo "Recovery drill: set RUN_RECOVERY_DRILL=1 to exercise recovery on these databases (artifacts: ${DRILLS_DIR})"
fi

echo "=== init_db.sh: 完了 ==="
echo ""
echo "次のステップ:"
echo "  bash deploy/setup_services.sh  # サブプロセス登録・起動"
