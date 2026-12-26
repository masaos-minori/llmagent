#!/bin/bash
# init_db.sh
# SQLite スキーマを初期化する。deploy.sh 実行後に一度だけ実行すること。
# 既存の DB がある場合は上書きされないため、再初期化には手動で DB ファイルを削除すること。
#
# 使用例:
#   bash deploy/init_db.sh

set -euo pipefail

# Production paths. DEPLOY_DB honors an environment override so the sandboxed
# integration tests (tests/deploy/test_init_db_eventbus_schema.py) can run the real
# script without touching /opt/llm; production invocations set no variable.
DEPLOY_DB="${DEPLOY_DB:-/opt/llm/db}"

# Python steps run through llmctl, a program name hard-linked to the module stub,
# so production needs no Python source tree. If it is missing, deploy first with
# deploy/deploy.sh. For development set LLMCTL_BIN=deploy/dev_ctl.sh to run the
# same modules from the source tree.
LLMCTL_BIN="${LLMCTL_BIN:-/opt/llm/bin/llmctl}"

# The compiled binaries cannot locate config/ and registry/ by themselves. Point the
# production binary at the deployed directories; a source run (dev_ctl.sh) keeps the
# checkout's own.
if [[ "${LLMCTL_BIN}" == "/opt/llm/bin/llmctl" ]]; then
    export LLMAGENT_CONFIG_DIR="${LLMAGENT_CONFIG_DIR:-/opt/llm/config}"
    export LLMAGENT_REGISTRY_DIR="${LLMAGENT_REGISTRY_DIR:-/opt/llm/registry}"
fi

run_ctl() {
    "${LLMCTL_BIN}" "$@"
}

echo "=== init_db.sh: DB 初期化開始 ==="

# ── llmctl 確認 ──────────────────────────────────────────────────────────────
if [ ! -x "${LLMCTL_BIN}" ]; then
    echo "エラー: llmctl が見つかりません: ${LLMCTL_BIN}"
    echo "先に bash deploy/deploy.sh を実行してください"
    exit 1
fi

# ── ディレクトリ作成 ──────────────────────────────────────────────────────────
mkdir -p "${DEPLOY_DB}"

# ── スキーマ初期化（rag + session + workflow）──────────────────────
echo "--- スキーマ初期化（rag + session + workflow）---"
(run_ctl db.create_schema)

# eventbus.sqlite is owned by the EventBus: this script creates and verifies it
# through eventbus.db_tools (see the EventBus step below the fingerprint gate); its
# path comes from the EventBus configuration file named by EVENTBUS_CONFIG_PATH
# (default /opt/llm/config/eventbus.toml). db.create_schema does not touch it.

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
if ! (run_ctl db.schema_gate agent "${DEPLOY_DB}"); then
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
if ! (run_ctl eventbus.db_tools ensure \
    && run_ctl eventbus.db_tools verify); then
    echo "[FATAL] eventbus.sqlite could not be created or does not match the canonical schema (see the eventbus.db_tools message above)." >&2
    echo "Automatic migration and version stamping are not supported." >&2
    echo "  1. Archive it with: llmctl eventbus.db_tools rotate" >&2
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
if ! (run_ctl shared.mcp_dedup_init); then
    echo "[FATAL] dedup store initialization failed (see the [gate] line above)." >&2
    echo "A pre-existing store in an unsafe start state must be resolved by the operator:" >&2
    echo "  docs/41_db/db_08_active_databases.md (archive-and-recreate, generation rollover)" >&2
    exit 1
fi

# ── Recovery drill hook (REQ-007) ────────────────────────────────────────────
# Default OFF. Only run the read-only drill when an operator opts in with
# RUN_RECOVERY_DRILL=1 (drill cadence is undecided until UNK-01 is resolved).
# Resolve the configured archive dir so the artifact path is accurate.
ARCHIVE_DIR="$(run_ctl db.archive_dir 2>/dev/null || true)"
[ -z "${ARCHIVE_DIR}" ] && ARCHIVE_DIR="/opt/llm/db/archive"
DRILLS_DIR="${ARCHIVE_DIR}/drills"

if [ "${RUN_RECOVERY_DRILL:-0}" = "1" ]; then
  echo "--- recovery drill (RUN_RECOVERY_DRILL=1) ---"
  if (run_ctl db.recovery_drill --domain all); then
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
