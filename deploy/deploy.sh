#!/bin/bash
# deploy.sh
# Python スクリプト・設定ファイル・SQL ファイルをデプロイ先にコピーする。
# 実行前提: リポジトリのルートディレクトリから実行すること。
#
# 使用例:
#   cd /path/to/repo
#   bash deploy/deploy.sh

set -euo pipefail

# Production never installs the dev dependency group and never rewrites uv.lock.
UV_PROD_FLAGS=(--frozen --no-dev)

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Workflow: existence + content validation (see docs/02_deployment.md §2.2)
# Mandatory-artifact existence check (source). Scoped to default.json only,
# not the config/workflows/ directory as a whole.
if [[ ! -f "${REPO_ROOT}/config/workflows/default.json" ]]; then
  echo "[FATAL] Missing required workflow definition: config/workflows/default.json" >&2
  echo "This agent requires a valid workflow definition and does not support workflow-disabled mode." >&2
  exit 1
fi

# Workflow: content validation (parseable JSON, required fields/stages/retry-policy)
if ! PYTHONPATH="${REPO_ROOT}/scripts" UV_SYSTEM_CERTS=true uv run --directory "${REPO_ROOT}" "${UV_PROD_FLAGS[@]}" python -m agent.workflow.validate \
     "${REPO_ROOT}/config/workflows/default.json"; then
  echo "[FATAL] Workflow definition failed validation; aborting deployment." >&2
  exit 1
fi

echo "Workflow definition:"
echo "Source   : config/workflows/default.json"
echo "Deployed : /opt/llm/config/workflows/default.json"
PYTHONPATH="${REPO_ROOT}/scripts" UV_SYSTEM_CERTS=true uv run --directory "${REPO_ROOT}" "${UV_PROD_FLAGS[@]}" python -m agent.workflow.validate \
  --print-metadata "${REPO_ROOT}/config/workflows/default.json"
SOURCE_SHA256=$(sha256sum "${REPO_ROOT}/config/workflows/default.json" | awk '{print $1}')
echo "SHA256 (source)   : ${SOURCE_SHA256}"

DEPLOY_SCRIPTS="/opt/llm/scripts"
DEPLOY_CONFIG="/opt/llm/config"
DEPLOY_DB="/opt/llm/db"
DEPLOY_LOGS="/opt/llm/logs"
DEPLOY_RAG_SRC="/opt/llm/rag-src"
DEPLOY_TESTS="/opt/llm/tests"
DEPLOY_DOCS="/opt/llm/docs"
DEPLOY_BACKUP="/opt/llm/backups/audit"

echo "=== deploy.sh: デプロイ開始 ==="
echo "リポジトリ: ${REPO_ROOT}"

# ── ディレクトリ作成 ──────────────────────────────────────────────────────────
echo "--- ディレクトリ作成 ---"
mkdir -p "${DEPLOY_SCRIPTS}"
mkdir -p "${DEPLOY_CONFIG}"
mkdir -p "${DEPLOY_DB}"
mkdir -p "${DEPLOY_LOGS}"
mkdir -p "${DEPLOY_RAG_SRC}/chunk"
mkdir -p "${DEPLOY_RAG_SRC}/registered"
mkdir -p /opt/llm/memory
mkdir -p "${DEPLOY_TESTS}"
mkdir -p "${DEPLOY_DOCS}"
mkdir -p /opt/llm/storage
mkdir -p /opt/llm/deadletter
mkdir -p "${DEPLOY_BACKUP}"
chmod 700 "${DEPLOY_BACKUP}"

# ── uv プロジェクト設定 ───────────────────────────────────────────────────────
echo "--- pyproject.toml / uv.lock → /opt/llm/ ---"
cp "${REPO_ROOT}/pyproject.toml" "/opt/llm/"
cp "${REPO_ROOT}/.python-version" "/opt/llm/"
cp "${REPO_ROOT}/uv.lock" "/opt/llm/"

# ── Python スクリプト (パッケージ構造ごと同期) ────────────────────────────────
echo "--- scripts/ → ${DEPLOY_SCRIPTS}/ ---"
rsync -av --delete \
  --exclude="__pycache__/" \
  --exclude="*.pyc" \
  --exclude="*.pyo" \
  "${REPO_ROOT}/scripts/" "${DEPLOY_SCRIPTS}/"

# ── レジトリ (機械可読レジトリ; バイナリは LLMAGENT_REGISTRY_DIR で参照) ─────
echo "--- registry/ → /opt/llm/registry/ ---"
mkdir -p /opt/llm/registry
rsync -av --delete "${REPO_ROOT}/registry/" "/opt/llm/registry/"

# ── バイナリ + 辞書配置 (NUITKA onefile) ──────────────────────────────────────
echo "--- binaries + dict → /opt/llm/ ---"
DEPLOY_BIN="/opt/llm/bin"
DEPLOY_DICT="/opt/llm/dict"
# build_binaries.sh が出力する onefile バイナリのあるディレクトリ。既定は同スクリプトの
# BIN_DIR(/opt/llm/bin)=ローカルビルド。リモートビルドは BUILD_OUTPUT_DIR で指定 (例:
# BUILD_OUTPUT_DIR=/srv/build/bin deploy/deploy.sh)。
BUILD_OUTPUT_DIR="${BUILD_OUTPUT_DIR:-/opt/llm/bin}"
mkdir -p "${DEPLOY_BIN}"
mkdir -p "${DEPLOY_DICT}"
# 配置する11本 (エージェント本体 + MCP サーバー10)。build_binaries.sh の ENTRIES の出力名と一致。
BINARY_NAMES=(
  agent mcp_shell mcp_git mcp_web_search mcp_file_delete
  mcp_file_write mcp_file_read mcp_github mcp_cicd mcp_rag_pipeline mcp_mdq
)
for b in "${BINARY_NAMES[@]}"; do
  src="${BUILD_OUTPUT_DIR}/${b}"
  if [[ ! -f "${src}" ]]; then
    echo "[FATAL] Binary not found: ${src} (BUILD_OUTPUT_DIR をビルド出力先に指定)." >&2
    exit 1
  fi
done
chmod 0755 "${DEPLOY_BIN}"
# ビルド出力先が配置先と別のときだけ、全件検証後に入れ替える (入れ替え前の一式は
# ${DEPLOY_BIN}.prev に残る)。ローカルビルド (同一ディレクトリ) では入れ替え不要。
if [[ "$(realpath "${BUILD_OUTPUT_DIR}")" != "$(realpath "${DEPLOY_BIN}")" ]]; then
  python3 "${REPO_ROOT}/tools/manage_binaries.py" swap \
    --stage-dir "${BUILD_OUTPUT_DIR}" --bin-dir "${DEPLOY_BIN}" \
    --names "${BINARY_NAMES[*]}"
fi
for b in "${BINARY_NAMES[@]}"; do
  chmod 0755 "${DEPLOY_BIN}/${b}"
done
# バイナリの鮮度: ビルド元 commit から今回の配備 revision までに、そのバイナリが埋め込む
# ソースが変わっていないか確認する。既定は警告のみ (整合性エラーは失敗)。
# DEPLOY_STRICT_BINARIES=1 で stale / unknown も失敗にする。結果は配備完了後に反映する。
STRICT_ARGS=()
if [[ "${DEPLOY_STRICT_BINARIES:-0}" == "1" ]]; then
  STRICT_ARGS=(--strict)
fi
echo "--- binary freshness ---"
FRESHNESS_RC=0
python3 "${REPO_ROOT}/tools/manage_binaries.py" check \
  --bin-dir "${DEPLOY_BIN}" --rev auto --repo "${REPO_ROOT}" \
  "${STRICT_ARGS[@]+"${STRICT_ARGS[@]}"}" || FRESHNESS_RC=$?
# Sudachi 辞書(~217MB, プラン通り外部配置)。明示ソース > build 出力 > 通常 venv パス。
dict_src=""
if [[ -n "${SUDACHI_DICT_SOURCE:-}" && -f "${SUDACHI_DICT_SOURCE}" ]]; then
  dict_src="${SUDACHI_DICT_SOURCE}"
elif [[ -f "${BUILD_OUTPUT_DIR}/system.dic" ]]; then
  dict_src="${BUILD_OUTPUT_DIR}/system.dic"
else
  cand="$( { find /opt/llm/venv "${REPO_ROOT}/.venv" -path "*sudachidict_core/resources/system.dic" 2>/dev/null || true; } | head -n1 )"
  [[ -n "${cand}" ]] && dict_src="${cand}"
fi
if [[ -n "${dict_src}" ]]; then
  cp "${dict_src}" "${DEPLOY_DICT}/system.dic"
  chmod 0644 "${DEPLOY_DICT}/system.dic"
  echo "Dictionary : ${DEPLOY_DICT}/system.dic  (source: ${dict_src})"
else
  echo "[WARN] Sudachi dictionary not found; created empty ${DEPLOY_DICT}/. Set SUDACHI_DICT_SOURCE." >&2
fi
chmod 0755 "${DEPLOY_DICT}"
echo "Binaries   : ${DEPLOY_BIN}/ (${#BINARY_NAMES[@]} 本)"

# ── 設定ファイル ──────────────────────────────────────────────────────────────
echo "--- config/*.toml → ${DEPLOY_CONFIG}/ ---"
# Agent
cp "${REPO_ROOT}/config/agent.toml"                     "${DEPLOY_CONFIG}/"
# Agent ツールマニフェスト (scripts/agent/services/mcp_tool_discovery.py が起動時に読み、
# 無ければ fail-closed。rules/env.md の「新規 config toml を追加したら cp 行を追記」に従う)
cp "${REPO_ROOT}/config/tool_catalog.toml"              "${DEPLOY_CONFIG}/"
# MCP サーバー (各サーバー専用設定; agent.toml は読み込まない)
cp "${REPO_ROOT}/config/web_search_mcp_server.toml"     "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/github_mcp_server.toml"         "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/file_read_mcp_server.toml"      "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/file_write_mcp_server.toml"     "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/file_delete_mcp_server.toml"    "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/shell_mcp_server.toml"          "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/rag_pipeline_mcp_server.toml"   "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/cicd_mcp_server.toml"           "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/mdq_mcp_server.toml"            "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/git_mcp_server.toml"            "${DEPLOY_CONFIG}/"
# Audit Writer (ADR-018): read only by the Writer process, never by a client
cp "${REPO_ROOT}/config/audit_writer.toml"              "${DEPLOY_CONFIG}/"
# 取込パイプライン (各スクリプト専用設定; agent.toml は読み込まない)
cp "${REPO_ROOT}/config/crawler.toml"                   "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/chunk_splitter.toml"            "${DEPLOY_CONFIG}/"
cp "${REPO_ROOT}/config/ingester.toml"                  "${DEPLOY_CONFIG}/"
# Event Bus
cp "${REPO_ROOT}/config/eventbus.toml"                  "${DEPLOY_CONFIG}/"

# ── Event Bus スキーマ配置 ────────────────────────────────────────────────────
echo "--- schemas/ → /opt/llm/schemas/ ---"
mkdir -p /opt/llm/schemas
cp -r "${REPO_ROOT}/schemas/." /opt/llm/schemas/

# ── ワークフロー定義 ──────────────────────────────────────────────────────────
echo "--- config/workflows/ → ${DEPLOY_CONFIG}/workflows/ ---"
mkdir -p "${DEPLOY_CONFIG}/workflows"
cp -r "${REPO_ROOT}/config/workflows/." "${DEPLOY_CONFIG}/workflows/"

DEPLOYED_SHA256=$(sha256sum "${DEPLOY_CONFIG}/workflows/default.json" | awk '{print $1}')
echo "SHA256 (deployed) : ${DEPLOYED_SHA256}"
if [ "${SOURCE_SHA256}" != "${DEPLOYED_SHA256}" ]; then
  echo "[FATAL] Deployed workflow definition checksum does not match source; deployment corrupted." >&2
  exit 1
fi

# Workflow: mandatory-artifact existence check (deployed copy). Scoped to default.json only.
if [[ ! -f "${DEPLOY_CONFIG}/workflows/default.json" ]]; then
  echo "[FATAL] Deployed workflow definition missing after copy: ${DEPLOY_CONFIG}/workflows/default.json" >&2
  exit 1
fi

# ── テスト ────────────────────────────────────────────────────────────────────
echo "--- tests/ → ${DEPLOY_TESTS}/ ---"
rsync -av --delete \
  --exclude="__pycache__/" \
  --exclude="*.pyc" \
  --exclude="*.pyo" \
  "${REPO_ROOT}/tests/" "${DEPLOY_TESTS}/"

# ── ドキュメント (mdq-mcp の allowed_dirs が参照する) ───────────────────────────
echo "--- docs/ → ${DEPLOY_DOCS}/ ---"
rsync -av --delete "${REPO_ROOT}/docs/" "${DEPLOY_DOCS}/"

# ── 起動スクリプト ─────────────────────────────────────────────────────────────
echo "--- start_agent.sh → /opt/llm/ ---"
cp "${REPO_ROOT}/deploy/start_agent.sh" "/opt/llm/"
chmod +x /opt/llm/start_agent.sh

# 配備した revision を記録する (どの commit が入っているかを確認できるようにする)。
echo "--- deployed revision → /opt/llm/DEPLOYED_REV ---"
python3 "${REPO_ROOT}/tools/manage_binaries.py" record-revision \
  --root /opt/llm --rev auto --repo "${REPO_ROOT}"

echo "=== deploy.sh: 完了 ==="
echo ""
echo "次のステップ:"
echo "  1. bash deploy/build_sqlite_vec.sh  # sqlite-vec 拡張ビルド (初回のみ)"
echo "  2. bash deploy/init_db.sh           # DB スキーマ初期化"
echo "  3. bash deploy/setup_services.sh    # サブプロセス登録・起動"
echo "  4. /opt/llm/start_agent.sh          # AgentREPL 起動"
echo ""
echo "stale / unknown のバイナリがある場合は deploy/build_binaries.sh で再ビルドする"
echo "(例: BUILD_ONLY=\"agent\" bash deploy/build_binaries.sh)。"
if (( FRESHNESS_RC != 0 )); then
  echo "[FATAL] binary freshness check failed (exit ${FRESHNESS_RC})." >&2
  exit "${FRESHNESS_RC}"
fi