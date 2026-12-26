#!/bin/bash
# start_agent.sh
# AgentREPL を起動する。
#
# 使用例 (起動ディレクトリは問わない):
#   bash /path/to/repo/deploy/start_agent.sh

set -euo pipefail

# Deploy-time Python modules (workflow validation, the Audit Writer) run through llmctl,
# a program name resolved by the deployed module set's launcher stub, so production needs
# no Python source tree. Rebuild the module set with deploy/build_modules.sh and
# deploy/build_launcher_stub.sh. For development set LLMCTL_BIN=deploy/dev_ctl.sh to run
# the same modules from the source tree.
LLMCTL_BIN="${LLMCTL_BIN:-/opt/llm/bin/llmctl}"

run_ctl() {
    "${LLMCTL_BIN}" "$@"
}

# Pre-flight: fail fast with an actionable message when the compiled agent
# binary is missing or not executable, instead of a bare bash ENOENT.
check_agent_binary() {
    local bin_path="$1"
    if [[ ! -x "${bin_path}" ]]; then
        echo "" >&2
        echo "[FATAL] Agent binary not found or not executable: ${bin_path}" >&2
        echo "Rebuild and redeploy the module set:" >&2
        echo "  1) deploy/build_modules.sh; deploy/build_launcher_stub.sh        # rebuild" >&2
        echo "  2) deploy/deploy.sh                                              # deploy the staged set" >&2
        echo "  3) tools/manage_binaries.py rollback --modules --root /opt/llm   # restore a prior set" >&2
        exit 1
    fi
}

# Allow the script to be sourced by tests without running the main body.
# When launched directly ${BASH_SOURCE[0]} == ${0}, so behavior is unchanged.
if [[ "${BASH_SOURCE[0]}" != "${0}" ]]; then
    return 0
fi

# production: /opt/llm/pyproject.toml が存在すればそちらを優先
if [[ -f "/opt/llm/pyproject.toml" ]]; then
    REPO_ROOT="/opt/llm"
else
    REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
fi

echo "=== start_agent.sh: AgentREPL 起動 ==="
echo "リポジトリ: ${REPO_ROOT}"

# ── .env ロード + MCP 認証トークンの事前チェック ──────────────────────────────
# 操作者は MCP 認証トークン等（MCP_*_AUTH_TOKEN）を .env に定義できる。
#   production: /opt/llm/.env
#   dev       : <repo>/.env
# 既定の環境変数が優先されます（.env は上書きしない）。.env は安全にパースのみ
# （eval/source せず、コマンド置換も許可しない）。トークンが未設定の場合は、
# 深い traceback ではなく 起動前に必須変数を一覧して失敗する（fail-fast）。

# .env の行を安全にパースし、KEY=VALUE を連想配列に格納する（既存変数を上書きしない）。
parse_env_file() {
    local env_file="$1"
    local key value line
    local lineno=0
    declare -A _loaded=()
    while IFS= read -r line || [[ -n "${line}" ]]; do
        lineno=$((lineno + 1))
        # コメント行・空行をスキップ
        [[ "${line}" =~ ^[[:space:]]*# ]] && continue
        [[ "${line}" =~ ^[[:space:]]*$ ]] && continue
        # KEY=value のみ許可。キーは [A-Za-z_][A-Za-z0-9_]*
        if [[ "${line}" =~ ^[[:space:]]*([A-Za-z_][A-Za-z0-9_]*)=(.*)$ ]]; then
            key="${BASH_REMATCH[1]}"
            value="${BASH_REMATCH[2]}"
            # 前後の空白を削除
            value="${value#"${value%%[![:space:]]*}"}"
            value="${value%"${value##*[![:space:]]}"}"
            # 一重/二重引用符を除去（両端が一致する場合のみ）
            case "${value}" in
                \"*\") value="${value#\"}"; value="${value%\"}" ;;
                \'*\') value="${value#\'}"; value="${value%\'}" ;;
            esac
            # 未設定の変数のみ適用（既定の環境変数が優先）
            if [[ -z "${!key+x}" ]]; then
                _loaded["${key}"]="${value}"
            fi
        else
            # The rejected line can hold a secret (a mistyped credential), so only its number is logged.
            echo "[WARN] Skipping unsafe .env line ${lineno} (not KEY=value); its content is not logged." >&2
        fi
    done < "${env_file}"
    # 取り込んだ変数をエクスポート
    local k
    for k in "${!_loaded[@]}"; do
        export "${k}=${_loaded[$k]}"
    done
}

# 必須環境変数を列出する（起動時に参照される全設定ファイルの ${ENV:VAR} 参照から自動取得）。
collect_required_env_vars() {
    local cfg
    for cfg in "$@"; do
        [[ -f "${cfg}" ]] || continue
        # no-match は exit 1（set -e/pipefail で関数が中断されないよう許容）
        { grep -oE '\$\{ENV:[A-Za-z_][A-Za-z0-9_]*\}' "${cfg}" || true; } \
            | sed -E 's/^\$\{ENV:([^}]*)\}$/\1/'
    done | sort -u
}

ENV_FILE=""
if [[ -f "/opt/llm/.env" ]]; then
    ENV_FILE="/opt/llm/.env"
elif [[ -f "${REPO_ROOT}/.env" ]]; then
    ENV_FILE="${REPO_ROOT}/.env"
fi

if [[ -n "${ENV_FILE}" ]]; then
    # 秘密が含まれる可能性のあるファイルの権限を警告
    env_perms="$(stat -c '%a' "${ENV_FILE}" 2>/dev/null || echo "")"
    if [[ -n "${env_perms}" && "${env_perms}" != "600" && "${env_perms}" != "400" ]]; then
        echo "[WARN] ${ENV_FILE} permissions are ${env_perms}; consider 'chmod 600 ${ENV_FILE}' (contains secrets)." >&2
    fi
    echo "=== start_agent.sh: .env を読み込み中 ==="
    echo "${ENV_FILE}"
    parse_env_file "${ENV_FILE}"
fi

# 必須環境変数がすべて設定されているか確認（未設定・空も対象）。
# 起動時に参照される全設定ファイル（agent + 各 MCP サーバー専用設定）から抽出する。
CONFIG_FILES=()
if [[ -f "/opt/llm/config/agent.toml" ]]; then
    CONFIG_FILES+=("/opt/llm/config/agent.toml")
elif [[ -f "${REPO_ROOT}/config/agent.toml" ]]; then
    CONFIG_FILES+=("${REPO_ROOT}/config/agent.toml")
fi
for cfg_glob in /opt/llm/config/*_mcp_server.toml "${REPO_ROOT}"/config/*_mcp_server.toml; do
    [[ -f "${cfg_glob}" ]] && CONFIG_FILES+=("${cfg_glob}")
done

missing_tokens=()
while IFS= read -r var; do
    [[ -z "${var}" ]] && continue
    if [[ -z "${!var+x}" || -z "${!var}" ]]; then
        missing_tokens+=("${var}")
    fi
done < <(collect_required_env_vars "${CONFIG_FILES[@]}")

if (( ${#missing_tokens[@]} > 0 )); then
    echo ""
    echo "[FATAL] ${#missing_tokens[@]} required MCP auth environment variable(s) not set or empty:" >&2
    printf '  - %s\n' "${missing_tokens[@]}" >&2
    echo "" >&2
    if [[ -n "${ENV_FILE}" ]]; then
        echo "Set them in ${ENV_FILE} (or your shell), e.g.:" >&2
    else
        echo "Create ${REPO_ROOT}/.env with these variables, e.g.:" >&2
    fi
    for var in "${missing_tokens[@]}"; do
        # Single quotes are intentional: the example command is printed, not expanded.
        # shellcheck disable=SC2016
        printf '  %s="$(openssl rand -hex 32)"\n' "${var}" >&2
    done
    echo "Then re-run: bash deploy/start_agent.sh" >&2
    exit 1
fi

# ── 依存チェック ──────────────────────────────────────────────────────────────
if ! command -v uv &>/dev/null; then
    echo "[FATAL] uv not found. Install uv first." >&2
    exit 1
fi

if [[ ! -f "${REPO_ROOT}/pyproject.toml" ]]; then
    echo "[FATAL] pyproject.toml not found. Ensure the project is installed via uv." >&2
    exit 1
fi

# ── デプロイ済みファイルの存在確認 ──────────────────────────────────────────────
DEPLOY_CONFIG="/opt/llm/config"
DEPLOY_DB="/opt/llm/db"

if [[ ! -x "${LLMCTL_BIN}" ]]; then
    echo "[FATAL] llmctl binary not found or not executable: ${LLMCTL_BIN}" >&2
    echo "Build it first: bash deploy/build_llmctl_binary.sh" >&2
    exit 1
fi

if [[ ! -f "${DEPLOY_CONFIG}/agent.toml" ]]; then
    echo "[FATAL] Deployed config not found: ${DEPLOY_CONFIG}/agent.toml" >&2
    echo "Run deploy/deploy.sh first." >&2
    exit 1
fi

if [[ ! -f "${DEPLOY_DB}/workflow.sqlite" ]]; then
    echo "[FATAL] Workflow DB not found: ${DEPLOY_DB}/workflow.sqlite" >&2
    echo "Run deploy/init_db.sh first." >&2
    exit 1
fi

# ── ワークフロー定義のバリデーション ──────────────────────────────────────────
WORKFLOW_JSON="${DEPLOY_CONFIG}/workflows/default.json"
if [[ ! -f "${WORKFLOW_JSON}" ]]; then
    echo "[FATAL] Missing required workflow definition: ${WORKFLOW_JSON}" >&2
    exit 1
fi

if ! run_ctl agent.workflow.validate "${WORKFLOW_JSON}"; then
    echo "[FATAL] Workflow definition validation failed." >&2
    exit 1
fi

# REQ-001: fail fast with an actionable rebuild/redeploy message when the
# compiled agent binary is missing or not executable, instead of a bare bash ENOENT.
check_agent_binary "/opt/llm/bin/agent"

# --- audit-writer:begin ---
# ── Audit Writer ─────────────────────────────────────────────
# The only writer of audit.sqlite (ADR-018 Decision 3). Agent startup starts it first and waits
# for its readiness check, and the Agent (which starts its MCP servers itself) launches only
# after it is ready. A Writer that already answers is reused, never started twice. A Writer
# started here is stopped last, after the Agent and its MCP servers have exited. Without a
# ready Writer the Agent does not start (fail-closed).
DEPLOY_LOGS="${DEPLOY_LOGS:-/opt/llm/logs}"
DEPLOY_RUN="$(realpath -m "${DEPLOY_RUN:-/opt/llm/run}")"
AW_READY_RETRIES="${AUDIT_WRITER_READY_RETRIES:-30}"
AW_READY_INTERVAL="${AUDIT_WRITER_READY_INTERVAL:-5}"
AW_SOCKET="${DEPLOY_RUN}/audit_writer.sock"
AW_PID=""

aw_check() {
    run_ctl audit_store.writer_main \
        --socket "${AW_SOCKET}" --check >/dev/null 2>&1
}

aw_stop() {
    if [[ -n "${AW_PID}" ]]; then
        kill -TERM "${AW_PID}" 2>/dev/null || true
        wait "${AW_PID}" 2>/dev/null || true
        echo "  Audit Writer: stopped (PID ${AW_PID})"
        AW_PID=""
    fi
}

aw_gate_fail() {
    echo "[FATAL] Audit Writer did not become ready: $1 (see ${DEPLOY_LOGS}/audit_writer.log)." >&2
    aw_stop
    exit 1
}

if aw_check; then
    echo "--- Audit Writer: already running, reusing (${AW_SOCKET}) ---"
else
    echo "--- Audit Writer 起動 ---"
    mkdir -p "${DEPLOY_RUN}" "${DEPLOY_LOGS}"
    chmod 700 "${DEPLOY_RUN}"
    AW_CONFIG_PATH="${AUDIT_WRITER_CONFIG_PATH:-}"
    if [[ -z "${AW_CONFIG_PATH}" ]]; then
        if [[ -f "/opt/llm/config/audit_writer.toml" ]]; then
            AW_CONFIG_PATH="/opt/llm/config/audit_writer.toml"
        else
            AW_CONFIG_PATH="${REPO_ROOT}/config/audit_writer.toml"
        fi
    fi
    AW_CONFIG_PATH="$(realpath -m "${AW_CONFIG_PATH}")"

    # Started directly (not through run_ctl) so that $! is the writer's own PID.
    "${LLMCTL_BIN}" audit_store.writer_main \
        --config "${AW_CONFIG_PATH}" --socket "${AW_SOCKET}" \
        >> "${DEPLOY_LOGS}/audit_writer.log" 2>&1 &
    AW_PID=$!
    trap aw_stop EXIT
    echo "  Audit Writer PID: ${AW_PID}"

    AW_READY=0
    for (( aw_attempt=1; aw_attempt<=AW_READY_RETRIES; aw_attempt++ )); do
        if ! kill -0 "${AW_PID}" 2>/dev/null; then
            aw_gate_fail "the process exited during startup"
        fi
        if aw_check; then
            AW_READY=1
            break
        fi
        echo "  ...起動中 (${aw_attempt}/${AW_READY_RETRIES}): audit writer not ready"
        sleep "${AW_READY_INTERVAL}"
    done
    if [ "${AW_READY}" -ne 1 ]; then
        aw_gate_fail "no ready answer within ${AW_READY_RETRIES} attempts"
    fi
    echo "  Audit Writer: READY (${AW_SOCKET})"
fi
# --- audit-writer:end ---

# REQ-002: best-effort stale-module warning. Never hard-fails without the
# strictness flag; degrades to a warning when run outside the repo.
if [[ "${DEPLOY_STRICT_BINARIES:-0}" == "1" ]]; then
    if ! python3 "${REPO_ROOT}/tools/manage_binaries.py" check --modules \
         --root /opt/llm --rev auto --repo "${REPO_ROOT}" --strict 2>/dev/null; then
        echo "[FATAL] Strict module-set freshness check failed." >&2
        exit 1
    fi
else
    python3 "${REPO_ROOT}/tools/manage_binaries.py" check --modules \
         --root /opt/llm --rev auto --repo "${REPO_ROOT}" >/dev/null 2>&1 \
    || echo "[WARN] Deployed module set may be stale or unverifiable; consider deploy/build_modules.sh, deploy/build_launcher_stub.sh, then deploy/deploy.sh." >&2
fi

# REQ-003: warn-only notice when the Sudachi dictionary was not deployed.
if [[ ! -f "/opt/llm/dict/system.dic" ]]; then
    echo "[WARN] Sudachi dictionary not found: /opt/llm/dict/system.dic (deploy via deploy/deploy.sh)." >&2
fi

# ── リゾルバー入力 (コンパイル済みバイナリ用) ────────────────────────────────────────────────────────────
# 外部 config ディレクトリと Sudachi 辞書を明示指定。缺失時は resolver がパス名を
# 添えて fail-fast する (AC-01, AC-05)。
export LLMAGENT_CONFIG_DIR="${DEPLOY_CONFIG}"
export LLMAGENT_SUDACHI_DICT="/opt/llm/dict/system.dic"
export LLMAGENT_REGISTRY_DIR="/opt/llm/registry"

# ── AgentREPL 起動 ────────────────────────────────────────────────────────────
echo ""
echo "=== AgentREPL 起動中 ==="
echo "Ctrl+C で停止 (MCP サーバは Agent が起動・停止し、Audit Writer は最後に停止する)"
echo ""

# Not exec: this shell must outlive the Agent to stop a Writer it started (EXIT trap).
UV_SYSTEM_CERTS=true /opt/llm/bin/agent
