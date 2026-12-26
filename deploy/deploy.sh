#!/bin/bash
# deploy.sh
# 設定ファイル・辞書・registry・schemas・起動スクリプトと、staged の module set を
# 配備先に配置する。scripts/ tests/ docs/ は配置しない。
# module set (NUITKA --module 成果物一式) は build_modules.sh / build_launcher_stub.sh が
# MODULES_STAGE_DIR に出力したものをそのまま使い、このスクリプトはビルドしない。
# 実行前提: リポジトリのルートディレクトリから実行すること。
#
# 使用例:
#   cd /path/to/repo
#   bash deploy/deploy.sh
#   LLMAGENT_ROOT=/tmp/llm-root bash deploy/deploy.sh   # 配備ルートを既定 /opt/llm から変える

set -euo pipefail

# Production never installs the dev dependency group and never rewrites uv.lock.
UV_PROD_FLAGS=(--frozen --no-dev)

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# 配備ルート (provision_runtime_venv.sh と同じ変数。既定 /opt/llm)。
LLMAGENT_ROOT="${LLMAGENT_ROOT:-/opt/llm}"
ROOT="$(realpath -m "${LLMAGENT_ROOT}")"
export LLMAGENT_ROOT="${ROOT}"

DEPLOY_CONFIG="${ROOT}/config"
DEPLOY_DB="${ROOT}/db"
DEPLOY_LOGS="${ROOT}/logs"
DEPLOY_RAG_SRC="${ROOT}/rag-src"
DEPLOY_BACKUP="${ROOT}/backups/audit"
DEPLOY_BIN="${ROOT}/bin"
DEPLOY_DICT="${ROOT}/dict"

# staged module set (build_modules.sh / build_launcher_stub.sh の既定出力先と同じ)。
MODULES_STAGE_DIR="${MODULES_STAGE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/llmagent-modules/stage}"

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
echo "Deployed : ${DEPLOY_CONFIG}/workflows/default.json"
PYTHONPATH="${REPO_ROOT}/scripts" UV_SYSTEM_CERTS=true uv run --directory "${REPO_ROOT}" "${UV_PROD_FLAGS[@]}" python -m agent.workflow.validate \
  --print-metadata "${REPO_ROOT}/config/workflows/default.json"
SOURCE_SHA256=$(sha256sum "${REPO_ROOT}/config/workflows/default.json" | awk '{print $1}')
echo "SHA256 (source)   : ${SOURCE_SHA256}"

# module set の完全性・checksum・鮮度: 何も書き込む前に staged 一式を確認する。
# stale / unknown / 整合性エラーは失敗。DEPLOY_STRICT_BINARIES=0 なら stale / unknown は警告のみ。
STRICT_ARGS=(--strict)
if [[ "${DEPLOY_STRICT_BINARIES:-1}" == "0" ]]; then
  STRICT_ARGS=()
fi
echo "--- staged module set check ---"
if ! python3 "${REPO_ROOT}/tools/manage_binaries.py" check --modules \
    --stage-dir "${MODULES_STAGE_DIR}" --rev auto --repo "${REPO_ROOT}" \
    "${STRICT_ARGS[@]+"${STRICT_ARGS[@]}"}"; then
  echo "[FATAL] staged module check failed; nothing was deployed. Rebuild and stage:" >&2
  echo "  bash deploy/build_modules.sh        # 引数で package を選べる (--force は全件)" >&2
  echo "  bash deploy/build_launcher_stub.sh" >&2
  echo "then: bash deploy/deploy.sh" >&2
  exit 1
fi

echo "=== deploy.sh: デプロイ開始 ==="
echo "リポジトリ: ${REPO_ROOT}"
echo "配備ルート: ${ROOT}"

# ── ディレクトリ作成 ──────────────────────────────────────────────────────────
echo "--- ディレクトリ作成 ---"
mkdir -p "${DEPLOY_CONFIG}"
mkdir -p "${DEPLOY_DB}"
mkdir -p "${DEPLOY_LOGS}"
mkdir -p "${DEPLOY_RAG_SRC}/chunk"
mkdir -p "${DEPLOY_RAG_SRC}/registered"
mkdir -p "${ROOT}/memory"
mkdir -p "${ROOT}/storage"
mkdir -p "${ROOT}/deadletter"
mkdir -p "${DEPLOY_BACKUP}"
chmod 700 "${DEPLOY_BACKUP}"

# ── uv プロジェクト設定 ───────────────────────────────────────────────────────
echo "--- pyproject.toml / uv.lock → ${ROOT}/ ---"
cp "${REPO_ROOT}/pyproject.toml" "${ROOT}/"
cp "${REPO_ROOT}/.python-version" "${ROOT}/"
cp "${REPO_ROOT}/uv.lock" "${ROOT}/"

# ── レジトリ (機械可読レジトリ; バイナリは LLMAGENT_REGISTRY_DIR で参照) ─────
echo "--- registry/ → ${ROOT}/registry/ ---"
mkdir -p "${ROOT}/registry"
rsync -av --delete "${REPO_ROOT}/registry/" "${ROOT}/registry/"

# ── 辞書配置 (NUITKA 成果物から分離された外部ファイル) ────────────────────────
echo "--- dict → ${DEPLOY_DICT}/ ---"
mkdir -p "${DEPLOY_DICT}"
# Sudachi 辞書(~217MB, プラン通り外部配置)。明示ソース > 配備 venv > リポジトリ venv。
dict_src=""
if [[ -n "${SUDACHI_DICT_SOURCE:-}" && -f "${SUDACHI_DICT_SOURCE}" ]]; then
  dict_src="${SUDACHI_DICT_SOURCE}"
else
  cand="$( { find "${ROOT}/venv" "${REPO_ROOT}/.venv" -path "*sudachidict_core/resources/system.dic" 2>/dev/null || true; } | head -n1 )"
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
echo "--- schemas/ → ${ROOT}/schemas/ ---"
mkdir -p "${ROOT}/schemas"
cp -R "${REPO_ROOT}/schemas/." "${ROOT}/schemas/"

# ── ワークフロー定義 ──────────────────────────────────────────────────────────
echo "--- config/workflows/ → ${DEPLOY_CONFIG}/workflows/ ---"
mkdir -p "${DEPLOY_CONFIG}/workflows"
cp -R "${REPO_ROOT}/config/workflows/." "${DEPLOY_CONFIG}/workflows/"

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

# ── 起動スクリプト ─────────────────────────────────────────────────────────────
echo "--- start_agent.sh → ${ROOT}/ ---"
cp "${REPO_ROOT}/deploy/start_agent.sh" "${ROOT}/"
chmod +x "${ROOT}/start_agent.sh"

# ── 実行環境 (uv 管理の python と venv。失敗時は既存の venv が残る) ──────────
echo "--- runtime venv → ${ROOT}/venv ---"
bash "${REPO_ROOT}/deploy/provision_runtime_venv.sh"

# ── module set 入れ替え (完全な一式だけインストールし、current を切り替える) ──
# 初回の入れ替え前に、bin が持っていた onefile ファイルは bin.onefile/ へ保存される。
echo "--- module set swap ---"
if ! python3 "${REPO_ROOT}/tools/manage_binaries.py" swap --modules \
    --stage-dir "${MODULES_STAGE_DIR}" --root "${ROOT}" --repo "${REPO_ROOT}"; then
  echo "[FATAL] module set swap failed; ${ROOT}/modules/current is unchanged." >&2
  exit 1
fi
echo "Modules    : ${ROOT}/modules/current (program names in ${DEPLOY_BIN}/ link to its stub)"

# 配備した revision を記録する (どの commit が入っているかを確認できるようにする)。
echo "--- deployed revision → ${ROOT}/DEPLOYED_REV ---"
python3 "${REPO_ROOT}/tools/manage_binaries.py" record-revision \
  --root "${ROOT}" --rev auto --repo "${REPO_ROOT}"

echo "=== deploy.sh: 完了 ==="
echo ""
echo "次のステップ:"
echo "  1. bash deploy/build_sqlite_vec.sh  # sqlite-vec 拡張ビルド (初回のみ)"
echo "  2. bash deploy/init_db.sh           # DB スキーマ初期化"
echo "  3. bash deploy/setup_services.sh    # サブプロセス登録・起動"
echo "  4. ${ROOT}/start_agent.sh           # AgentREPL 起動"
echo "実行環境 (${ROOT}/python, ${ROOT}/venv) はこのスクリプトが用意した。"
